from __future__ import annotations

from dataclasses import dataclass
import hashlib
import io
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import zipfile

_MIN_APK_BYTES = 50_000
_CERT_DIGEST_RE = re.compile(r"certificate SHA-256 digest:\s*([0-9a-fA-F:]+)")
_SIGNER_COUNT_RE = re.compile(r"Number of signers:\s*(\d+)")


@dataclass(frozen=True)
class ApkVerificationResult:
    valid: bool
    message: str
    certificate_sha256: str | None = None
    apk_sha256: str | None = None


def normalize_apk_certificate_fingerprint(value: str | None) -> str:
    return "".join(ch for ch in (value or "").strip().lower() if ch in "0123456789abcdef")


def _structural_error(raw_bytes: bytes, file_name: str) -> str | None:
    if not file_name.lower().endswith(".apk"):
        return "Le fichier doit porter l'extension .apk."
    if len(raw_bytes) < _MIN_APK_BYTES:
        return "Fichier APK invalide ou incomplet (taille insuffisante)."
    if not raw_bytes.startswith(b"PK"):
        return "Archive ZIP/APK invalide (en-tête PK absent)."
    try:
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            names = zf.namelist()
            if "AndroidManifest.xml" not in names:
                return "AndroidManifest.xml manquant dans l'archive APK."
            if not any(name.endswith(".dex") for name in names):
                return "Aucun bytecode DEX compilé (classes.dex) trouvé dans l'APK."
    except (zipfile.BadZipFile, UnicodeDecodeError, OSError):
        return "Archive APK corrompue."
    return None


def _resolve_apksigner(apksigner_bin: str | None) -> str | None:
    candidate = (apksigner_bin or os.environ.get("APKSIGNER_BIN") or "").strip()
    if candidate:
        return candidate if pathlib.Path(candidate).exists() else None
    return shutil.which("apksigner")


def _verify_with_apksigner(
    path: pathlib.Path,
    *,
    expected_cert_sha256: str,
    apksigner_bin: str | None,
) -> tuple[bool, str, str | None]:
    apksigner = _resolve_apksigner(apksigner_bin)
    if apksigner is None:
        return False, "Vérification cryptographique impossible : apksigner introuvable (APKSIGNER_BIN requis).", None

    try:
        result = subprocess.run(
            [
                apksigner,
                "verify",
                "--min-sdk-version",
                "24",
                "--verbose",
                "--print-certs",
                str(path),
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"Vérification apksigner impossible : {exc}.", None

    output = f"{result.stdout}\n{result.stderr}".strip()
    if result.returncode != 0:
        detail = output[-600:] or "sortie vide"
        return False, f"Signature APK invalide ou contenu altéré (apksigner code {result.returncode}) : {detail}", None

    signer_match = _SIGNER_COUNT_RE.search(output)
    signers = int(signer_match.group(1)) if signer_match else 0
    if signers != 1:
        return False, f"Nombre de signataires APK inattendu ({signers}); un seul signataire est autorisé.", None

    digests = {normalize_apk_certificate_fingerprint(value) for value in _CERT_DIGEST_RE.findall(output)}
    if len(digests) != 1:
        return False, "Certificat APK illisible ou ambigu dans la sortie apksigner.", None

    actual = next(iter(digests))
    if len(actual) != 64:
        return False, "Empreinte SHA-256 du certificat APK invalide.", None
    if actual != expected_cert_sha256:
        return (
            False,
            f"Certificat APK non approuvé : empreinte {actual} différente de la politique de confiance.",
            actual,
        )
    return True, "APK vérifié cryptographiquement par apksigner ; certificat approuvé.", actual


def verify_apk_bytes(
    raw_bytes: bytes,
    file_name: str,
    *,
    expected_cert_sha256: str | None = None,
    apksigner_bin: str | None = None,
) -> ApkVerificationResult:
    """Valide la structure APK puis la signature cryptographique et le certificat attendu."""
    apk_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    structural_error = _structural_error(raw_bytes, file_name)
    if structural_error:
        return ApkVerificationResult(False, structural_error, apk_sha256=apk_sha256)

    expected = normalize_apk_certificate_fingerprint(
        expected_cert_sha256 if expected_cert_sha256 is not None else os.environ.get("APK_SIGNING_CERT_SHA256")
    )
    if len(expected) != 64:
        return ApkVerificationResult(
            False,
            "Politique de confiance APK absente ou invalide : APK_SIGNING_CERT_SHA256 doit contenir 64 caractères hexadécimaux.",
            apk_sha256=apk_sha256,
        )

    temp_path: pathlib.Path | None = None
    try:
        with tempfile.NamedTemporaryFile(prefix="monty-apk-", suffix=".apk", delete=False) as handle:
            handle.write(raw_bytes)
            temp_path = pathlib.Path(handle.name)
        valid, message, certificate = _verify_with_apksigner(
            temp_path,
            expected_cert_sha256=expected,
            apksigner_bin=apksigner_bin,
        )
        return ApkVerificationResult(valid, message, certificate, apk_sha256)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def verify_apk_file(
    path: pathlib.Path | str,
    *,
    expected_cert_sha256: str | None = None,
    apksigner_bin: str | None = None,
) -> ApkVerificationResult:
    apk_path = pathlib.Path(path)
    try:
        raw_bytes = apk_path.read_bytes()
    except FileNotFoundError:
        return ApkVerificationResult(False, f"APK de release introuvable : {apk_path}.")
    return verify_apk_bytes(
        raw_bytes,
        apk_path.name,
        expected_cert_sha256=expected_cert_sha256,
        apksigner_bin=apksigner_bin,
    )
