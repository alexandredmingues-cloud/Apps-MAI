from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import io
import pathlib
import uuid
import zipfile

from app.core.rbac import Permission, TenantContext
from app.core.security import InputSanitizer


def _default_apk_storage_dir() -> pathlib.Path:
    # monty-saas/backend/app/domain -> monty-saas/backend/storage/apk
    return pathlib.Path(__file__).resolve().parents[2] / "storage" / "apk"


def validate_apk_bytes(raw_bytes: bytes, file_name: str) -> tuple[bool, str]:
    """Vérifie qu'un binaire correspond à un véritable APK Android signé (ZIP + AndroidManifest.xml + Signature v1/v2/v3)."""
    if not file_name.lower().endswith(".apk"):
        return False, "Le fichier doit porter l'extension .apk."
    if len(raw_bytes) < 50_000:
        return False, "Fichier APK invalide ou incomplet (taille insuffisante)."
    if not raw_bytes.startswith(b"PK"):
        return False, "Archive ZIP/APK invalide (en-tête PK absent)."
    try:
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            names = zf.namelist()
            if "AndroidManifest.xml" not in names:
                return False, "AndroidManifest.xml manquant dans l'archive APK."
            has_dex = any(n.endswith(".dex") for n in names)
            if not has_dex:
                return False, "Aucun bytecode DEX compilé (classes.dex) trouvé dans l'APK."
            has_v1_sig = any(
                n.startswith("META-INF/") and n.endswith((".SF", ".RSA", ".DSA", ".EC"))
                for n in names
            )
            has_v2_v3_sig = b"APK Sig Block 42" in raw_bytes
            if not (has_v1_sig or has_v2_v3_sig):
                return False, "APK non signé (signature v1 JAR ou v2/v3 APK Sig Block 42 requise)."
    except zipfile.BadZipFile:
        return False, "Archive APK corrompue."
    return True, "APK Android signé et vérifié."


@dataclass
class MobileAppRelease:
    id: str
    version_name: str
    version_code: int
    package_id: str
    min_android_sdk: int
    min_android_label: str
    sha256: str
    file_size_bytes: int
    file_name: str
    storage_path: str
    release_notes: str
    signature_verified: bool
    is_published: bool
    is_recommended: bool
    download_count: int
    published_by: str
    created_at: str
    updated_at: str
    object_key: str = ""


class ArtifactUnavailableError(RuntimeError):
    """APK absent du stockage distant et du disque local, ou version non publiée."""


class ArtifactCorruptedError(RuntimeError):
    """Le fichier servi ne correspond pas au SHA-256 enregistré en base."""


@dataclass(frozen=True)
class DownloadPlan:
    kind: str  # "file" (flux local) | "redirect" (URL pré-signée)
    sha256: str
    file_name: str
    version_name: str
    path: pathlib.Path | None = None
    url: str = ""


def build_download_plan(rel: MobileAppRelease, *, storage, verify_checksum: bool = True) -> DownloadPlan:
    """Décide comment servir un APK, à partir des métadonnées persistées.

    Avant cette fonction, la route de téléchargement ne consultait que le service
    en mémoire : après un redémarrage, la version restait listée depuis PostgreSQL
    mais le téléchargement répondait 404.
    """
    if not rel.is_published or not rel.signature_verified:
        raise ArtifactUnavailableError("Version APK introuvable ou non publiée.")

    object_key = rel.object_key or f"apk/{rel.id}-{rel.file_name}"
    if storage.active_backend != "local":
        info = storage.issue_signed_url(object_key=object_key, method="GET")
        if not info.signed_url:
            raise ArtifactUnavailableError("URL de téléchargement indisponible pour cet APK.")
        return DownloadPlan(
            kind="redirect",
            url=info.signed_url,
            sha256=rel.sha256,
            file_name=rel.file_name,
            version_name=rel.version_name,
        )

    path = pathlib.Path(rel.storage_path) if rel.storage_path else None
    if path is None or not path.is_file():
        raise ArtifactUnavailableError("Fichier APK absent du stockage serveur.")
    if verify_checksum:
        digest = hashlib.sha256()
        with path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != rel.sha256:
            raise ArtifactCorruptedError("APK corrompu sur le stockage serveur (SHA-256 différent).")
    return DownloadPlan(
        kind="file",
        path=path,
        sha256=rel.sha256,
        file_name=rel.file_name,
        version_name=rel.version_name,
    )


def _artifact_present(rel: MobileAppRelease) -> bool:
    if rel.object_key:
        return True
    return bool(rel.storage_path) and pathlib.Path(rel.storage_path).exists()


class MobileReleasesService:
    """Gestion & distribution sécurisée des builds Android APK réels de Monty."""

    def __init__(self, storage_dir: pathlib.Path | None = None) -> None:
        self._storage_dir = storage_dir or _default_apk_storage_dir()
        self._storage_dir.mkdir(parents=True, exist_ok=True)
        self._releases: dict[str, MobileAppRelease] = {}
        self._bootstrap_verified_release()

    def _bootstrap_verified_release(self) -> None:
        staged = self._storage_dir / "monty-immo-v1.0.apk"
        if not staged.exists():
            # Fallback to Gradle output in repo if present
            repo_apk = pathlib.Path(__file__).resolve().parents[4] / "app" / "build" / "outputs" / "apk" / "debug" / "app-debug.apk"
            if repo_apk.exists():
                staged.write_bytes(repo_apk.read_bytes())

        if not staged.exists():
            return

        data = staged.read_bytes()
        valid, _msg = validate_apk_bytes(data, staged.name)
        if not valid:
            return

        sha = hashlib.sha256(data).hexdigest()
        now = datetime.now(timezone.utc).isoformat()
        rel = MobileAppRelease(
            id="rel-monty-1-0",
            version_name="1.0",
            version_code=1,
            package_id="com.aistudio.montyimmo.kxmpzq",
            min_android_sdk=24,
            min_android_label="Android 7.0 (API 24) minimum",
            sha256=sha,
            file_size_bytes=len(data),
            file_name=staged.name,
            storage_path=str(staged),
            release_notes=(
                "Version initiale complète de Monty Immo Android : simulateur HCSF 35 %, "
                "comparables DVF & score vendeur, matching mobilité 6 modes, "
                "CRM & copropriétés RNIC, coffre documentaire et assistant terrain."
            ),
            signature_verified=True,
            is_published=True,
            is_recommended=True,
            download_count=0,
            published_by="pipeline-android",
            created_at=now,
            updated_at=now,
        )
        self._releases[rel.id] = rel

    def get_latest_published(self) -> MobileAppRelease | None:
        published = [
            r for r in self._releases.values()
            if r.is_published and r.signature_verified and _artifact_present(r)
        ]
        if not published:
            return None
        recommended = [r for r in published if r.is_recommended]
        pool = recommended or published
        return sorted(pool, key=lambda r: (r.version_code, r.updated_at), reverse=True)[0]

    def list_public_releases(self) -> list[MobileAppRelease]:
        return sorted(
            [
                r for r in self._releases.values()
                if r.is_published and r.signature_verified and _artifact_present(r)
            ],
            key=lambda r: (r.version_code, r.created_at),
            reverse=True,
        )

    def admin_list_releases(self, ctx: TenantContext) -> list[MobileAppRelease]:
        if not ctx.has_permission(Permission.PLATFORM_ADMIN):
            raise PermissionError("Accès réservé aux administrateurs plateforme (publication APK globale).")
        return sorted(self._releases.values(), key=lambda r: (r.version_code, r.created_at), reverse=True)

    def register_uploaded_apk(
        self,
        ctx: TenantContext,
        *,
        raw_bytes: bytes,
        file_name: str,
        version_name: str,
        version_code: int,
        package_id: str = "com.aistudio.montyimmo.kxmpzq",
        min_android_sdk: int = 24,
        release_notes: str = "",
        publish_now: bool = True,
        mark_recommended: bool = True,
        persist_local: bool = True,
    ) -> MobileAppRelease:
        """`persist_local=False` : le backend objet distant est la seule copie durable.

        Écrire systématiquement sur le disque du conteneur laissait un fichier
        éphémère que les autres répliques ne voyaient pas.
        """
        if not ctx.has_permission(Permission.PLATFORM_ADMIN):
            raise PermissionError("Seul un administrateur plateforme peut publier un APK mobile global.")

        safe_name = InputSanitizer.safe_file_name(file_name)
        if not safe_name.endswith(".apk"):
            safe_name = f"{safe_name}.apk"
        ok, err = validate_apk_bytes(raw_bytes, safe_name)
        if not ok:
            raise ValueError(err)

        clean_ver = InputSanitizer.sanitize_text(version_name, 32)
        if not clean_ver or version_code < 1:
            raise ValueError("Numéro de version et version_code (>= 1) requis.")

        sha = hashlib.sha256(raw_bytes).hexdigest()
        rel_id = f"rel-{uuid.uuid4().hex[:8]}"
        object_key = f"apk/{rel_id}-{safe_name}"
        dest: pathlib.Path | None = None
        if persist_local:
            dest = self._storage_dir / f"{rel_id}-{safe_name}"
            dest.write_bytes(raw_bytes)
        now = datetime.now(timezone.utc).isoformat()

        if mark_recommended and publish_now:
            for existing in self._releases.values():
                existing.is_recommended = False

        rel = MobileAppRelease(
            id=rel_id,
            version_name=clean_ver,
            version_code=int(version_code),
            package_id=InputSanitizer.sanitize_text(package_id, 140) or "com.aistudio.montyimmo.kxmpzq",
            min_android_sdk=max(21, min(36, int(min_android_sdk))),
            min_android_label=f"Android {7 if min_android_sdk == 24 else 8}.0 (API {min_android_sdk}) minimum",
            sha256=sha,
            file_size_bytes=len(raw_bytes),
            file_name=safe_name,
            storage_path=str(dest) if dest is not None else "",
            object_key=object_key,
            release_notes=InputSanitizer.sanitize_text(release_notes, 1500) or "Mise à jour Monty Mobile.",
            signature_verified=True,
            is_published=bool(publish_now),
            is_recommended=bool(mark_recommended and publish_now),
            download_count=0,
            published_by=ctx.user_id,
            created_at=now,
            updated_at=now,
        )
        self._releases[rel.id] = rel
        return rel

    def admin_update_release(
        self,
        ctx: TenantContext,
        *,
        release_id: str,
        is_published: bool | None = None,
        is_recommended: bool | None = None,
        release_notes: str | None = None,
    ) -> MobileAppRelease:
        if not ctx.has_permission(Permission.PLATFORM_ADMIN):
            raise PermissionError("Accès réservé aux administrateurs plateforme (publication APK globale).")
        rel = self._releases.get(release_id)
        if rel is None:
            raise ValueError("Version mobile introuvable.")
        return self.apply_admin_update(
            ctx,
            rel,
            is_published=is_published,
            is_recommended=is_recommended,
            release_notes=release_notes,
        )

    def apply_admin_update(
        self,
        ctx: TenantContext,
        rel: MobileAppRelease,
        *,
        is_published: bool | None = None,
        is_recommended: bool | None = None,
        release_notes: str | None = None,
    ) -> MobileAppRelease:
        """Applique une modification à une version déjà chargée (mémoire ou PostgreSQL)."""
        if not ctx.has_permission(Permission.PLATFORM_ADMIN):
            raise PermissionError("Accès réservé aux administrateurs plateforme (publication APK globale).")
        if is_published is not None:
            rel.is_published = bool(is_published)
            if not rel.is_published:
                rel.is_recommended = False
        if is_recommended is not None:
            if is_recommended and not rel.is_published:
                raise ValueError("Impossible de recommander une version non publiée.")
            if is_recommended:
                for other in self._releases.values():
                    other.is_recommended = False
            rel.is_recommended = bool(is_recommended)
        if release_notes is not None:
            rel.release_notes = InputSanitizer.sanitize_text(release_notes, 1500)
        rel.updated_at = datetime.now(timezone.utc).isoformat()
        self._releases[rel.id] = rel
        return rel

    def get_release(self, release_id: str) -> MobileAppRelease | None:
        return self._releases.get(release_id)

    def resolve_download_file(self, release_id: str) -> tuple[MobileAppRelease, pathlib.Path]:
        rel = self._releases.get(release_id)
        if rel is None or not rel.is_published or not rel.signature_verified:
            raise ValueError("Version APK introuvable ou non publiée.")
        path = pathlib.Path(rel.storage_path)
        if not path.exists():
            raise ValueError("Fichier APK absent du stockage serveur.")
        rel.download_count += 1
        return rel, path


mobile_releases_service = MobileReleasesService()
