"""Tests de durcissement des pièces justificatives client (nom de fichier et type MIME)."""

from __future__ import annotations

import pathlib
import sys
import unittest

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.rbac import MontyRole, TenantContext  # noqa: E402
from app.domain.interconnections_service import (  # noqa: E402
    InterconnectionsService,
    sanitize_document_file_name,
    sanitize_document_mime_type,
)


class DocumentFileHardeningTests(unittest.TestCase):
    def test_file_name_is_reduced_to_basename(self) -> None:
        self.assertEqual(sanitize_document_file_name("../../etc/passwd.pdf"), "passwd.pdf")
        self.assertEqual(sanitize_document_file_name("..\\..\\evil.pdf"), "evil.pdf")
        self.assertEqual(sanitize_document_file_name("dossier/accord prêt.pdf"), "accord prêt.pdf")

    def test_file_name_rejects_empty_or_dot_names(self) -> None:
        for bad in ("", "   ", ".", "..", "../"):
            with self.subTest(name=bad), self.assertRaises(ValueError):
                sanitize_document_file_name(bad)

    def test_mime_type_allowlist(self) -> None:
        self.assertEqual(sanitize_document_mime_type("application/pdf"), "application/pdf")
        self.assertEqual(sanitize_document_mime_type("IMAGE/PNG"), "image/png")
        for bad in ("text/html", "application/x-msdownload", "image/svg+xml"):
            with self.subTest(mime=bad), self.assertRaises(ValueError):
                sanitize_document_mime_type(bad)


class DocumentServiceHardeningTests(unittest.TestCase):
    def setUp(self) -> None:
        self.service = InterconnectionsService()
        self.buyer = TenantContext(user_id="usr-buyer", agency_id="agency-1", role=MontyRole.BUYER)

    def test_traversal_file_name_is_stored_as_basename(self) -> None:
        doc = self.service.add_client_document(
            self.buyer,
            title="Accord de prêt",
            doc_category="FINANCEMENT",
            file_name="../../secret/accord.pdf",
            mime_type="application/pdf",
        )
        self.assertEqual(doc.file_name, "accord.pdf")
        self.assertNotIn("..", doc.file_name)

    def test_disallowed_mime_type_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.service.add_client_document(
                self.buyer,
                title="Page piégée",
                doc_category="FINANCEMENT",
                file_name="piece.pdf",
                mime_type="text/html",
            )


if __name__ == "__main__":
    unittest.main()
