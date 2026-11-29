from __future__ import annotations

import base64
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel, Field

from app.api.v1.deps import get_db_session_factory, get_settings, require_permission
from app.core.config import Settings
from app.core.rbac import Permission, TenantContext
from app.core.storage import ObjectStorageAdapter, StorageUploadError
from app.db.postgres_v3_orchestrator_repository import PostgresV3OrchestratorRepository
from app.domain.mobile_releases_service import (
    ArtifactCorruptedError,
    ArtifactUnavailableError,
    MobileAppRelease,
    build_download_plan,
    mobile_releases_service,
)
from app.domain.monty_ai_core import is_platform_admin

mobile_releases_router = APIRouter(tags=["Phase 28 — Distribution APK Mobile"])


def _release_dto(
    rel: MobileAppRelease,
    *,
    storage: ObjectStorageAdapter | None = None,
    include_object_key: bool = False,
) -> dict[str, Any]:
    dto: dict[str, Any] = {
        "id": rel.id,
        "version_name": rel.version_name,
        "version_code": rel.version_code,
        "package_id": rel.package_id,
        "min_android_sdk": rel.min_android_sdk,
        "min_android_label": rel.min_android_label,
        "sha256": rel.sha256,
        "file_size_bytes": rel.file_size_bytes,
        "file_size_mb": round(rel.file_size_bytes / (1024 * 1024), 2),
        "file_name": rel.file_name,
        "release_notes": rel.release_notes,
        "signature_verified": rel.signature_verified,
        "is_published": rel.is_published,
        "is_recommended": rel.is_recommended,
        "download_count": rel.download_count,
        "published_by": rel.published_by,
        "created_at": rel.created_at,
        "updated_at": rel.updated_at,
        "download_path": f"/api/v1/mobile/releases/{rel.id}/download",
    }
    if include_object_key:
        dto["object_key"] = rel.object_key
    if storage is not None and storage.active_backend != "local":
        object_key = rel.object_key or f"apk/{rel.id}-{rel.file_name}"
        info = storage.issue_signed_url(object_key=object_key, method="GET")
        dto["storage_backend"] = info.backend
        dto["signed_download_url"] = info.signed_url
    else:
        dto["storage_backend"] = "local"
    return dto


def _store_apk_object(storage: ObjectStorageAdapter, *, object_key: str, raw_bytes: bytes) -> None:
    """Un échec d'écriture distant doit être visible, pas remplacé par un fichier local orphelin."""
    try:
        storage.put_bytes(
            object_key=object_key,
            raw_bytes=raw_bytes,
            content_type="application/vnd.android.package-archive",
        )
    except StorageUploadError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Stockage des APK indisponible : {exc}",
        ) from exc


def _assert_apk_size(size: int, settings: Settings) -> None:
    """Un corps non borné saturerait la mémoire du worker : plafond dur par requête."""
    limit = int(settings.max_apk_bytes)
    if size > limit:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"APK trop volumineux ({size} octets) : limite {limit} octets.",
        )


def _require_platform_release_admin(ctx: TenantContext, settings: Settings) -> None:
    """La distribution APK est globale : seuls les administrateurs plateforme listés peuvent la modifier."""
    if not is_platform_admin(ctx, settings):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Publication APK globale réservée aux administrateurs plateforme (PLATFORM_ADMIN_USER_IDS).",
        )


@mobile_releases_router.get("/mobile/releases/latest")
async def get_latest_mobile_release(
    settings: Settings = Depends(get_settings),
    sf=Depends(get_db_session_factory),
) -> dict[str, Any]:
    storage = ObjectStorageAdapter(settings)
    if sf is not None:
        pg_items = await PostgresV3OrchestratorRepository(sf).list_mobile_releases(published_only=True)
        if pg_items:
            recommended = [r for r in pg_items if r.is_recommended]
            rel = (recommended or pg_items)[0]
            return {
                "available": True,
                "message": "APK Android signé et vérifié disponible au téléchargement.",
                "release": _release_dto(rel, storage=storage),
            }
    rel = mobile_releases_service.get_latest_published()
    if rel is None:
        return {
            "available": False,
            "message": "Aucune version Android signée n'est actuellement publiée.",
            "release": None,
        }
    return {
        "available": True,
        "message": "APK Android signé et vérifié disponible au téléchargement.",
        "release": _release_dto(rel, storage=storage),
    }


@mobile_releases_router.get("/mobile/releases")
async def list_public_mobile_releases(
    settings: Settings = Depends(get_settings),
    sf=Depends(get_db_session_factory),
) -> dict[str, Any]:
    storage = ObjectStorageAdapter(settings)
    items = (
        await PostgresV3OrchestratorRepository(sf).list_mobile_releases(published_only=True)
        if sf is not None
        else []
    ) or mobile_releases_service.list_public_releases()
    return {"count": len(items), "releases": [_release_dto(r, storage=storage) for r in items]}


@mobile_releases_router.get("/mobile/releases/{release_id}/download")
async def download_mobile_apk(
    release_id: str,
    settings: Settings = Depends(get_settings),
    sf=Depends(get_db_session_factory),
):
    """Sert l'APK à partir des métadonnées persistées, pas de l'état mémoire du worker."""
    storage = ObjectStorageAdapter(settings)
    repo = PostgresV3OrchestratorRepository(sf) if sf is not None else None

    rel = await repo.get_mobile_release(release_id) if repo is not None else None
    if rel is None:
        rel = mobile_releases_service.get_release(release_id)
    if rel is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Version APK introuvable ou non publiée.",
        )

    try:
        plan = build_download_plan(rel, storage=storage)
    except ArtifactUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ArtifactCorruptedError as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc

    if repo is not None:
        await repo.increment_mobile_download(release_id)

    headers = {
        "X-Checksum-SHA256": plan.sha256,
        "X-App-Version": plan.version_name,
        "Cache-Control": "no-store",
    }
    if plan.kind == "redirect":
        return RedirectResponse(url=plan.url, status_code=status.HTTP_302_FOUND, headers=headers)
    return FileResponse(
        path=str(plan.path),
        media_type="application/vnd.android.package-archive",
        filename=plan.file_name,
        headers=headers,
    )


@mobile_releases_router.get("/admin/mobile/releases")
async def admin_list_mobile_releases(
    ctx: TenantContext = Depends(require_permission(Permission.PLATFORM_ADMIN)),
    settings: Settings = Depends(get_settings),
    sf=Depends(get_db_session_factory),
) -> dict[str, Any]:
    _require_platform_release_admin(ctx, settings)
    storage = ObjectStorageAdapter(settings)
    items = (
        await PostgresV3OrchestratorRepository(sf).list_mobile_releases(published_only=False)
        if sf is not None
        else []
    ) or mobile_releases_service.admin_list_releases(ctx)
    return {
        "count": len(items),
        "total_downloads": sum(r.download_count for r in items),
        "releases": [_release_dto(r, storage=storage, include_object_key=True) for r in items],
    }


# Plafond dur côté schéma (96 Mio décodés -> ~128 M caractères base64).
APK_BASE64_MAX_LENGTH = 134_217_728


class UploadApkBase64Request(BaseModel):
    file_name: str = Field(min_length=5, max_length=180)
    content_base64: str = Field(min_length=64, max_length=APK_BASE64_MAX_LENGTH)
    version_name: str = Field(min_length=1, max_length=32)
    version_code: int = Field(ge=1, le=999999)
    package_id: str = Field(default="com.aistudio.montyimmo.kxmpzq", max_length=140)
    min_android_sdk: int = Field(default=24, ge=21, le=36)
    release_notes: str = Field(default="", max_length=1500)
    publish_now: bool = True
    mark_recommended: bool = True


@mobile_releases_router.post("/admin/mobile/releases/upload", status_code=status.HTTP_201_CREATED)
async def admin_upload_mobile_apk(
    body: UploadApkBase64Request,
    ctx: TenantContext = Depends(require_permission(Permission.PLATFORM_ADMIN)),
    settings: Settings = Depends(get_settings),
    sf=Depends(get_db_session_factory),
) -> dict[str, Any]:
    _require_platform_release_admin(ctx, settings)
    _assert_apk_size((len(body.content_base64) * 3) // 4, settings)
    try:
        raw_bytes = base64.b64decode(body.content_base64, validate=True)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Encodage base64 APK invalide.") from exc
    _assert_apk_size(len(raw_bytes), settings)

    storage = ObjectStorageAdapter(settings)
    try:
        rel = mobile_releases_service.register_uploaded_apk(
            ctx,
            persist_local=storage.active_backend == "local",
            raw_bytes=raw_bytes,
            file_name=body.file_name,
            version_name=body.version_name,
            version_code=body.version_code,
            package_id=body.package_id,
            min_android_sdk=body.min_android_sdk,
            release_notes=body.release_notes,
            publish_now=body.publish_now,
            mark_recommended=body.mark_recommended,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if storage.active_backend != "local":
        _store_apk_object(storage, object_key=rel.object_key, raw_bytes=raw_bytes)
    if sf is not None:
        rel = await PostgresV3OrchestratorRepository(sf).upsert_mobile_release(rel)
    return _release_dto(rel, storage=storage)


@mobile_releases_router.post("/admin/mobile/releases/upload-binary", status_code=status.HTTP_201_CREATED)
async def admin_upload_mobile_apk_binary(
    request: Request,
    file_name: str,
    version_name: str,
    version_code: int,
    min_android_sdk: int = 24,
    release_notes: str = "",
    publish_now: bool = True,
    mark_recommended: bool = True,
    ctx: TenantContext = Depends(require_permission(Permission.PLATFORM_ADMIN)),
    settings: Settings = Depends(get_settings),
    sf=Depends(get_db_session_factory),
) -> dict[str, Any]:
    _require_platform_release_admin(ctx, settings)
    declared_length = request.headers.get("content-length", "")
    if declared_length.isdigit():
        _assert_apk_size(int(declared_length), settings)
    raw_bytes = await request.body()
    _assert_apk_size(len(raw_bytes), settings)
    storage = ObjectStorageAdapter(settings)
    try:
        rel = mobile_releases_service.register_uploaded_apk(
            ctx,
            persist_local=storage.active_backend == "local",
            raw_bytes=raw_bytes,
            file_name=file_name,
            version_name=version_name,
            version_code=version_code,
            min_android_sdk=min_android_sdk,
            release_notes=release_notes,
            publish_now=publish_now,
            mark_recommended=mark_recommended,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if storage.active_backend != "local":
        _store_apk_object(storage, object_key=rel.object_key, raw_bytes=raw_bytes)
    if sf is not None:
        rel = await PostgresV3OrchestratorRepository(sf).upsert_mobile_release(rel)
    return _release_dto(rel, storage=storage)


class UpdateMobileReleaseRequest(BaseModel):
    is_published: bool | None = None
    is_recommended: bool | None = None
    release_notes: str | None = Field(default=None, max_length=1500)


@mobile_releases_router.patch("/admin/mobile/releases/{release_id}")
async def admin_update_mobile_release(
    release_id: str,
    body: UpdateMobileReleaseRequest,
    ctx: TenantContext = Depends(require_permission(Permission.PLATFORM_ADMIN)),
    settings: Settings = Depends(get_settings),
    sf=Depends(get_db_session_factory),
) -> dict[str, Any]:
    _require_platform_release_admin(ctx, settings)
    repo = PostgresV3OrchestratorRepository(sf) if sf is not None else None
    loaded = await repo.get_mobile_release(release_id) if repo is not None else None
    if loaded is None:
        loaded = mobile_releases_service.get_release(release_id)
    if loaded is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Version mobile introuvable.")
    try:
        rel = mobile_releases_service.apply_admin_update(
            ctx,
            loaded,
            is_published=body.is_published,
            is_recommended=body.is_recommended,
            release_notes=body.release_notes,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    if repo is not None:
        rel = await repo.upsert_mobile_release(rel)
    return _release_dto(rel, storage=ObjectStorageAdapter(settings))
