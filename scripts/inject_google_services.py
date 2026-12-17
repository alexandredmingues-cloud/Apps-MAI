#!/usr/bin/env python3
"""Decode the GOOGLE_SERVICES_JSON_BASE64 secret into app/google-services.json.

The CI used to pipe the secret straight into `base64 -d`, which fails with an
opaque exit code when the secret contains whitespace, URL-safe characters or
surrounding quotes. This script validates the payload first, never prints the
secret, and never leaves a truncated file behind.

Exit codes: 0 = file written, 10 = secret absent (nothing written),
3 = invalid base64 or invalid JSON payload (nothing written).
"""
from __future__ import annotations

import argparse
import base64
import binascii
import json
import os
from pathlib import Path
import re
import sys
import tempfile

ENV_VAR = "GOOGLE_SERVICES_JSON_BASE64"
EXIT_OK = 0
EXIT_ABSENT = 10
EXIT_INVALID = 3

_WHITESPACE = re.compile(r"\s+")


class SecretError(ValueError):
    """Raised when the secret cannot be turned into a JSON object."""


def normalize_base64(raw: str) -> str:
    """Return a standard-alphabet, padded base64 string.

    Tolerates line wrapping, stray whitespace, URL-safe characters and quotes
    pasted around the value, which are the usual causes of a failed `base64 -d`.
    """
    value = _WHITESPACE.sub("", raw or "")
    while len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    value = value.replace("-", "+").replace("_", "/")
    if not value:
        raise SecretError(f"{ENV_VAR} ne contient aucun caractère base64.")
    remainder = len(value) % 4
    if remainder:
        value += "=" * (4 - remainder)
    return value


def decode_secret(raw: str) -> bytes:
    """Decode the base64 secret, raising SecretError on invalid input."""
    value = normalize_base64(raw)
    try:
        return base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise SecretError(
            f"{ENV_VAR} n'est pas du base64 valide ({exc}). "
            "Regénérer la valeur avec `base64 -w0 app/google-services.json`."
        ) from exc


def validate_payload(payload: bytes) -> dict:
    """Parse the decoded payload and require a JSON object with a project_id."""
    try:
        data = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SecretError(
            f"Le contenu décodé de {ENV_VAR} n'est pas un JSON UTF-8 valide ({exc})."
        ) from exc
    if not isinstance(data, dict):
        raise SecretError(f"Le contenu décodé de {ENV_VAR} doit être un objet JSON.")
    project_id = str((data.get("project_info") or {}).get("project_id") or "").strip()
    if not project_id:
        raise SecretError(
            f"Le contenu décodé de {ENV_VAR} n'a pas de project_info.project_id."
        )
    return data


def decode_and_validate(raw: str) -> tuple[bytes, dict]:
    """Return the raw decoded bytes and the validated JSON object."""
    payload = decode_secret(raw)
    return payload, validate_payload(payload)


def inject(raw: str, output: Path) -> dict:
    """Write the decoded payload verbatim to `output`, atomically, mode 0600."""
    payload, data = decode_and_validate(raw)
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=output.parent, prefix=".google-services.", suffix=".json")
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
        os.replace(tmp_name, output)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-var", default=ENV_VAR)
    parser.add_argument("--output", default="app/google-services.json")
    args = parser.parse_args(argv)

    raw = os.environ.get(args.env_var, "")
    if not raw.strip():
        print(f"[INFO] {args.env_var} absent : google-services.json existant conservé.")
        return EXIT_ABSENT

    output = Path(args.output)
    try:
        data = inject(raw, output)
    except SecretError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        print(f"[FAIL] Aucun fichier écrit dans {output}.", file=sys.stderr)
        return EXIT_INVALID

    project_id = (data.get("project_info") or {}).get("project_id")
    print(f"[OK] {output} écrit depuis {args.env_var} (project_id={project_id}).")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
