from __future__ import annotations

import asyncio
import json
import os
import signal
import socket
import subprocess
import sys
import time
import unittest
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from arq.connections import RedisSettings, create_pool
from arq.jobs import Job, JobStatus
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import load_settings  # noqa: E402
from app.core.rbac import MontyRole, TenantContext  # noqa: E402
from app.db.postgres_repositories import PostgresAuthRepository  # noqa: E402
from app.db.session import normalize_async_pg_url, tenant_db_session  # noqa: E402

_TEST_DB_URL = os.environ.get("TEST_DATABASE_URL", "").strip()
_TEST_DB_URL_SYNC = os.environ.get("TEST_DATABASE_URL_SYNC", "").strip() or _TEST_DB_URL
_TEST_REDIS_URL = os.environ.get("TEST_REDIS_URL", "").strip()
_TEST_RLS_SECRET = "monty-arq-restart-rls-secret-0123456789abcdef"
_TEST_JWT_SECRET = "monty-arq-restart-jwt-secret-0123456789abcdef"
_TOTAL_ROWS = 1500


def _sync_dsn(raw: str) -> str:
    return (
        raw.replace("postgresql+asyncpg://", "postgresql://", 1)
        .replace("postgresql+psycopg://", "postgresql://", 1)
        .replace("postgres://", "postgresql://", 1)
    )


def _provision_rls_secret() -> None:
    os.environ["RLS_CONTEXT_SECRET"] = _TEST_RLS_SECRET
    os.environ["JWT_SECRET"] = _TEST_JWT_SECRET
    with psycopg.connect(_sync_dsn(_TEST_DB_URL_SYNC)) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT to_regprocedure('public.monty_set_rls_context_secret(text)')")
            if cur.fetchone()[0] is not None:
                cur.execute("SELECT monty_set_rls_context_secret(%s)", (_TEST_RLS_SECRET,))
        conn.commit()


def _read_rls_secret() -> str | None:
    """Capture le secret DB existant pour ne pas polluer les suites suivantes."""
    with psycopg.connect(_sync_dsn(_TEST_DB_URL_SYNC)) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT to_regclass('monty_private.rls_context_secrets')")
            if cur.fetchone()[0] is None:
                return None
            cur.execute("SELECT secret FROM monty_private.rls_context_secrets WHERE singleton")
            row = cur.fetchone()
        conn.commit()
    return str(row[0]) if row else None


def _restore_rls_secret(secret: str | None) -> None:
    if not secret:
        return
    with psycopg.connect(_sync_dsn(_TEST_DB_URL_SYNC)) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT to_regprocedure('public.monty_set_rls_context_secret(text)')")
            if cur.fetchone()[0] is not None:
                cur.execute("SELECT monty_set_rls_context_secret(%s)", (secret,))
        conn.commit()


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _csv_payload(prefix: str, total: int) -> str:
    lines = ["nom;email;ville;role;budget;base_legale"]
    for idx in range(total):
        lines.append(
            f"ARQ {prefix} {idx};arq-{prefix}-{idx}@example.test;Lyon;ACQUEREUR;250000;CONSENT"
        )
    return "\n".join(lines)


@unittest.skipUnless(
    _TEST_DB_URL and _TEST_REDIS_URL,
    "TEST_DATABASE_URL et TEST_REDIS_URL requis pour le test ARQ réel.",
)
class ArqWorkerRestartIntegrationTests(unittest.IsolatedAsyncioTestCase):
    """Redémarre réellement API et worker ARQ pendant un import PostgreSQL."""

    @classmethod
    def setUpClass(cls) -> None:
        cls._previous_rls_secret = os.environ.get("RLS_CONTEXT_SECRET")
        cls._previous_jwt_secret = os.environ.get("JWT_SECRET")
        cls._previous_database_url = os.environ.get("DATABASE_URL")
        os.environ.setdefault("DATABASE_URL", _TEST_DB_URL)
        cls._previous_db_secret = _read_rls_secret()
        _provision_rls_secret()

    @classmethod
    def tearDownClass(cls) -> None:
        _restore_rls_secret(cls._previous_db_secret)
        for name, previous in (
            ("RLS_CONTEXT_SECRET", cls._previous_rls_secret),
            ("JWT_SECRET", cls._previous_jwt_secret),
            ("DATABASE_URL", cls._previous_database_url),
        ):
            if previous is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = previous

    async def asyncSetUp(self) -> None:
        self.artifact_dir = Path(os.environ.get("TEST_ARTIFACT_DIR", "artifacts/arq-restart"))
        self.artifact_dir.mkdir(parents=True, exist_ok=True)
        self._processes: list[tuple[subprocess.Popen, object]] = []
        self._log_paths: dict[str, Path] = {}

        self.engine = create_async_engine(normalize_async_pg_url(_TEST_DB_URL), pool_pre_ping=True)
        self.sf = async_sessionmaker(self.engine, expire_on_commit=False)
        suffix = uuid.uuid4().hex[:10]
        auth = PostgresAuthRepository(self.sf)
        registered = await auth.register_agency_director(
            agency_name=f"ARQ Restart {suffix}",
            email=f"arq.restart.{suffix}@monty-test.fr",
            password="MontySecurePassword2026!",
            display_name="ARQ Restart Director",
            city="Lyon",
            settings=load_settings(),
        )
        self.agency_id = registered.agency_id
        self.actor_user_id = registered.user_id
        self.tenant = TenantContext(
            user_id=self.actor_user_id,
            agency_id=self.agency_id,
            role=MontyRole.DIRECTOR,
        )
        self.pool = await create_pool(RedisSettings.from_dsn(_TEST_REDIS_URL))

    async def asyncTearDown(self) -> None:
        for process, handle in self._processes:
            self._terminate(process)
            try:
                handle.close()
            except Exception:
                pass
        close = getattr(self.pool, "aclose", None)
        if close is not None:
            await close()
        else:
            await self.pool.close()
        await self.engine.dispose()

    def _subprocess_env(self) -> dict[str, str]:
        env = {**os.environ}
        env.update(
            {
                "DATABASE_URL": _TEST_DB_URL,
                "DATABASE_URL_SYNC": _TEST_DB_URL_SYNC,
                "REDIS_URL": _TEST_REDIS_URL,
                "RLS_CONTEXT_SECRET": _TEST_RLS_SECRET,
                "JWT_SECRET": _TEST_JWT_SECRET,
                "ENVIRONMENT": "development",
                "ENABLE_DEV_AUTH": "true",
                "PYTHONPATH": str(BACKEND_DIR),
            }
        )
        return env

    def _start(self, name: str, argv: list[str]) -> subprocess.Popen:
        log_path = self.artifact_dir / f"{name}.log"
        self._log_paths[name] = log_path
        handle = log_path.open("w", encoding="utf-8")
        process = subprocess.Popen(
            argv,
            cwd=str(BACKEND_DIR),
            env=self._subprocess_env(),
            stdout=handle,
            stderr=subprocess.STDOUT,
            text=True,
            start_new_session=True,
        )
        self._processes.append((process, handle))
        return process

    def _start_worker(self, name: str) -> subprocess.Popen:
        return self._start(
            name,
            [sys.executable, "-m", "arq", "app.workers.redis_tasks.WorkerSettings"],
        )

    def _start_api(self, name: str, port: int) -> subprocess.Popen:
        return self._start(
            name,
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--log-level",
                "warning",
            ],
        )

    def _terminate(self, process: subprocess.Popen) -> None:
        if process.poll() is not None:
            return
        try:
            os.killpg(process.pid, signal.SIGTERM)
            process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=10)

    def _wait_for_http(self, port: int, process: subprocess.Popen, name: str) -> None:
        url = f"http://127.0.0.1:{port}/api/v1/health"
        deadline = time.time() + 45
        while time.time() < deadline:
            if process.poll() is not None:
                raise AssertionError(f"{name} s'est arrêté avant le health check.")
            try:
                with urllib.request.urlopen(url, timeout=1) as response:
                    if response.status == 200:
                        return
            except Exception:
                time.sleep(0.3)
        raise AssertionError(f"Health check API impossible pour {name}.")

    async def _contact_count(self) -> int:
        async with tenant_db_session(self.sf, self.tenant) as session:
            return int((await session.execute(text("SELECT count(*) FROM crm_contacts"))).scalar_one())

    async def _contact_counts(self) -> tuple[int, int]:
        async with tenant_db_session(self.sf, self.tenant) as session:
            row = (
                await session.execute(
                    text(
                        "SELECT count(*) AS total, count(DISTINCT email) AS distinct_emails "
                        "FROM crm_contacts WHERE email IS NOT NULL"
                    )
                )
            ).one()
        return int(row.total), int(row.distinct_emails)

    async def _wait_for_partial(self, timeout: float = 60) -> int:
        deadline = time.time() + timeout
        while time.time() < deadline:
            count = await self._contact_count()
            if 0 < count < _TOTAL_ROWS:
                return count
            if count >= _TOTAL_ROWS:
                raise AssertionError("Le job a terminé avant l'interruption attendue.")
            await asyncio.sleep(0.15)
        raise AssertionError("Aucune progression PostgreSQL observée avant l'interruption.")

    async def _wait_for_job(self, job_id: str, timeout: float = 180) -> JobStatus:
        job = Job(job_id, self.pool)
        deadline = time.time() + timeout
        while time.time() < deadline:
            status = await job.status()
            if status == JobStatus.complete:
                return status
            await asyncio.sleep(0.5)
        raise AssertionError(f"Job ARQ {job_id} non terminé après {timeout}s.")

    async def _wait_for_count(self, expected: int, timeout: float = 120) -> int:
        deadline = time.time() + timeout
        while time.time() < deadline:
            count = await self._contact_count()
            if count == expected:
                return count
            await asyncio.sleep(0.3)
        raise AssertionError(f"Contacts persistés = {await self._contact_count()}, attendu {expected}.")

    async def test_api_and_worker_restart_during_arq_import(self) -> None:
        prefix = uuid.uuid4().hex[:8]
        csv_text = _csv_payload(prefix, _TOTAL_ROWS)
        job_id = f"arq-restart-{prefix}"
        api_port = _free_port()

        api_before = self._start_api("api-before", api_port)
        self._wait_for_http(api_port, api_before, "api-before")

        worker_before = self._start_worker("worker-before")
        await asyncio.sleep(2)
        job = await self.pool.enqueue_job(
            "run_csv_excel_import_job",
            self.agency_id,
            self.actor_user_id,
            csv_text=csv_text,
            _job_id=job_id,
            _expires=300,
        )
        self.assertIsNotNone(job)
        partial_count = await self._wait_for_partial()

        # Interruption réelle : API et worker sont arrêtés pendant le job.
        self._terminate(api_before)
        self._terminate(worker_before)

        api_after = self._start_api("api-after", api_port)
        self._wait_for_http(api_port, api_after, "api-after")
        worker_after = self._start_worker("worker-after")

        status = await self._wait_for_job(job_id)
        self.assertEqual(status, JobStatus.complete)
        final_count = await self._wait_for_count(_TOTAL_ROWS)
        total, distinct_emails = await self._contact_counts()
        self.assertEqual(total, _TOTAL_ROWS)
        self.assertEqual(distinct_emails, _TOTAL_ROWS)

        # Rejeu du même CSV : aucun doublon, tout est dédupliqué.
        replay_job_id = f"arq-replay-{prefix}"
        replay = await self.pool.enqueue_job(
            "run_csv_excel_import_job",
            self.agency_id,
            self.actor_user_id,
            csv_text=csv_text,
            _job_id=replay_job_id,
            _expires=300,
        )
        self.assertIsNotNone(replay)
        self.assertEqual(await self._wait_for_job(replay_job_id), JobStatus.complete)
        replay_result = await Job(replay_job_id, self.pool).result(timeout=30)
        self.assertEqual(replay_result["imported_count"], 0)
        self.assertEqual(replay_result["skipped_duplicates"], _TOTAL_ROWS)
        self.assertEqual(await self._contact_count(), _TOTAL_ROWS)

        worker_log = self._log_paths["worker-before"].read_text(encoding="utf-8")
        worker_after_log = self._log_paths["worker-after"].read_text(encoding="utf-8")
        self.assertIn("will be run again", worker_log)
        self.assertIn("try=2", worker_after_log)

        summary = {
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "agency_id": self.agency_id,
            "job_id": job_id,
            "replay_job_id": replay_job_id,
            "expected_rows": _TOTAL_ROWS,
            "partial_count_before_restart": partial_count,
            "final_count": final_count,
            "distinct_emails": distinct_emails,
            "replay_imported_count": replay_result["imported_count"],
            "replay_skipped_duplicates": replay_result["skipped_duplicates"],
            "worker_retry_observed": "will be run again" in worker_log,
            "worker_try_2_observed": "try=2" in worker_after_log,
            "api_restarted": True,
        }
        (self.artifact_dir / "summary.json").write_text(
            json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8"
        )
