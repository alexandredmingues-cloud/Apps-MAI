#!/usr/bin/env python3
"""Étape de release : vérifie l'APK exact, publie SHA-256 et certificat, échoue si absent/invalide."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.apk_verification import verify_apk_file  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=pathlib.Path)
    parser.add_argument(
        "--expected-cert",
        default=os.environ.get("APK_SIGNING_CERT_SHA256", ""),
        help="Empreinte SHA-256 du certificat de signature attendu (ou APK_SIGNING_CERT_SHA256).",
    )
    parser.add_argument("--apksigner", default=os.environ.get("APKSIGNER_BIN", ""))
    args = parser.parse_args()

    result = verify_apk_file(
        args.apk,
        expected_cert_sha256=args.expected_cert,
        apksigner_bin=args.apksigner or None,
    )
    print(
        json.dumps(
            {
                "apk": str(args.apk),
                "valid": result.valid,
                "message": result.message,
                "apk_sha256": result.apk_sha256,
                "certificate_sha256": result.certificate_sha256,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if result.valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
