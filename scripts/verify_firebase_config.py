#!/usr/bin/env python3
"""Verify that app/google-services.json is a real Firebase configuration.

Checks performed:
  * file exists and is valid JSON
  * project_info.project_id is present (and matches --expected-project when given)
  * at least one Android client whose package_name equals --expected-package
  * a Web OAuth client exists (required by Credential Manager `default_web_client_id`)
  * an Android OAuth client exists with certificate_hash == expected SHA-1 when given
  * API key entries are present and look like Firebase API keys

Exit codes: 0 = OK, 2 = missing file, 3 = invalid JSON/structure, 4 = mismatch.

The file is public by nature (it ships inside the APK), so fingerprints are printed.
No secret value is ever read from environment here.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys

DEFAULT_PACKAGE = "com.aistudio.montyimmo.kxmpzq"

# GCP project ids: 6-30 chars, lower-case letters/digits/hyphens, letter first.
_GCP_PROJECT_ID = re.compile(r"^[a-z][a-z0-9-]{4,28}[a-z0-9]$")


def _normalize_sha1(value: str) -> str:
    return value.replace(":", "").replace(" ", "").strip().lower()


def _normalize_project_id(value: str) -> str:
    """Strip whitespace and quotes pasted into the secret, then casefold.

    GCP project ids are lower-case, so a case difference is a copy/paste
    artefact, not a different project. The comparison stays a single-project
    allowlist: no other value is ever accepted.
    """
    text = (value or "").strip()
    while len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        text = text[1:-1].strip()
    return text.casefold()


def _project_id_format_problem(value: str) -> str | None:
    """Explain why `value` cannot be a GCP project id, or return None if plausible.

    Only metadata is described (length, shape); the value itself is never echoed.
    """
    if len(value) > 30:
        return (
            f"{len(value)} caractères, alors qu'un identifiant de projet GCP en compte "
            "30 au maximum"
        )
    if not _GCP_PROJECT_ID.match(value):
        return (
            "forme hors du format GCP (minuscules, chiffres et tirets, "
            "commençant par une lettre, 6 à 30 caractères)"
        )
    return None


def _annotate(message: str) -> None:
    """Surface an actionable error in the GitHub Actions check run."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    escaped = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    print(f"::error title=Configuration Firebase incohérente::{escaped}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", default=os.environ.get("GOOGLE_SERVICES_JSON", "app/google-services.json"))
    parser.add_argument(
        "--expected-package",
        default=os.environ.get("FIREBASE_EXPECTED_PACKAGE", DEFAULT_PACKAGE),
    )
    parser.add_argument("--expected-project", default=os.environ.get("FIREBASE_EXPECTED_PROJECT_ID", ""))
    parser.add_argument("--expected-sha1", default=os.environ.get("FIREBASE_EXPECTED_SHA1", ""))
    parser.add_argument("--expected-sha256", default=os.environ.get("FIREBASE_EXPECTED_SHA256", ""))
    args = parser.parse_args()

    path = Path(args.file)
    if not path.is_file():
        print(f"[FAIL] {path} introuvable : configuration Firebase réelle absente.", file=sys.stderr)
        return 2

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"[FAIL] {path} n'est pas un JSON valide : {exc}", file=sys.stderr)
        return 3
    if not isinstance(data, dict):
        print(f"[FAIL] {path} doit contenir un objet JSON.", file=sys.stderr)
        return 3

    errors: list[str] = []
    hints: list[str] = []
    project_info = data.get("project_info") or {}
    project_id = str(project_info.get("project_id") or "").strip()
    project_number = str(project_info.get("project_number") or "").strip()
    if not project_id:
        errors.append("project_info.project_id absent.")
    expected_project = args.expected_project.strip()
    if expected_project and project_id != expected_project:
        if _normalize_project_id(project_id) == _normalize_project_id(expected_project):
            print(
                "[WARN] FIREBASE_EXPECTED_PROJECT_ID diffère par des guillemets, des espaces "
                "ou la casse : comparaison normalisée acceptée, mais nettoyer le secret.",
                file=sys.stderr,
            )
        else:
            errors.append(
                f"project_id='{project_id}' ne correspond pas au secret "
                f"FIREBASE_EXPECTED_PROJECT_ID (valeur masquée, "
                f"{len(expected_project)} caractères)."
            )
            hints.append(
                "Les deux secrets décrivent des projets Firebase différents : "
                "soit aligner FIREBASE_EXPECTED_PROJECT_ID sur le project_id du fichier "
                "injecté, soit remplacer GOOGLE_SERVICES_JSON_BASE64 par le "
                "google-services.json du projet attendu. Décision humaine requise."
            )
            problem = _project_id_format_problem(expected_project)
            if problem:
                hints.append(
                    "La valeur de FIREBASE_EXPECTED_PROJECT_ID ne peut pas être un "
                    f"identifiant de projet GCP : {problem}. Le secret est donc erroné, "
                    "pas seulement différent : la seule correction possible est de le "
                    "remplacer dans Settings → Secrets and variables → Actions."
                )

    clients = data.get("client") or []
    if not isinstance(clients, list) or not clients:
        errors.append("aucun bloc 'client' dans google-services.json.")

    matching_client = None
    for client in clients:
        info = (client or {}).get("client_info") or {}
        android_info = info.get("android_client_info") or {}
        if android_info.get("package_name") == args.expected_package:
            matching_client = client
            break

    if matching_client is None:
        found = [
            ((c.get("client_info") or {}).get("android_client_info") or {}).get("package_name")
            for c in clients
        ]
        errors.append(f"aucun client pour le package '{args.expected_package}' (trouvés: {found}).")
    else:
        info = matching_client.get("client_info") or {}
        app_id = str(info.get("mobilesdk_app_id") or "")
        expected_prefix = f"1:{project_number}:android:" if project_number else "1:"
        if not app_id.startswith(expected_prefix):
            errors.append(f"mobilesdk_app_id inattendu: '{app_id}'.")
        api_keys = matching_client.get("api_key") or []
        current_keys = [str(k.get("current_key") or "") for k in api_keys if isinstance(k, dict)]
        if not any(k.startswith("AIza") for k in current_keys):
            errors.append("aucune clé API Firebase (current_key AIza...) pour ce package.")

        oauth_clients = matching_client.get("oauth_client") or []
        web_clients = [c for c in oauth_clients if int(c.get("client_type", 0)) == 3]
        android_clients = [c for c in oauth_clients if int(c.get("client_type", 0)) == 1]
        if not web_clients:
            errors.append(
                "aucun OAuth client Web (client_type=3) : `default_web_client_id` sera absent "
                "et Google Sign-In Credential Manager échouera."
            )
        if args.expected_sha1:
            expected = _normalize_sha1(args.expected_sha1)
            hashes = [
                _normalize_sha1(str((c.get("android_info") or {}).get("certificate_hash") or ""))
                for c in android_clients
            ]
            if expected not in hashes:
                errors.append(f"SHA-1 de signature absent du fichier (attendu {expected}, trouvés {hashes}).")
        if args.expected_sha256:
            # google-services.json ne contient que le SHA-1 ; le SHA-256 se vérifie sur le
            # keystore/APK via scripts/verify_signing_cert.sh.
            print(
                "[INFO] SHA-256 non vérifiable dans google-services.json "
                "(utiliser scripts/verify_signing_cert.sh sur le keystore/APK).",
                file=sys.stderr,
            )

    if errors:
        for err in errors:
            print(f"[FAIL] {err}", file=sys.stderr)
        for hint in hints:
            print(f"[HINT] {hint}", file=sys.stderr)
        _annotate(" ".join(errors + hints))
        return 4

    print("[OK] google-services.json valide")
    print(f"     project_id={project_id}")
    print(f"     package={args.expected_package}")
    if args.expected_sha1:
        print(f"     sha1={_normalize_sha1(args.expected_sha1)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
