from __future__ import annotations

import hashlib
import io
import os
import pathlib
import sys
import tempfile
import unittest
import zipfile

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.rbac import MontyRole, TenantContext  # noqa: E402
from app.domain.mobile_releases_service import (  # noqa: E402
    MobileReleasesService,
    validate_apk_bytes,
)

STAGED_APK_NAME = "monty-immo-v1.0.apk"


def _make_unsigned_apk_zip(*, include_manifest: bool = True, include_dex: bool = True) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as zf:
        if include_manifest:
            zf.writestr("AndroidManifest.xml", b"<?xml version='1.0'?><manifest package='com.test'/>")
        if include_dex:
            zf.writestr("classes.dex", b"dex\n035\x00" + b"\x00" * 60_000)
        zf.writestr("resources.arsc", b"\x02\x00\x0c\x00" + b"A" * 55_000)
    return buf.getvalue()


def _make_signed_apk_zip() -> bytes:
    """APK synthétique structurellement valide (manifest + DEX + signature v1 JAR)."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as zf:
        zf.writestr("AndroidManifest.xml", b"<?xml version='1.0'?><manifest package='com.test'/>")
        zf.writestr("classes.dex", b"dex\n035\x00" + b"\x00" * 60_000)
        zf.writestr("resources.arsc", b"\x02\x00\x0c\x00" + b"A" * 60_000)
        zf.writestr("META-INF/MANIFEST.MF", b"Manifest-Version: 1.0\r\n\r\n")
        zf.writestr("META-INF/CERT.SF", b"Signature-Version: 1.0\r\n\r\n")
        zf.writestr("META-INF/CERT.RSA", b"\x30\x82" + b"\x00" * 320)
    return buf.getvalue()


def _staged_apk_source() -> pathlib.Path | None:
    """APK de production à vérifier : chemin surchargé par MONTY_APK_PATH sinon staging standard.

    L'APK est un artefact binaire volontairement non versionné (voir .gitignore/README) :
    son absence est un cas d'environnement, pas un échec fonctionnel.
    """
    override = os.environ.get("MONTY_APK_PATH", "").strip()
    candidate = pathlib.Path(override) if override else BACKEND_DIR / "storage" / "apk" / STAGED_APK_NAME
    return candidate if candidate.is_file() else None


class MobileReleasesAndApkTests(unittest.TestCase):
    def test_bootstrap_is_fail_closed_without_valid_staged_apk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty_dir = pathlib.Path(tmp) / "empty"
            empty_dir.mkdir()
            svc = MobileReleasesService(storage_dir=empty_dir)
            self.assertIsNone(svc.get_latest_published())
            self.assertEqual(svc.list_public_releases(), [])

            invalid_dir = pathlib.Path(tmp) / "invalid"
            invalid_dir.mkdir()
            (invalid_dir / STAGED_APK_NAME).write_bytes(b"NOT_AN_APK" * 8000)
            invalid_svc = MobileReleasesService(storage_dir=invalid_dir)
            self.assertIsNone(invalid_svc.get_latest_published())
            self.assertEqual(invalid_svc.list_public_releases(), [])

    def test_staged_production_apk_is_present_signed_and_verifiable(self) -> None:
        source = _staged_apk_source()
        if source is None:
            self.skipTest(
                "APK de production non stagé (artefact binaire non versionné). "
                "Définir MONTY_APK_PATH ou copier un APK signé dans "
                "monty-saas/backend/storage/apk/monty-immo-v1.0.apk pour activer cette vérification."
            )
        with tempfile.TemporaryDirectory() as tmp:
            staged = pathlib.Path(tmp) / STAGED_APK_NAME
            staged.write_bytes(source.read_bytes())
            svc = MobileReleasesService(storage_dir=pathlib.Path(tmp))
            latest = svc.get_latest_published()
            self.assertIsNotNone(latest)
            assert latest is not None
            self.assertTrue(latest.signature_verified)
            self.assertTrue(latest.is_published)
            self.assertTrue(latest.is_recommended)
            self.assertEqual(len(latest.sha256), 64)
            self.assertGreater(latest.file_size_bytes, 1_000_000)
            self.assertTrue(pathlib.Path(latest.storage_path).exists())

            disk_sha = hashlib.sha256(pathlib.Path(latest.storage_path).read_bytes()).hexdigest()
            self.assertEqual(latest.sha256, disk_sha)

    def test_validate_apk_bytes_rejects_fake_corrupt_and_unsigned_files(self) -> None:
        ok, _ = validate_apk_bytes(b"not-an-apk" * 8000, "monty.txt")
        self.assertFalse(ok)

        ok, _ = validate_apk_bytes(b"PK\x03\x04tiny", "monty.apk")
        self.assertFalse(ok)

        ok, _ = validate_apk_bytes(b"NOT_A_ZIP_" * 7000, "monty.apk")
        self.assertFalse(ok)

        no_manifest = _make_unsigned_apk_zip(include_manifest=False, include_dex=True)
        ok, err = validate_apk_bytes(no_manifest, "nomanifest.apk")
        self.assertFalse(ok)
        self.assertIn("AndroidManifest.xml", err)

        no_dex = _make_unsigned_apk_zip(include_manifest=True, include_dex=False)
        ok, err = validate_apk_bytes(no_dex, "nodex.apk")
        self.assertFalse(ok)
        self.assertIn("DEX", err)

        unsigned = _make_unsigned_apk_zip(include_manifest=True, include_dex=True)
        ok, err = validate_apk_bytes(unsigned, "unsigned.apk")
        self.assertFalse(ok)
        self.assertIn("non signé", err)

    def test_admin_upload_publish_recommend_and_download_counter(self) -> None:
        real_apk_bytes = _make_signed_apk_zip()
        ok, err = validate_apk_bytes(real_apk_bytes, "monty-v1.2.apk")
        self.assertTrue(ok, err)

        admin_ctx = TenantContext(
            user_id="usr-admin",
            agency_id="agency-france-reseau",
            role=MontyRole.DIRECTOR,
        )
        agent_ctx = TenantContext(
            user_id="usr-agent",
            agency_id="agency-france-reseau",
            role=MontyRole.AGENT,
        )

        with tempfile.TemporaryDirectory() as tmp:
            svc = MobileReleasesService(storage_dir=pathlib.Path(tmp))
            with self.assertRaises(PermissionError):
                svc.register_uploaded_apk(
                    agent_ctx,
                    raw_bytes=real_apk_bytes,
                    file_name="monty-v1.2.apk",
                    version_name="1.2.0",
                    version_code=2,
                )

            rel = svc.register_uploaded_apk(
                admin_ctx,
                raw_bytes=real_apk_bytes,
                file_name="monty-v1.2.apk",
                version_name="1.2.0",
                version_code=2,
                release_notes="Ajout Monty Price Index et synchronisation terrain.",
                publish_now=True,
                mark_recommended=True,
            )
            self.assertEqual(rel.version_name, "1.2.0")
            self.assertEqual(rel.version_code, 2)
            self.assertTrue(rel.signature_verified)
            self.assertTrue(rel.is_recommended)

            latest = svc.get_latest_published()
            self.assertIsNotNone(latest)
            assert latest is not None
            self.assertEqual(latest.id, rel.id)

            dl_rel, dl_path = svc.resolve_download_file(rel.id)
            self.assertTrue(dl_path.exists())
            self.assertEqual(dl_rel.download_count, 1)

            # Unpublish removes from public recommended and disallows recommendation
            svc.admin_update_release(admin_ctx, release_id=rel.id, is_published=False)
            with self.assertRaises(ValueError):
                svc.admin_update_release(admin_ctx, release_id=rel.id, is_recommended=True)
            with self.assertRaises(ValueError):
                svc.resolve_download_file(rel.id)

            public_list = svc.list_public_releases()
            self.assertTrue(all(r.id != rel.id for r in public_list))


if __name__ == "__main__":
    unittest.main()
