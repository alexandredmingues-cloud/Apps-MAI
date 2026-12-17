#!/usr/bin/env python3
"""Tests for scripts/inject_google_services.py and scripts/verify_firebase_config.py.

Run with: python3 -m unittest discover -s scripts/tests -v
"""
from __future__ import annotations

import base64
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]
REPO_ROOT = SCRIPTS.parent
PACKAGE = "com.aistudio.montyimmo.kxmpzq"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


inject_mod = _load("inject_google_services")
verify_mod = _load("verify_firebase_config")


def firebase_payload(project_id: str = "gen-lang-client-0330245181") -> dict:
    return {
        "project_info": {
            "project_number": "330245181",
            "project_id": project_id,
            "storage_bucket": f"{project_id}.firebasestorage.app",
        },
        "client": [
            {
                "client_info": {
                    "mobilesdk_app_id": "1:330245181:android:0123456789abcdef",
                    "android_client_info": {"package_name": PACKAGE},
                },
                "oauth_client": [
                    {"client_id": "330245181-web.apps.googleusercontent.com", "client_type": 3},
                    {
                        "client_id": "330245181-android.apps.googleusercontent.com",
                        "client_type": 1,
                        "android_info": {"package_name": PACKAGE, "certificate_hash": "aa:bb:cc"},
                    },
                ],
                "api_key": [{"current_key": "AIzaSyRealisticLookingKeyValue"}],
            }
        ],
        "configuration_version": "1",
    }


def to_b64(data: dict, *, urlsafe: bool = False, wrap: int = 0) -> str:
    raw = json.dumps(data).encode("utf-8")
    encoded = (base64.urlsafe_b64encode(raw) if urlsafe else base64.b64encode(raw)).decode("ascii")
    if wrap:
        encoded = "\n".join(encoded[i:i + wrap] for i in range(0, len(encoded), wrap))
    return encoded


class InjectSecretTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.output = Path(self.tmp.name) / "app" / "google-services.json"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_standard_base64_writes_file_with_restricted_mode(self) -> None:
        data = inject_mod.inject(to_b64(firebase_payload()), self.output)

        self.assertEqual(data["project_info"]["project_id"], "gen-lang-client-0330245181")
        self.assertTrue(self.output.is_file())
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o600)
        self.assertEqual(
            json.loads(self.output.read_text())["project_info"]["project_id"],
            "gen-lang-client-0330245181",
        )

    def test_urlsafe_and_wrapped_base64_is_accepted(self) -> None:
        payload = firebase_payload()
        encoded = to_b64(payload, urlsafe=True, wrap=60)
        self.assertIn("\n", encoded)

        data = inject_mod.inject(encoded, self.output)

        self.assertEqual(data["project_info"]["project_id"], payload["project_info"]["project_id"])

    def test_quoted_secret_is_accepted(self) -> None:
        encoded = to_b64(firebase_payload())

        data = inject_mod.inject(f'"{encoded}"', self.output)

        self.assertEqual(data["project_info"]["project_id"], "gen-lang-client-0330245181")

    def test_invalid_base64_fails_without_writing(self) -> None:
        with self.assertRaises(inject_mod.SecretError) as ctx:
            inject_mod.inject("ceci-n-est-pas-du-base64!!!", self.output)

        self.assertIn("base64 valide", str(ctx.exception))
        self.assertFalse(self.output.exists())

    def test_invalid_base64_keeps_previous_file_intact(self) -> None:
        self.output.parent.mkdir(parents=True, exist_ok=True)
        self.output.write_text('{"sentinel": true}')

        with self.assertRaises(inject_mod.SecretError):
            inject_mod.inject("%%%not-base64%%%", self.output)

        self.assertEqual(self.output.read_text(), '{"sentinel": true}')

    def test_valid_base64_without_project_id_is_rejected(self) -> None:
        with self.assertRaises(inject_mod.SecretError) as ctx:
            inject_mod.inject(to_b64({"client": []}), self.output)

        self.assertIn("project_info.project_id", str(ctx.exception))
        self.assertFalse(self.output.exists())

    def test_valid_base64_non_object_json_is_rejected(self) -> None:
        with self.assertRaises(inject_mod.SecretError):
            inject_mod.inject(base64.b64encode(b"[1, 2, 3]").decode(), self.output)

        self.assertFalse(self.output.exists())

    def test_absent_secret_exits_with_dedicated_code(self) -> None:
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "inject_google_services.py"), "--output", str(self.output)],
            env={"PATH": os.environ.get("PATH", "")},
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, inject_mod.EXIT_ABSENT, result.stderr)
        self.assertIn("absent", result.stdout)
        self.assertFalse(self.output.exists())


class VerifyConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "google-services.json"
        self.path.write_text(json.dumps(firebase_payload()))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_verify(self, *args: str, env: dict | None = None) -> tuple[int, str, str]:
        merged = {"PATH": os.environ.get("PATH", "")}
        merged.update(env or {})
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "verify_firebase_config.py"), "--file", str(self.path), *args],
            capture_output=True,
            text=True,
            env=merged,
            check=False,
        )
        return result.returncode, result.stdout, result.stderr

    def test_exact_project_id_match_passes(self) -> None:
        code, out, err = self.run_verify("--expected-project", "gen-lang-client-0330245181")

        self.assertEqual(code, 0, err)
        self.assertIn("[OK]", out)

    def test_quoted_or_uppercase_expected_project_is_tolerated_with_warning(self) -> None:
        code, _, err = self.run_verify("--expected-project", '"Gen-Lang-Client-0330245181" ')

        self.assertEqual(code, 0, err)
        self.assertIn("[WARN]", err)

    def test_genuine_mismatch_fails_and_names_the_secret(self) -> None:
        code, _, err = self.run_verify("--expected-project", "monty-production")

        self.assertEqual(code, 4)
        self.assertIn("FIREBASE_EXPECTED_PROJECT_ID", err)
        self.assertIn("gen-lang-client-0330245181", err)
        self.assertIn("[HINT]", err)

    def test_mismatch_never_prints_the_expected_value(self) -> None:
        secret = "monty-production-should-stay-secret"
        code, out, err = self.run_verify("--expected-project", secret)

        self.assertEqual(code, 4)
        self.assertNotIn(secret, out + err)

    def test_oversized_expected_project_is_flagged_as_impossible(self) -> None:
        # 45 characters observed on the real secret (run 49426619674); a GCP
        # project id cannot exceed 30.
        secret = "monty-immo-production-project-eu-west-something-1"
        self.assertGreater(len(secret), 30)

        code, out, err = self.run_verify("--expected-project", secret)

        self.assertEqual(code, 4)
        self.assertIn("30 au maximum", err)
        self.assertIn("ne peut pas être un identifiant de projet GCP", err)
        self.assertNotIn(secret, out + err)

    def test_plausible_expected_project_gets_no_format_hint(self) -> None:
        code, _, err = self.run_verify("--expected-project", "monty-production")

        self.assertEqual(code, 4)
        self.assertNotIn("ne peut pas être un identifiant de projet GCP", err)

    def test_github_annotation_is_emitted_on_mismatch(self) -> None:
        code, out, err = self.run_verify(
            "--expected-project", "monty-production", env={"GITHUB_ACTIONS": "true"}
        )

        self.assertEqual(code, 4)
        self.assertIn("::error title=Configuration Firebase incohérente::", out + err)

    def test_missing_file_returns_2(self) -> None:
        self.path.unlink()

        code, _, err = self.run_verify()

        self.assertEqual(code, 2)
        self.assertIn("introuvable", err)

    def test_invalid_json_returns_3(self) -> None:
        self.path.write_text("{not json")

        code, _, err = self.run_verify()

        self.assertEqual(code, 3)
        self.assertIn("JSON valide", err)

    def test_missing_web_oauth_client_is_reported(self) -> None:
        payload = firebase_payload()
        payload["client"][0]["oauth_client"] = [
            client for client in payload["client"][0]["oauth_client"] if client["client_type"] != 3
        ]
        self.path.write_text(json.dumps(payload))

        code, _, err = self.run_verify()

        self.assertEqual(code, 4)
        self.assertIn("client_type=3", err)


class WorkflowWiringTests(unittest.TestCase):
    """The secret must reach google-services.json through the validated script only.

    A raw `base64 -d` pipe writes a truncated file on malformed input and fails with
    an opaque exit code, which is what made the 2026-12-01 CI outage hard to read.
    """

    WORKFLOWS = REPO_ROOT / ".github" / "workflows"

    def workflow_texts(self) -> dict[str, str]:
        files = sorted(self.WORKFLOWS.glob("*.yml")) + sorted(self.WORKFLOWS.glob("*.yaml"))
        self.assertTrue(files, "aucun workflow trouvé")
        return {path.name: path.read_text(encoding="utf-8") for path in files}

    def test_no_workflow_pipes_the_secret_into_raw_base64(self) -> None:
        for name, text in self.workflow_texts().items():
            for line in text.splitlines():
                if "GOOGLE_SERVICES_JSON_BASE64" in line and "base64 -d" in line:
                    self.fail(f"{name} décode le secret avec `base64 -d` : {line.strip()}")

    def test_each_workflow_reading_the_secret_uses_the_inject_script(self) -> None:
        for name, text in self.workflow_texts().items():
            if "GOOGLE_SERVICES_JSON_BASE64: ${{ secrets." not in text:
                continue
            self.assertIn(
                "scripts/inject_google_services.py",
                text,
                f"{name} lit GOOGLE_SERVICES_JSON_BASE64 sans passer par le script d'injection",
            )


if __name__ == "__main__":
    unittest.main()
