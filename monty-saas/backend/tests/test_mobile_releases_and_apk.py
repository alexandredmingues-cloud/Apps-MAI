from __future__ import annotations

import hashlib
import io
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.apk_verification import normalize_apk_certificate_fingerprint, verify_apk_file  # noqa: E402
from app.core.rbac import MontyRole, TenantContext  # noqa: E402
from app.domain.mobile_releases_service import (  # noqa: E402
    MobileReleasesService,
    validate_apk_bytes,
)

APKSIGNER = shutil.which("apksigner")
OPENSSL = shutil.which("openssl")
TOOLS_AVAILABLE = bool(APKSIGNER and OPENSSL)
TOOLS_REASON = "apksigner et openssl sont requis pour vérifier une signature APK réelle."


def _make_unsigned_apk_zip(*, include_manifest: bool = True, include_dex: bool = True) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as zf:
        if include_manifest:
            zf.writestr("AndroidManifest.xml", b"<?xml version='1.0'?><manifest package='com.test'/>")
        if include_dex:
            zf.writestr("classes.dex", b"dex\n035\x00" + b"\x00" * 60_000)
        zf.writestr("resources.arsc", b"\x02\x00\x0c\x00" + b"A" * 1_100_000)
    return buf.getvalue()


def _run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, capture_output=True, text=True, check=True)


def _certificate_sha256(apk_path: pathlib.Path) -> str:
    result = _run(
        [
            APKSIGNER or "apksigner",
            "verify",
            "--min-sdk-version",
            "24",
            "--verbose",
            "--print-certs",
            str(apk_path),
        ]
    )
    match = re.search(r"certificate SHA-256 digest:\s*([0-9a-fA-F:]+)", result.stdout)
    if not match:
        raise AssertionError(f"Empreinte absente de la sortie apksigner:\n{result.stdout}")
    return normalize_apk_certificate_fingerprint(match.group(1))


def _make_signed_apk(tmpdir: pathlib.Path, stem: str) -> tuple[pathlib.Path, str]:
    unsigned = tmpdir / f"{stem}-unsigned.apk"
    unsigned.write_bytes(_make_unsigned_apk_zip())
    key_pem = tmpdir / f"{stem}-key.pem"
    cert_pem = tmpdir / f"{stem}-cert.pem"
    key_pk8 = tmpdir / f"{stem}-key.pk8"
    _run(
        [
            OPENSSL or "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-keyout",
            str(key_pem),
            "-out",
            str(cert_pem),
            "-days",
            "3650",
            "-nodes",
            "-subj",
            f"/CN=Monty {stem}/O=Monty/C=FR",
        ]
    )
    _run(
        [
            OPENSSL or "openssl",
            "pkcs8",
            "-topk8",
            "-nocrypt",
            "-outform",
            "DER",
            "-in",
            str(key_pem),
            "-out",
            str(key_pk8),
        ]
    )
    signed = tmpdir / f"{stem}.apk"
    _run(
        [
            APKSIGNER or "apksigner",
            "sign",
            "--min-sdk-version",
            "24",
            "--key",
            str(key_pk8),
            "--cert",
            str(cert_pem),
            "--out",
            str(signed),
            str(unsigned),
        ]
    )
    return signed, _certificate_sha256(signed)


@unittest.skipUnless(TOOLS_AVAILABLE, TOOLS_REASON)
class ApkSignatureVerificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(cls._tmp.name)
        cls.signed_a, cls.cert_a = _make_signed_apk(root, "trusted")
        cls.signed_b, cls.cert_b = _make_signed_apk(root, "untrusted")

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def test_real_signed_apk_is_accepted_for_the_expected_certificate(self) -> None:
        result = verify_apk_file(self.signed_a, expected_cert_sha256=self.cert_a)
        self.assertTrue(result.valid, result.message)
        self.assertEqual(result.certificate_sha256, self.cert_a)
        self.assertEqual(result.apk_sha256, hashlib.sha256(self.signed_a.read_bytes()).hexdigest())

    def test_signed_apk_from_another_certificate_is_refused(self) -> None:
        result = verify_apk_file(self.signed_b, expected_cert_sha256=self.cert_a)
        self.assertFalse(result.valid)
        self.assertEqual(result.certificate_sha256, self.cert_b)
        self.assertIn("non approuvé", result.message)

    def test_tampered_apk_is_refused(self) -> None:
        tampered = bytearray(self.signed_a.read_bytes())
        tampered[-32] ^= 0xFF
        result = validate_apk_bytes(bytes(tampered), "tampered.apk", expected_cert_sha256=self.cert_a)
        self.assertFalse(result[0])

    def test_missing_trust_policy_and_missing_tool_fail_closed(self) -> None:
        ok, err = validate_apk_bytes(self.signed_a.read_bytes(), "trusted.apk", expected_cert_sha256="")
        self.assertFalse(ok)
        self.assertIn("Politique de confiance", err)

        ok, err = validate_apk_bytes(
            self.signed_a.read_bytes(),
            "trusted.apk",
            expected_cert_sha256=self.cert_a,
            apksigner_bin="/nonexistent/apksigner",
        )
        self.assertFalse(ok)
        self.assertIn("apksigner introuvable", err)

    def test_structural_rejections_still_apply(self) -> None:
        ok, _ = validate_apk_bytes(b"not-an-apk" * 8000, "monty.txt", expected_cert_sha256=self.cert_a)
        self.assertFalse(ok)

        ok, _ = validate_apk_bytes(b"PK\x03\x04tiny", "monty.apk", expected_cert_sha256=self.cert_a)
        self.assertFalse(ok)

        ok, _ = validate_apk_bytes(b"NOT_A_ZIP_" * 7000, "monty.apk", expected_cert_sha256=self.cert_a)
        self.assertFalse(ok)

        no_manifest = _make_unsigned_apk_zip(include_manifest=False, include_dex=True)
        ok, err = validate_apk_bytes(no_manifest, "nomanifest.apk", expected_cert_sha256=self.cert_a)
        self.assertFalse(ok)
        self.assertIn("AndroidManifest.xml", err)

        no_dex = _make_unsigned_apk_zip(include_manifest=True, include_dex=False)
        ok, err = validate_apk_bytes(no_dex, "nodex.apk", expected_cert_sha256=self.cert_a)
        self.assertFalse(ok)
        self.assertIn("DEX", err)

        unsigned = _make_unsigned_apk_zip(include_manifest=True, include_dex=True)
        ok, err = validate_apk_bytes(unsigned, "unsigned.apk", expected_cert_sha256=self.cert_a)
        self.assertFalse(ok)
        self.assertIn("apksigner", err)


@unittest.skipUnless(TOOLS_AVAILABLE, TOOLS_REASON)
class MobileReleasesAndApkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        cls._signed, cls._cert = _make_signed_apk(pathlib.Path(cls._tmp.name), "release")

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def test_staged_apk_is_present_signed_and_verifiable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = pathlib.Path(tmp)
            (storage / "monty-immo-v1.0.apk").write_bytes(self._signed.read_bytes())
            svc = MobileReleasesService(storage_dir=storage, expected_cert_sha256=self._cert)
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

    def test_admin_upload_publish_recommend_and_download_counter(self) -> None:
        real_apk_bytes = self._signed.read_bytes()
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
            svc = MobileReleasesService(storage_dir=pathlib.Path(tmp), expected_cert_sha256=self._cert)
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

            svc.admin_update_release(admin_ctx, release_id=rel.id, is_published=False)
            with self.assertRaises(ValueError):
                svc.admin_update_release(admin_ctx, release_id=rel.id, is_recommended=True)
            with self.assertRaises(ValueError):
                svc.resolve_download_file(rel.id)

            public_list = svc.list_public_releases()
            self.assertTrue(all(r.id != rel.id for r in public_list))

    def test_admin_upload_refuses_apk_signed_by_an_unexpected_certificate(self) -> None:
        admin_ctx = TenantContext(user_id="usr-admin", agency_id="agency", role=MontyRole.DIRECTOR)
        with tempfile.TemporaryDirectory() as tmp:
            svc = MobileReleasesService(storage_dir=pathlib.Path(tmp), expected_cert_sha256=self._cert)
            with self.assertRaises(ValueError) as raised:
                svc.register_uploaded_apk(
                    admin_ctx,
                    raw_bytes=self._signed.read_bytes(),
                    file_name="monty.apk",
                    version_name="1.3.0",
                    version_code=3,
                    expected_cert_sha256="0" * 64,
                )
            self.assertIn("non approuvé", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
