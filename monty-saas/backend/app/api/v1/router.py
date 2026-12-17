from __future__ import annotations

import base64
from datetime import datetime, timezone
import json
import time
from typing import Any, Callable
import urllib.error
import urllib.parse
import urllib.request

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import text

from app.api.v1.billing_router import billing_router
from app.api.v1.crm_router import crm_router
from app.api.v1.deps import (
    client_ip,
    enforce_auth_rate_limit,
    get_current_tenant,
    get_db_session_factory,
    get_settings,
    require_permission,
)
from app.api.v1.interconnect_router import interconnect_router
from app.api.v1.legal_agents_router import legal_agents_router
from app.api.v1.marketplace_router import marketplace_router
from app.api.v1.mobile_releases_router import mobile_releases_router
from app.api.v1.monty_ai_router import monty_ai_router
from app.api.v1.news_router import news_router
from app.api.v1.notaries_rnic_router import notaries_rnic_router
from app.api.v1.portfolio_router import portfolio_router
from app.api.v1.price_index_router import price_index_router
from app.core.config import Settings
from app.core.rbac import ROLE_PERMISSIONS, MontyRole, Permission, TenantContext, role_rank
from app.core.rgpd import compute_retention_until, redact_direct_pii_for_ai
from app.core.security import create_access_token
from app.db.postgres_repositories import PostgresAuthRepository
from app.domain.auth_and_billing import AuthService
from app.domain.country_packs import CountryCode
from app.domain.real_estate_engines import (
    BuyerMatchInput,
    DvfComparable,
    DvfValuationCriteria,
    HcsfCapacityInput,
    PropertyMatchInput,
    SearchPerimeterMode,
    TransportMode,
    compute_compatibility,
    compute_dvf_valuation_report,
    compute_hcsf_borrowing_capacity,
    estimate_sale_timeline,
    validate_dvf_comparable,
)

router = APIRouter(prefix="/api/v1")
router.include_router(news_router)
router.include_router(crm_router)
router.include_router(marketplace_router)
router.include_router(billing_router)
router.include_router(legal_agents_router)
router.include_router(portfolio_router)
router.include_router(notaries_rnic_router)
router.include_router(interconnect_router)
router.include_router(monty_ai_router)
router.include_router(mobile_releases_router)
router.include_router(price_index_router)

_auth_service = AuthService()


class HealthResponse(BaseModel):
    status: str
    version: str = "2.0.0"
    service: str
    environment: str
    database_configured: bool
    database_reachable: bool | None = None
    database_latency_ms: float | None = None
    database_required_in_production: bool = False
    storage_mode: str
    storage_backend: str = "local"
    storage_persistent: bool = False
    rls_enforced: bool | None = None
    dev_auth_enabled: bool
    redis_configured: bool
    redis_reachable: bool | None = None
    redis_latency_ms: float | None = None
    openai_configured: bool
    stripe_configured: bool
    checked_at: str = ""


@router.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check(
    response: Response,
    settings: Settings = Depends(get_settings),
    sf=Depends(get_db_session_factory),
) -> HealthResponse:
    db_reachable: bool | None = None
    db_latency_ms: float | None = None
    rls_enforced: bool | None = None
    redis_reachable: bool | None = None
    redis_latency_ms: float | None = None
    overall_status = "ok"

    if sf is None and settings.is_production:
        # Sans PostgreSQL en production, tous les domaines basculent en mémoire (données non persistées).
        overall_status = "degraded"
        # Absence totale de base = erreur de configuration permanente, pas une panne
        # transitoire : la liveness doit échouer pour qu'un déploiement non persisté
        # ne soit jamais déclaré sain (B-001). Une base configurée mais injoignable
        # reste un 200 « degraded » : elle ne doit pas faire redémarrer le service.
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    if sf is not None:
        t0 = time.perf_counter()
        try:
            async with sf() as session:
                await session.execute(text("SELECT 1"))
                # Un rôle superuser ou BYPASSRLS contourne toutes les politiques RLS :
                # l'isolation multi-agence ne tient alors que par les filtres applicatifs.
                rls_enforced = bool(
                    (
                        await session.execute(
                            text(
                                "SELECT NOT (rolsuper OR rolbypassrls) FROM pg_roles "
                                "WHERE rolname = current_user"
                            )
                        )
                    ).scalar()
                )
            db_reachable = True
            db_latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        except Exception:
            db_reachable = False
            db_latency_ms = round((time.perf_counter() - t0) * 1000, 2)
            overall_status = "degraded"

    if settings.redis_url:
        t1 = time.perf_counter()
        redis_client = None
        try:
            import redis.asyncio as aioredis

            redis_client = aioredis.from_url(
                settings.redis_url,
                socket_connect_timeout=2.0,
                socket_timeout=2.0,
            )
            pong = await redis_client.ping()
            redis_reachable = bool(pong)
            redis_latency_ms = round((time.perf_counter() - t1) * 1000, 2)
            if not redis_reachable:
                overall_status = "degraded"
        except Exception:
            redis_reachable = False
            redis_latency_ms = round((time.perf_counter() - t1) * 1000, 2)
            overall_status = "degraded"
        finally:
            if redis_client is not None:
                try:
                    await redis_client.aclose()
                except Exception:
                    pass

    return HealthResponse(
        status=overall_status,
        service="monty-saas-api",
        environment=settings.environment,
        database_configured=bool(settings.database_url),
        database_reachable=db_reachable,
        database_latency_ms=db_latency_ms,
        database_required_in_production=settings.is_production,
        storage_mode="postgresql_rls" if settings.database_url else "in_memory_fallback",
        storage_backend=settings.storage_backend_configured,
        storage_persistent=settings.storage_persistent,
        rls_enforced=rls_enforced,
        dev_auth_enabled=settings.can_issue_dev_session,
        redis_configured=bool(settings.redis_url),
        redis_reachable=redis_reachable,
        redis_latency_ms=redis_latency_ms,
        openai_configured=bool(settings.openai_api_key),
        stripe_configured=bool(settings.stripe_secret_key and settings.stripe_webhook_secret),
        checked_at=datetime.now(timezone.utc).isoformat(),
    )


class ReadinessResponse(BaseModel):
    status: str
    database_configured: bool
    database_reachable: bool | None = None
    migrations_current: bool | None = None
    migration_head: str | None = None
    migration_applied: str | None = None
    persistence_write_ok: bool | None = None
    storage_backend: str = "local"
    storage_writable: bool | None = None
    rls_enforced: bool | None = None
    checked_at: str = ""


_READINESS_CACHE: dict[str, object] = {"at": 0.0, "payload": None}
_READINESS_CACHE_TTL_SECONDS = 60.0


def _apply_readiness_http_status(
    response: Response, payload: ReadinessResponse, settings: Settings
) -> None:
    """En production, une sonde non prête doit être un échec HTTP, pas un 200 « degraded »."""
    if settings.is_production and payload.status != "ready":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE


@router.get("/health/ready", response_model=ReadinessResponse, tags=["System"])
async def readiness_check(
    response: Response,
    settings: Settings = Depends(get_settings),
    sf=Depends(get_db_session_factory),
) -> ReadinessResponse:
    """Sonde de disponibilité : config, connexion, migrations, écriture réelle et stockage.

    Les écritures sont mises en cache 60 s pour qu'un poller ne provoque pas une écriture
    (et une suppression) de fichier à chaque appel.
    """
    now_mono = time.monotonic()
    cached = _READINESS_CACHE.get("payload")
    if cached is not None and now_mono - float(_READINESS_CACHE["at"]) < _READINESS_CACHE_TTL_SECONDS:
        _apply_readiness_http_status(response, cached, settings)  # type: ignore[arg-type]
        return cached  # type: ignore[return-value]

    db_reachable: bool | None = None
    rls_enforced: bool | None = None
    persistence_write_ok: bool | None = None
    migrations_current: bool | None = None
    migration_head: str | None = None
    migration_applied: str | None = None

    if sf is not None:
        try:
            async with sf() as session:
                await session.execute(text("SELECT 1"))
            db_reachable = True
        except Exception:
            db_reachable = False

    if db_reachable:
        try:
            async with sf() as session:
                rls_enforced = bool(
                    (
                        await session.execute(
                            text(
                                "SELECT NOT (rolsuper OR rolbypassrls) FROM pg_roles "
                                "WHERE rolname = current_user"
                            )
                        )
                    ).scalar()
                )
        except Exception:
            rls_enforced = None
        try:
            async with sf() as session:
                applied = (
                    await session.execute(text("SELECT version_num FROM alembic_version"))
                ).scalar()
                migration_applied = str(applied) if applied else None
        except Exception:
            migration_applied = None

        try:
            async with sf() as session:
                async with session.begin():
                    await session.execute(
                        text("CREATE TEMP TABLE monty_health_probe (id int PRIMARY KEY, note text)")
                    )
                    await session.execute(
                        text("INSERT INTO monty_health_probe VALUES (1, 'ok')")
                    )
                    probe = (
                        await session.execute(text("SELECT note FROM monty_health_probe WHERE id = 1"))
                    ).scalar()
                    if probe != "ok":
                        raise RuntimeError("Sonde de persistance incohérente.")
            persistence_write_ok = True
        except Exception:
            persistence_write_ok = False

        try:
            import pathlib

            from alembic.config import Config as AlembicConfig
            from alembic.script import ScriptDirectory

            alembic_dir = pathlib.Path(__file__).resolve().parents[3]
            alembic_ini = alembic_dir / "alembic.ini"
            alembic_cfg = AlembicConfig(str(alembic_ini))
            alembic_cfg.set_main_option("script_location", str(alembic_dir / "alembic"))
            migration_head = ScriptDirectory.from_config(alembic_cfg).get_current_head()
            migrations_current = bool(
                migration_head and migration_applied == migration_head
            )
        except Exception:
            migrations_current = None

    storage_writable: bool | None = None
    storage_backend = settings.storage_backend_configured
    try:
        import uuid

        from app.core.storage import ObjectStorageAdapter

        adapter = ObjectStorageAdapter(settings)
        probe_key = f"_healthcheck/{uuid.uuid4().hex}.txt"
        adapter.put_bytes(
            object_key=probe_key,
            raw_bytes=b"monty-readiness",
            content_type="text/plain",
        )
        adapter.delete_object(object_key=probe_key)
        storage_writable = True
    except Exception:
        storage_writable = False

    ready = (
        db_reachable is True
        and migrations_current is True
        and persistence_write_ok is True
        and rls_enforced is True
        and (storage_writable is not False)
        and (settings.storage_persistent or not settings.is_production)
    )
    payload = ReadinessResponse(
        status="ready" if ready else "degraded",
        database_configured=bool(settings.database_url),
        database_reachable=db_reachable,
        migrations_current=migrations_current,
        migration_head=migration_head,
        migration_applied=migration_applied,
        persistence_write_ok=persistence_write_ok,
        storage_backend=storage_backend,
        storage_writable=storage_writable,
        rls_enforced=rls_enforced,
        checked_at=datetime.now(timezone.utc).isoformat(),
    )
    _READINESS_CACHE["at"] = now_mono
    _READINESS_CACHE["payload"] = payload
    _apply_readiness_http_status(response, payload, settings)
    return payload


class DevSessionRequest(BaseModel):
    user_id: str = Field(min_length=3, max_length=128)
    agency_id: str = Field(min_length=3, max_length=128)
    role: MontyRole = MontyRole.DIRECTOR


class SessionResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str = ""
    agency_id: str
    agency_name: str = ""
    display_name: str = ""
    email: str = ""
    role: MontyRole
    permissions: list[str]


@router.post("/auth/dev-session", response_model=SessionResponse, tags=["Auth"])
async def issue_dev_session(
    body: DevSessionRequest,
    settings: Settings = Depends(get_settings),
) -> SessionResponse:
    """Endpoint de développement strictement opt-in (ENABLE_DEV_AUTH=true hors production, sans SUPER_ADMIN)."""
    if not settings.can_issue_dev_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Route de session de développement désactivée.",
        )
    if body.role == MontyRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Le rôle SUPER_ADMIN ne peut pas être émis via dev-session.",
        )
    token = create_access_token(
        subject_user_id=body.user_id,
        agency_id=body.agency_id,
        role=body.role.value,
        secret=settings.effective_jwt_secret,
        ttl_seconds=settings.jwt_ttl_minutes * 60,
    )
    perms = sorted(p.value for p in ROLE_PERMISSIONS[body.role])
    return SessionResponse(
        access_token=token,
        user_id=body.user_id,
        agency_id=body.agency_id,
        role=body.role,
        permissions=perms,
    )


class RegisterAgencyRequest(BaseModel):
    agency_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=2, max_length=120)
    city: str = Field(default="Lyon", max_length=80)
    country_code: CountryCode = CountryCode.FR


@router.post("/auth/register", response_model=SessionResponse, status_code=status.HTTP_201_CREATED, tags=["Auth"])
async def register_agency_account(
    body: RegisterAgencyRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
    sf=Depends(get_db_session_factory),
) -> SessionResponse:
    enforce_auth_rate_limit(
        request,
        settings,
        scope="register",
        identity=client_ip(request, settings),
        max_requests=120,
        window_seconds=3600,
    )
    try:
        if sf is not None:
            res = await PostgresAuthRepository(sf).register_agency_director(
                agency_name=body.agency_name,
                email=body.email,
                password=body.password,
                display_name=body.display_name,
                city=body.city,
                country_code=body.country_code,
                settings=settings,
            )
        else:
            res = _auth_service.register_agency_director(
                agency_name=body.agency_name,
                email=body.email,
                password=body.password,
                display_name=body.display_name,
                city=body.city,
                country_code=body.country_code,
                settings=settings,
            )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return SessionResponse(
        access_token=res.access_token,
        user_id=res.user_id,
        agency_id=res.agency_id,
        agency_name=res.agency_name,
        display_name=res.display_name,
        email=res.email,
        role=res.role,
        permissions=res.permissions,
    )


class RegisterClientRequest(BaseModel):
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=2, max_length=120)
    role: MontyRole = MontyRole.BUYER
    country_code: CountryCode = CountryCode.FR


@router.post(
    "/auth/register-client",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Auth"],
)
async def register_client_account(
    body: RegisterClientRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
    sf=Depends(get_db_session_factory),
) -> SessionResponse:
    enforce_auth_rate_limit(
        request,
        settings,
        scope="register",
        identity=client_ip(request, settings),
        max_requests=120,
        window_seconds=3600,
    )
    try:
        if sf is not None:
            res = await PostgresAuthRepository(sf).register_client_account(
                email=body.email,
                password=body.password,
                display_name=body.display_name,
                role=body.role,
                country_code=body.country_code,
                settings=settings,
            )
        else:
            res = _auth_service.register_client_account(
                email=body.email,
                password=body.password,
                display_name=body.display_name,
                role=body.role,
                country_code=body.country_code,
                settings=settings,
            )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return SessionResponse(
        access_token=res.access_token,
        user_id=res.user_id,
        agency_id=res.agency_id,
        agency_name=res.agency_name,
        display_name=res.display_name,
        email=res.email,
        role=res.role,
        permissions=res.permissions,
    )


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=8, max_length=128)


@router.post("/auth/login", response_model=SessionResponse, tags=["Auth"])
async def login_account(
    body: LoginRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
    sf=Depends(get_db_session_factory),
) -> SessionResponse:
    ip = client_ip(request, settings)
    enforce_auth_rate_limit(
        request, settings, scope="login-ip", identity=ip, max_requests=120, window_seconds=300
    )
    enforce_auth_rate_limit(
        request,
        settings,
        scope="login-account",
        identity=f"{ip}:{body.email.strip().lower()}",
        max_requests=20,
        window_seconds=900,
    )
    try:
        if sf is not None:
            res = await PostgresAuthRepository(sf).login(
                email=body.email,
                password=body.password,
                settings=settings,
            )
        else:
            res = _auth_service.login(
                email=body.email,
                password=body.password,
                settings=settings,
            )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    return SessionResponse(
        access_token=res.access_token,
        user_id=res.user_id,
        agency_id=res.agency_id,
        agency_name=res.agency_name,
        display_name=res.display_name,
        email=res.email,
        role=res.role,
        permissions=res.permissions,
    )


class CreateTeamInviteRequest(BaseModel):
    target_email: str = Field(min_length=5, max_length=160)
    target_name: str = Field(default="", max_length=120)
    role: MontyRole = MontyRole.AGENT


@router.post("/team/invites", status_code=status.HTTP_201_CREATED, tags=["Équipe & Invitations"])
async def create_team_invite(
    body: CreateTeamInviteRequest,
    ctx: TenantContext = Depends(require_permission(Permission.TEAM_MANAGE)),
    sf=Depends(get_db_session_factory),
) -> dict:
    try:
        if sf is not None:
            inv = await PostgresAuthRepository(sf).create_invite(
                ctx,
                target_email=body.target_email,
                target_name=body.target_name,
                role=body.role,
            )
        else:
            inv = _auth_service.create_invite(
                ctx,
                target_email=body.target_email,
                target_name=body.target_name,
                role=body.role,
            )
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {
        "invite_id": inv.id,
        "invite_code": inv.invite_code,
        "target_email": inv.target_email,
        "role": inv.role.value,
        "expires_at": inv.expires_at,
    }


class ClaimInviteRequest(BaseModel):
    invite_code: str = Field(min_length=8, max_length=128)
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(default="", max_length=120)
    # Identité du destinataire : obligatoire, doit correspondre à l'invitation.
    email: str = Field(min_length=5, max_length=160)


@router.post("/team/invites/claim", response_model=SessionResponse, tags=["Équipe & Invitations"])
async def claim_team_invite(
    body: ClaimInviteRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
    sf=Depends(get_db_session_factory),
) -> SessionResponse:
    enforce_auth_rate_limit(
        request,
        settings,
        scope="claim",
        identity=client_ip(request, settings),
        max_requests=120,
        window_seconds=3600,
    )
    try:
        if sf is not None:
            res = await PostgresAuthRepository(sf).claim_invite(
                invite_code=body.invite_code,
                password=body.password,
                display_name=body.display_name,
                email=body.email,
                settings=settings,
            )
        else:
            res = _auth_service.claim_invite(
                invite_code=body.invite_code,
                password=body.password,
                display_name=body.display_name,
                email=body.email,
                settings=settings,
            )
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return SessionResponse(
        access_token=res.access_token,
        user_id=res.user_id,
        agency_id=res.agency_id,
        agency_name=res.agency_name,
        display_name=res.display_name,
        email=res.email,
        role=res.role,
        permissions=res.permissions,
    )


class AuthenticatedClaimInviteRequest(BaseModel):
    invite_code: str = Field(min_length=8, max_length=128)
    display_name: str = Field(default="", max_length=120)
    # Doit correspondre à l'adresse de l'invitation **et** à celle du compte connecté.
    email: str = Field(min_length=5, max_length=160)


@router.post(
    "/team/invites/claim-authenticated",
    response_model=SessionResponse,
    tags=["Équipe & Invitations"],
)
async def claim_team_invite_authenticated(
    body: AuthenticatedClaimInviteRequest,
    ctx: TenantContext = Depends(get_current_tenant),
    settings: Settings = Depends(get_settings),
    sf=Depends(get_db_session_factory),
) -> SessionResponse:
    """Réclame une invitation pour un compte **déjà existant** (session requise).

    Le contexte RLS signé porte le `sub` du compte : le RPC n'accepte de rattacher
    l'invitation qu'à ce compte, et refuse toute adresse qui n'est pas la sienne.
    """
    try:
        if sf is not None:
            res = await PostgresAuthRepository(sf).claim_invite(
                invite_code=body.invite_code,
                password="",
                display_name=body.display_name,
                email=body.email,
                settings=settings,
                actor=ctx,
            )
        else:
            res = _auth_service.claim_invite(
                invite_code=body.invite_code,
                password="",
                display_name=body.display_name,
                email=body.email,
                settings=settings,
                actor=ctx,
            )
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return SessionResponse(
        access_token=res.access_token,
        user_id=res.user_id,
        agency_id=res.agency_id,
        agency_name=res.agency_name,
        display_name=res.display_name,
        email=res.email,
        role=res.role,
        permissions=res.permissions,
    )


@router.get("/team/members", tags=["Équipe & Invitations"])
async def list_team_members(
    ctx: TenantContext = Depends(require_permission(Permission.TEAM_MANAGE)),
    sf=Depends(get_db_session_factory),
) -> dict:
    if sf is not None:
        members = await PostgresAuthRepository(sf).list_team_members(ctx)
    else:
        members = _auth_service.list_team_members(ctx)
    return {"count": len(members), "members": members}


class FirebaseExchangeRequest(BaseModel):
    id_token: str = Field(min_length=20, max_length=8192)
    preferred_role: MontyRole = MontyRole.BUYER
    agency_id: str = Field(default="agency-france-reseau", max_length=128)


def _decode_jwt_payload_unverified(token: str) -> dict[str, Any]:
    parts = token.strip().split(".")
    if len(parts) != 3:
        raise ValueError("Format JWT Firebase invalide.")
    payload_b64 = parts[1] + ("=" * ((4 - len(parts[1]) % 4) % 4))
    raw = base64.urlsafe_b64decode(payload_b64.encode("ascii"))
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Payload JWT invalide.")
    return data


def _verify_firebase_token_via_google(
    id_token: str,
    *,
    settings: Settings,
    transport: Callable[[str, float], tuple[int, dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    def _default_get(url: str, timeout_s: float) -> tuple[int, dict[str, Any]]:
        req = urllib.request.Request(url, headers={"Accept": "application/json"}, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                raw = resp.read().decode("utf-8")
                return int(getattr(resp, "status", 200)), json.loads(raw) if raw else {}
        except urllib.error.HTTPError as err:
            return int(err.code), {}

    getter = transport or _default_get
    qs = urllib.parse.urlencode({"id_token": id_token.strip()})
    code, claims = getter(f"https://oauth2.googleapis.com/tokeninfo?{qs}", 6.0)
    if code != 200 or not isinstance(claims, dict):
        raise ValueError("Jeton Firebase/Google rejeté lors de la vérification.")

    sub = str(claims.get("sub") or claims.get("user_id") or "").strip()
    if not sub:
        raise ValueError("Identifiant utilisateur Firebase (sub) absent.")

    # Google tokeninfo doit fournir les deux dates JWT. Ne pas traiter une
    # absence de claim comme une session valide : cela affaiblirait l'expiration.
    def _numeric_date(name: str) -> int:
        value = claims.get(name)
        if isinstance(value, bool) or not (
            isinstance(value, int) or (isinstance(value, str) and value.isdecimal())
        ):
            raise ValueError(f"Claim Firebase {name} absent ou invalide.")
        return int(value)

    now = int(time.time())
    issued_at = _numeric_date("iat")
    expires_at = _numeric_date("exp")
    if issued_at <= 0 or expires_at <= issued_at:
        raise ValueError("Dates iat/exp du jeton Firebase invalides.")
    if issued_at > now + 60:
        raise ValueError("Jeton Firebase émis dans le futur.")
    if expires_at <= now:
        raise ValueError("Jeton Firebase expiré.")
    if expires_at - issued_at > 3660:
        raise ValueError("Durée de validité du jeton Firebase excessive.")

    project_id = (settings.firebase_project_id or "").strip()
    if not project_id:
        raise ValueError("FIREBASE_PROJECT_ID non configuré : vérification du jeton impossible.")
    aud = str(claims.get("aud") or "").strip()
    if aud != project_id:
        raise ValueError("Jeton émis pour un autre projet Firebase (aud).")
    expected_iss = f"https://securetoken.google.com/{project_id}"
    iss = str(claims.get("iss") or "").strip()
    if iss != expected_iss:
        raise ValueError("Émetteur du jeton Firebase invalide (iss).")
    return claims


_DEFAULT_PUBLIC_AGENCY_ID = "agency-france-reseau"
_PRO_FIREBASE_ROLES = frozenset({MontyRole.DIRECTOR, MontyRole.ADMIN, MontyRole.AGENT, MontyRole.ASSISTANT})


def _resolve_firebase_role(claims: dict[str, Any], preferred_role: MontyRole) -> MontyRole:
    """Rôle SaaS maximal accordé après vérification du jeton Firebase (fail-closed).

    - sans claim serveur ``staff``/``advisor`` : jamais un rôle pro ;
    - claim ``advisor`` : plafonné à AGENT (jamais DIRECTOR/ADMIN) ;
    - claim ``staff`` : au plus le rôle pro demandé, jamais SUPER_ADMIN.
    """
    safe_claims = claims if isinstance(claims, dict) else {}
    pref = preferred_role if isinstance(preferred_role, MontyRole) else MontyRole.BUYER
    is_staff = safe_claims.get("staff") is True
    is_advisor = safe_claims.get("advisor") is True
    client_role = pref if pref in (MontyRole.BUYER, MontyRole.SELLER) else MontyRole.BUYER

    if not (is_staff or is_advisor):
        return client_role
    if is_staff:
        if pref in (MontyRole.DIRECTOR, MontyRole.ADMIN, MontyRole.AGENT, MontyRole.ASSISTANT):
            return pref
        return client_role
    if pref in (MontyRole.BUYER, MontyRole.SELLER):
        return pref
    return MontyRole.AGENT



def _cap_firebase_role_to_membership(role: MontyRole, membership_role: str) -> MontyRole:
    """Un claim Firebase staff ne peut jamais dépasser le rôle persistant de l'agence."""
    try:
        persisted_role = MontyRole(str(membership_role).strip().upper())
    except ValueError as exc:
        raise PermissionError("Rôle d'appartenance invalide : accès professionnel refusé.") from exc

    if role not in _PRO_FIREBASE_ROLES:
        return role
    if persisted_role not in _PRO_FIREBASE_ROLES:
        raise PermissionError("Le compte ne possède pas de rôle professionnel actif dans cette agence.")
    if role_rank(role) > role_rank(persisted_role):
        return persisted_role
    return role


def _resolve_firebase_agency(
    role: MontyRole,
    requested_agency: str,
    memberships: list[dict[str, Any]],
) -> str:
    """Agence du JWT, dérivée des appartenances ACTIVE persistées (jamais du client seul)."""
    requested = (requested_agency or "").strip()
    allowed = [str(item["agency_id"]) for item in memberships if item.get("agency_id")]
    if allowed:
        if requested and requested in allowed:
            return requested
        if requested and requested != _DEFAULT_PUBLIC_AGENCY_ID:
            raise PermissionError("L'agence demandée ne correspond à aucune appartenance active.")
        return allowed[0]
    if role in _PRO_FIREBASE_ROLES:
        raise PermissionError("Aucune appartenance active : rôle professionnel refusé.")
    if requested and requested != _DEFAULT_PUBLIC_AGENCY_ID:
        raise PermissionError("Aucune appartenance active : agence demandée refusée.")
    return _DEFAULT_PUBLIC_AGENCY_ID


@router.post("/auth/firebase-exchange", response_model=SessionResponse, tags=["Auth"])
async def exchange_firebase_session(
    body: FirebaseExchangeRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
    sf=Depends(get_db_session_factory),
) -> SessionResponse:
    """Échange un Firebase ID Token vérifié contre un JWT SaaS Monty (convergence Mobile <-> SaaS)."""
    enforce_auth_rate_limit(
        request,
        settings,
        scope="firebase",
        identity=client_ip(request, settings),
        max_requests=120,
        window_seconds=3600,
    )
    if not (settings.firebase_project_id or "").strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="FIREBASE_PROJECT_ID non configuré : échange de session refusé.",
        )
    try:
        claims = _verify_firebase_token_via_google(body.id_token, settings=settings)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    uid = str(claims.get("sub") or claims.get("user_id") or "")
    email = str(claims.get("email") or "").strip().lower()
    display_name = str(claims.get("name") or email.split("@")[0] or "Utilisateur Mobile")
    if not email or claims.get("email_verified") not in (True, "true", "True"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Adresse e-mail Firebase vérifiée obligatoire.",
        )

    if not uid:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Identifiant Firebase absent.")

    eff_role = _resolve_firebase_role(claims, body.preferred_role)
    if sf is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Base de données indisponible : vérification d'appartenance impossible.",
        )
    repo = PostgresAuthRepository(sf)
    memberships = await repo.list_active_memberships_for_email(email)
    agency_name = "Monty Connect Mobile"
    if memberships:
        try:
            safe_agency = _resolve_firebase_agency(eff_role, body.agency_id, memberships)
        except PermissionError as exc:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
        selected = next(
            (m for m in memberships if str(m.get("agency_id")) == safe_agency),
            None,
        )
        if selected is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Aucune appartenance active pour cette agence.",
            )
        try:
            eff_role = _cap_firebase_role_to_membership(eff_role, str(selected.get("role") or ""))
        except PermissionError as exc:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
        internal_user_id = str(selected["user_id"])
    else:
        if eff_role not in (MontyRole.BUYER, MontyRole.SELLER):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Aucune appartenance active : rôle professionnel refusé.",
            )
        requested = (body.agency_id or "").strip()
        if requested and requested != _DEFAULT_PUBLIC_AGENCY_ID:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Aucune appartenance active : agence demandée refusée.",
            )
        created = await repo.resolve_firebase_client(
            firebase_uid=uid,
            email=email,
            display_name=display_name,
            role=eff_role,
            country_code=CountryCode.FR,
        )
        if created is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Un compte existe déjà pour cet e-mail : connectez-vous avec votre mot de passe.",
            )
        internal_user_id = str(created["user_id"])
        safe_agency = str(created["agency_id"])
        agency_name = str(created.get("agency_name") or agency_name)
        eff_role = MontyRole(str(created.get("role") or eff_role.value))

    token = create_access_token(
        subject_user_id=internal_user_id,
        agency_id=safe_agency,
        role=eff_role.value,
        secret=settings.effective_jwt_secret,
        ttl_seconds=settings.jwt_ttl_minutes * 60,
        email=email,
    )
    perms = sorted(p.value for p in ROLE_PERMISSIONS[eff_role])
    return SessionResponse(
        access_token=token,
        user_id=internal_user_id,
        agency_id=safe_agency,
        agency_name=agency_name,
        display_name=display_name,
        email=email,
        role=eff_role,
        permissions=perms,
    )


@router.get("/auth/me", tags=["Auth"])
async def get_me(ctx: TenantContext = Depends(get_current_tenant)) -> dict:
    return {
        "user_id": ctx.user_id,
        "agency_id": ctx.agency_id,
        "role": ctx.role.value,
        "permissions": sorted(p.value for p in ROLE_PERMISSIONS[ctx.role]),
    }


class HcsfRequest(BaseModel):
    monthly_net_income: int = Field(ge=0, le=1_000_000)
    existing_monthly_credits: int = Field(default=0, ge=0, le=500_000)
    down_payment: int = Field(default=0, ge=0, le=50_000_000)
    duration_years: int = Field(default=25, ge=5, le=30)
    interest_rate_percent: float = Field(default=3.35, ge=0.0, le=15.0)
    insurance_rate_percent: float = Field(default=0.32, ge=0.0, le=3.0)
    max_debt_ratio_percent: float = Field(default=35.0, ge=10.0, le=45.0)
    notary_rate_percent: float = Field(default=7.8, ge=0.0, le=15.0)
    is_vefa_neuf: bool = False


@router.post("/calculators/hcsf", tags=["Calculators"])
async def calculate_hcsf(
    body: HcsfRequest,
    _ctx: TenantContext = Depends(require_permission(Permission.FINANCE_SIMULATE)),
) -> dict:
    res = compute_hcsf_borrowing_capacity(
        HcsfCapacityInput(
            monthly_net_income=body.monthly_net_income,
            existing_monthly_credits=body.existing_monthly_credits,
            down_payment=body.down_payment,
            duration_years=body.duration_years,
            interest_rate_percent=body.interest_rate_percent,
            insurance_rate_percent=body.insurance_rate_percent,
            max_debt_ratio_percent=body.max_debt_ratio_percent,
            notary_rate_percent=body.notary_rate_percent,
            is_vefa_neuf=body.is_vefa_neuf,
        )
    )
    return {
        "max_monthly_debt_total": res.max_monthly_debt_total,
        "max_monthly_loan_payment": res.max_monthly_loan_payment,
        "max_borrowed_capital": res.max_borrowed_capital,
        "max_total_project_budget": res.max_total_project_budget,
        "max_property_price_net": res.max_property_price_net,
        "estimated_notary_fees": res.estimated_notary_fees,
        "total_credit_cost": res.total_credit_cost,
        "effective_debt_ratio_percent": res.effective_debt_ratio_percent,
        "remainder_to_live": res.remainder_to_live,
        "is_hcsf_ratio_compliant": res.is_hcsf_ratio_compliant,
        "is_hcsf_duration_compliant": res.is_hcsf_duration_compliant,
        "duration_scenarios": [
            {
                "duration_years": s.duration_years,
                "max_borrowed_capital": s.max_borrowed_capital,
                "max_property_price_net": s.max_property_price_net,
                "is_hcsf_compliant": s.is_hcsf_compliant,
            }
            for s in res.duration_scenarios
        ],
    }


class MatchingRequest(BaseModel):
    price: int = Field(ge=10_000, le=50_000_000)
    estimated_works: int = Field(default=0, ge=0, le=5_000_000)
    sector: str
    property_type: str
    surface: int = Field(ge=5, le=5000)
    bedrooms: int = Field(ge=0, le=30)
    rooms: int = Field(default=1, ge=0, le=30)
    dpe: str = "NC"
    exterior: str = ""
    parking: str = ""
    environment: str = ""
    transports: str = ""
    floor: str = ""
    latitude: float = 43.6108
    longitude: float = 3.8767
    buyer_budget_max: int = Field(ge=10_000, le=50_000_000)
    buyer_budget_min: int = Field(default=0, ge=0, le=50_000_000)
    buyer_sectors: list[str] = Field(default_factory=list)
    buyer_property_type: str = ""
    buyer_property_types: list[str] = Field(default_factory=list)
    buyer_min_surface: float = Field(default=0, ge=0, le=5000)
    buyer_max_surface: float | None = Field(default=None, ge=0, le=5000)
    buyer_min_rooms: int = Field(default=0, ge=0, le=30)
    buyer_max_rooms: int | None = Field(default=None, ge=0, le=30)
    buyer_min_bedrooms: int = Field(default=0, ge=0, le=30)
    buyer_max_bedrooms: int | None = Field(default=None, ge=0, le=30)
    buyer_essential_criteria: list[str] = Field(default_factory=list)
    search_mode: SearchPerimeterMode = SearchPerimeterMode.SECTOR_LIST
    search_center_lat: float = 0.0
    search_center_lon: float = 0.0
    search_center_address: str = ""
    search_radius_km: int = 5
    search_max_travel_minutes: int = 20
    search_transport_mode: TransportMode = TransportMode.TRAM

    @model_validator(mode="after")
    def validate_buyer_criteria_ranges(self) -> "MatchingRequest":
        if self.buyer_max_rooms is not None and self.buyer_max_rooms < self.buyer_min_rooms:
            raise ValueError("Le nombre de pièces maximum doit être supérieur ou égal au minimum.")
        if self.buyer_max_surface is not None and self.buyer_max_surface < self.buyer_min_surface:
            raise ValueError("La surface maximum doit être supérieure ou égale au minimum.")
        if self.buyer_max_bedrooms is not None and self.buyer_max_bedrooms < self.buyer_min_bedrooms:
            raise ValueError("Le nombre de chambres maximum doit être supérieur ou égal au minimum.")
        if self.buyer_budget_min and self.buyer_budget_min > self.buyer_budget_max:
            raise ValueError("Le budget minimum doit être inférieur ou égal au budget maximum.")
        return self


@router.post("/calculators/matching", tags=["Calculators"])
async def calculate_matching(
    body: MatchingRequest,
    _ctx: TenantContext = Depends(require_permission(Permission.MATCHING_RUN)),
) -> dict:
    res = compute_compatibility(
        PropertyMatchInput(
            price=body.price,
            estimated_works=body.estimated_works,
            sector=body.sector,
            property_type=body.property_type,
            surface=body.surface,
            bedrooms=body.bedrooms,
            rooms=body.rooms,
            dpe=body.dpe,
            exterior=body.exterior,
            parking=body.parking,
            environment=body.environment,
            transports=body.transports,
            floor=body.floor,
            latitude=body.latitude,
            longitude=body.longitude,
        ),
        BuyerMatchInput(
            budget_max=body.buyer_budget_max,
            sectors=body.buyer_sectors,
            property_type=body.buyer_property_type,
            min_surface=body.buyer_min_surface,
            min_rooms=body.buyer_min_rooms,
            essential_criteria=body.buyer_essential_criteria,
            max_surface=body.buyer_max_surface,
            max_rooms=body.buyer_max_rooms,
            property_types=body.buyer_property_types,
            budget_min=body.buyer_budget_min,
            min_bedrooms=body.buyer_min_bedrooms,
            max_bedrooms=body.buyer_max_bedrooms,
            search_mode=body.search_mode,
            search_center_lat=body.search_center_lat,
            search_center_lon=body.search_center_lon,
            search_center_address=body.search_center_address,
            search_radius_km=body.search_radius_km,
            search_max_travel_minutes=body.search_max_travel_minutes,
            search_transport_mode=body.search_transport_mode,
        ),
    )
    return {
        "score": res.score,
        "matched_criteria": res.matched_criteria,
        "incompatible_criteria": res.incompatible_criteria,
    }


class DvfComparableIn(BaseModel):
    mutation_id: str = Field(min_length=1, max_length=80)
    date_mutation: str = Field(min_length=8, max_length=20)
    year: int = Field(ge=2014, le=2035)
    price_euro: int = Field(ge=15000, le=50_000_000)
    surface_m2: int = Field(ge=10, le=2500)
    property_type: str = Field(min_length=2, max_length=40)
    distance_meters: int = Field(ge=0, le=5000)

    @model_validator(mode="after")
    def _validate_coherent_price_per_m2(self) -> "DvfComparableIn":
        validate_dvf_comparable(
            mutation_id=self.mutation_id,
            year=self.year,
            price_euro=self.price_euro,
            surface_m2=self.surface_m2,
        )
        return self


class DvfEstimationRequest(BaseModel):
    comparables: list[DvfComparableIn]
    property_kind: str
    surface_m2: int = Field(ge=5, le=5000)
    dpe: str = "C"
    condition_label: str = "Bon état"
    provided_docs_ratio: float = Field(default=0.5, ge=0.0, le=1.0)
    floor_and_elevator: str = "Étage avec ascenseur"
    view_and_exposure: str = "Lumineux / Traversant SO"
    exterior_type: str = "Balcon / Loggia"
    parking_type: str = "Place parking privée"
    environment_calm: str = "Urbain standard"


@router.post("/calculators/dvf", tags=["Calculators"])
async def calculate_dvf(
    body: DvfEstimationRequest,
    _ctx: TenantContext = Depends(require_permission(Permission.ESTIMATION_RUN)),
) -> dict:
    report = compute_dvf_valuation_report(
        comparables=[
            DvfComparable(
                mutation_id=c.mutation_id,
                date_mutation=c.date_mutation,
                year=c.year,
                price_euro=c.price_euro,
                surface_m2=c.surface_m2,
                property_type=c.property_type,
                distance_meters=c.distance_meters,
            )
            for c in body.comparables
        ],
        property_kind=body.property_kind,
        surface_m2=body.surface_m2,
        dpe=body.dpe,
        condition_label=body.condition_label,
        provided_docs_ratio=body.provided_docs_ratio,
        criteria=DvfValuationCriteria(
            floor_and_elevator=body.floor_and_elevator,
            view_and_exposure=body.view_and_exposure,
            exterior_type=body.exterior_type,
            parking_type=body.parking_type,
            environment_calm=body.environment_calm,
        ),
    )
    return {
        "estimated_low_euro": report.estimated_low_euro,
        "estimated_mid_euro": report.estimated_mid_euro,
        "estimated_high_euro": report.estimated_high_euro,
        "raw_dvf_price_m2": report.raw_dvf_price_m2,
        "adjusted_price_m2": report.adjusted_price_m2,
        "total_adjustment_percent": report.total_adjustment_percent,
        "valuation_score": report.valuation_score,
        "score_label": report.score_label,
        "comparables_used_count": report.comparables_used_count,
        "outliers_removed_count": report.outliers_removed_count,
        "expanded_to_neighbor_sector": report.expanded_to_neighbor_sector,
        "min_sample_required": report.min_sample_required,
        "confidence_index": report.confidence_index,
        "confidence_label": report.confidence_label,
        "data_date": report.data_date,
        "disclaimer": report.disclaimer,
        "justifications": report.justifications,
    }


class SaleTimelineRequest(BaseModel):
    sector_name: str
    property_kind: str
    asking_price_euro: int = Field(default=0, ge=0)
    surface_m2: int = Field(ge=0)
    dpe: str = "C"
    condition_label: str = "Bon état"
    dvf_price_m2: int = 0
    dvf_count: int = 0
    photo_count: int = 0
    provided_docs_ratio: float = 0.0
    mandate_type: str = ""


@router.post("/calculators/sale-timeline", tags=["Calculators"])
async def calculate_sale_timeline(
    body: SaleTimelineRequest,
    _ctx: TenantContext = Depends(require_permission(Permission.ESTIMATION_RUN)),
) -> dict:
    est = estimate_sale_timeline(
        sector_name=body.sector_name,
        property_kind=body.property_kind,
        asking_price_euro=body.asking_price_euro,
        surface_m2=body.surface_m2,
        dpe=body.dpe,
        condition_label=body.condition_label,
        dvf_price_m2=body.dvf_price_m2,
        dvf_count=body.dvf_count,
        photo_count=body.photo_count,
        provided_docs_ratio=body.provided_docs_ratio,
        mandate_type=body.mandate_type,
    )
    return {
        "status": est.status,
        "low_days": est.low_days,
        "likely_days": est.likely_days,
        "high_days": est.high_days,
        "confidence_label": est.confidence_label,
        "warnings": est.warnings,
    }


class RgpdRetentionCheckRequest(BaseModel):
    legal_basis: str
    sample_prompt_text: str = ""


@router.post("/rgpd/policy-check", tags=["RGPD"])
async def rgpd_policy_check(
    body: RgpdRetentionCheckRequest,
    _ctx: TenantContext = Depends(get_current_tenant),
) -> dict:
    return {
        "retention_until": compute_retention_until(body.legal_basis).isoformat(),
        "redacted_prompt_preview": redact_direct_pii_for_ai(body.sample_prompt_text),
    }
