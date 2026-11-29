"""QA-PERFORMANCE : budgets de temps de réponse, concurrence, mémoire et reprise après redémarrage.

Ces tests ciblent les chemins critiques côté domaine (sans I/O externe) pour détecter
les régressions de performance et les erreurs de concurrence. Les budgets sont
volontairement larges (marge x5 à x10 vs mesure locale) pour éviter le flakiness
sur les runners CI partagés, tout en détectant les régressions d'ordre de grandeur.
"""

from __future__ import annotations

import io
import pathlib
import sys
import tempfile
import threading
import time
import tracemalloc
import unittest
import zipfile

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.rbac import MontyRole, TenantContext  # noqa: E402
from app.core.security import SlidingWindowRateLimiter  # noqa: E402
from app.domain.country_packs import CountryCode  # noqa: E402
from app.domain.crm_service import CrmService  # noqa: E402
from app.domain.csv_import_export import import_contacts_from_csv  # noqa: E402
from app.domain.mobile_releases_service import MobileReleasesService  # noqa: E402
from app.domain.monty_price_index_service import MontyPriceEngine  # noqa: E402
from app.domain.real_estate_engines import (  # noqa: E402
    DvfComparable,
    compute_dvf_valuation_report,
)

PRICE_INDEX_BUDGET_SECONDS = 2.0
DVF_BUDGET_SECONDS = 2.0
CSV_IMPORT_BUDGET_SECONDS = 3.0
MEMORY_GROWTH_BUDGET_BYTES = 4 * 1024 * 1024


def _comparables(count: int = 6, surface: int = 80) -> list[DvfComparable]:
    return [
        DvfComparable(
            mutation_id=f"qa-{idx}",
            date_mutation="2026-03-15",
            year=2026,
            price_euro=(4050 + (idx % 5) * 40) * surface,
            surface_m2=surface,
            property_type="Appartement",
            distance_meters=120 + idx * 60,
        )
        for idx in range(count)
    ]


def _signed_apk_bytes() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as zf:
        zf.writestr("AndroidManifest.xml", b"<?xml version='1.0'?><manifest package='com.test'/>")
        zf.writestr("classes.dex", b"dex\n035\x00" + b"\x00" * 60_000)
        zf.writestr("resources.arsc", b"\x02\x00\x0c\x00" + b"A" * 60_000)
        zf.writestr("META-INF/CERT.SF", b"Signature-Version: 1.0\r\n\r\n")
        zf.writestr("META-INF/CERT.RSA", b"\x30\x82" + b"\x00" * 320)
    return buf.getvalue()


class ResponseTimeBudgetTests(unittest.TestCase):
    def test_price_index_evaluation_response_time(self) -> None:
        engine = MontyPriceEngine()
        comps = _comparables()
        iterations = 300

        start = time.perf_counter()
        result = {}
        for _ in range(iterations):
            result = engine.evaluate_property(
                city="Montpellier",
                property_kind="Appartement",
                asking_price_euro=310_000,
                surface_m2=80,
                dpe="D",
                condition_label="Bon état",
                explicit_comparables=comps,
                record_history=False,
            )
        elapsed = time.perf_counter() - start

        self.assertTrue(result["display_badge"])
        self.assertLess(
            elapsed,
            PRICE_INDEX_BUDGET_SECONDS,
            f"{iterations} évaluations Monty Price Index en {elapsed:.3f}s "
            f"(budget {PRICE_INDEX_BUDGET_SECONDS}s)",
        )
        print(f"\nPERF price_index: {iterations} évaluations en {elapsed:.3f}s")

    def test_dvf_valuation_report_response_time(self) -> None:
        comps = _comparables(count=40)
        iterations = 300

        start = time.perf_counter()
        for _ in range(iterations):
            compute_dvf_valuation_report(
                comparables=comps,
                property_kind="Appartement",
                surface_m2=75,
                dpe="C",
                condition_label="Bon état",
                provided_docs_ratio=0.9,
                reference_year=2026,
            )
        elapsed = time.perf_counter() - start

        self.assertLess(
            elapsed,
            DVF_BUDGET_SECONDS,
            f"{iterations} rapports DVF en {elapsed:.3f}s (budget {DVF_BUDGET_SECONDS}s)",
        )
        print(f"PERF dvf_report: {iterations} rapports en {elapsed:.3f}s")

    def test_csv_import_500_contacts_response_time_and_dedup(self) -> None:
        ctx = TenantContext(user_id="qa-dir", agency_id="agency-qa-perf", role=MontyRole.DIRECTOR)
        crm = CrmService()
        rows = ["nom,email,ville,budget,role"]
        for idx in range(500):
            rows.append(f"Contact {idx},contact{idx}@qa.fr,Montpellier,{200_000 + idx},ACQUEREUR")
        rows.append("Doublon,contact7@qa.fr,Montpellier,250000,ACQUEREUR")
        csv_text = "\n".join(rows)

        start = time.perf_counter()
        summary = import_contacts_from_csv(ctx, crm, csv_text=csv_text, default_country=CountryCode.FR)
        elapsed = time.perf_counter() - start

        self.assertEqual(summary.imported_count, 500)
        self.assertEqual(summary.skipped_duplicates, 1)
        self.assertEqual(summary.rejected_rows, 0)
        self.assertLess(
            elapsed,
            CSV_IMPORT_BUDGET_SECONDS,
            f"Import CSV de 500 lignes en {elapsed:.3f}s (budget {CSV_IMPORT_BUDGET_SECONDS}s)",
        )
        print(f"PERF csv_import: 500 lignes en {elapsed:.3f}s")


class ConcurrencySafetyTests(unittest.TestCase):
    def test_rate_limiter_never_over_admits_under_concurrency(self) -> None:
        limiter = SlidingWindowRateLimiter(clock=lambda: 1000.0)
        limit = 100
        threads_count = 16
        attempts_per_thread = 25
        allowed: list[bool] = []
        errors: list[BaseException] = []
        lock = threading.Lock()

        def worker() -> None:
            local_results: list[bool] = []
            try:
                for _ in range(attempts_per_thread):
                    local_results.append(limiter.check_and_consume("burst", limit, 60).allowed)
            except BaseException as exc:  # noqa: BLE001 - remonté à l'assertion
                with lock:
                    errors.append(exc)
                return
            with lock:
                allowed.extend(local_results)

        threads = [threading.Thread(target=worker) for _ in range(threads_count)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        self.assertEqual(errors, [])
        self.assertEqual(len(allowed), threads_count * attempts_per_thread)
        self.assertEqual(sum(allowed), limit, "Le rate limiter a dépassé la limite sous concurrence")

    def test_price_index_is_stable_under_parallel_reads(self) -> None:
        engine = MontyPriceEngine()
        comps = _comparables()
        results: list[str] = []
        errors: list[BaseException] = []
        lock = threading.Lock()

        def worker() -> None:
            local: list[str] = []
            try:
                for _ in range(25):
                    res = engine.evaluate_property(
                        city="Lyon",
                        property_kind="Appartement",
                        asking_price_euro=310_000,
                        surface_m2=80,
                        dpe="D",
                        condition_label="Bon état",
                        explicit_comparables=comps,
                        record_history=False,
                    )
                    local.append(res["category"])
            except BaseException as exc:  # noqa: BLE001
                with lock:
                    errors.append(exc)
                return
            with lock:
                results.extend(local)

        threads = [threading.Thread(target=worker) for _ in range(6)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        self.assertEqual(errors, [])
        self.assertEqual(len(results), 150)
        self.assertEqual(len(set(results)), 1, "Catégorie incohérente entre évaluations concurrentes")


class MemoryFootprintTests(unittest.TestCase):
    def test_repeated_price_index_evaluations_do_not_leak(self) -> None:
        engine = MontyPriceEngine()
        comps = _comparables()

        def evaluate() -> None:
            engine.evaluate_property(
                city="Bordeaux",
                property_kind="Appartement",
                asking_price_euro=290_000,
                surface_m2=75,
                dpe="C",
                condition_label="Bon état",
                explicit_comparables=comps,
                record_history=False,
            )

        for _ in range(50):
            evaluate()

        tracemalloc.start()
        baseline_current, _ = tracemalloc.get_traced_memory()
        for _ in range(2000):
            evaluate()
        current, _ = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        growth = current - baseline_current
        self.assertLess(
            growth,
            MEMORY_GROWTH_BUDGET_BYTES,
            f"Croissance mémoire de {growth / 1024:.0f} KiB après 2000 évaluations "
            f"(budget {MEMORY_GROWTH_BUDGET_BYTES / 1024:.0f} KiB)",
        )


class RestartRecoveryTests(unittest.TestCase):
    def test_bootstrap_rehydrates_staged_apk_after_restart(self) -> None:
        apk_bytes = _signed_apk_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            storage = pathlib.Path(tmp)
            (storage / "monty-immo-v1.0.apk").write_bytes(apk_bytes)

            first = MobileReleasesService(storage_dir=storage)
            release = first.get_latest_published()
            self.assertIsNotNone(release)
            assert release is not None
            self.assertEqual(release.version_code, 1)

            restarted = MobileReleasesService(storage_dir=storage)
            recovered = restarted.get_latest_published()
            self.assertIsNotNone(recovered, "L'APK stagé doit être réhydraté après redémarrage")
            assert recovered is not None
            self.assertEqual(recovered.sha256, release.sha256)
            self.assertEqual(recovered.signature_verified, True)

    @unittest.expectedFailure
    def test_uploaded_releases_survive_restart(self) -> None:
        """ANOMALIE-QA-01 : les releases uploadées vivent uniquement en mémoire.

        Un redémarrage du backend perd les versions publiées (hors APK 1.0 stagé sur disque),
        les compteurs de téléchargement et la version recommandée. À corriger par BACKEND
        (persistance PostgreSQL) puis retirer ce décorateur.
        """
        apk = _signed_apk_bytes()
        admin = TenantContext(
            user_id="qa-admin",
            agency_id="agency-france-reseau",
            role=MontyRole.DIRECTOR,
        )
        with tempfile.TemporaryDirectory() as tmp:
            storage = pathlib.Path(tmp)
            service = MobileReleasesService(storage_dir=storage)
            created = service.register_uploaded_apk(
                admin,
                raw_bytes=apk,
                file_name="monty-v1.2.apk",
                version_name="1.2.0",
                version_code=2,
                publish_now=True,
                mark_recommended=True,
            )
            service.resolve_download_file(created.id)

            restarted = MobileReleasesService(storage_dir=storage)
            latest = restarted.get_latest_published()
            self.assertIsNotNone(latest)
            assert latest is not None
            self.assertEqual(latest.version_name, "1.2.0")
            self.assertEqual(latest.download_count, 1)


if __name__ == "__main__":
    unittest.main()
