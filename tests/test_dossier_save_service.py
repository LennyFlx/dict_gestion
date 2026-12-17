# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

import sys
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT.parent), *sys.path]):
    DossierSaveService = import_module(
        f"{ROOT.name}.services.dossier_save_service"
    ).DossierSaveService
    pypdf = import_module(f"{ROOT.name}.vendor.pypdf")

CERFA = ROOT / "cerfa_template" / "cerfa_14435-04.pdf"
DENOMINATION = "Entreprise Test DICT"


class TestDossierSaveService(TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.output = root / "dossier"
        self.output.mkdir()
        self.annexes = root / "annexes"
        self.annexes.mkdir()
        self.receipt = self.output / "recepisse.pdf"
        with pypdf.PdfReader(CERFA) as reader, pypdf.PdfWriter() as writer:
            writer.clone_document_from_reader(reader)
            writer.update_page_form_field_values(
                writer.pages[0], {"Denomination": DENOMINATION}, auto_regenerate=False
            )
            writer.write(self.receipt)

    def test_flattens_receipt_and_copies_nested_annex(self):
        source = self.annexes / "plans" / "notice.txt"
        source.parent.mkdir()
        source.write_bytes(b"Notice technique")

        (self.output / "plan.pdf").write_bytes(b"Plan")
        (self.output / "source.xml").write_bytes(b"XML")
        (self.output / ".backup.pdf").write_bytes(b"Copie de travail")
        (self.annexes / "deja-presente.txt").write_bytes(b"Annexe existante")
        (self.output / "deja-presente.txt").write_bytes(b"Annexe existante")

        receipt, copies = DossierSaveService().save(self.receipt, self.output, str(self.annexes))

        target = self.output.resolve() / "plans" / "notice.txt"
        self.assertEqual(receipt, self.receipt.resolve())
        self.assertEqual(copies, [target])
        self.assertEqual(target.read_bytes(), source.read_bytes())
        with pypdf.PdfReader(receipt) as reader:
            self.assertFalse(reader.get_fields())
            self.assertNotIn("/AcroForm", reader.root_object)
            self.assertIn(DENOMINATION, reader.pages[0].extract_text())
            self.assertIn("3", reader.pages[0].extract_text().splitlines())
            # Le champ existant de comptage, désormais intégré à la page.
            counter = reader.pages[0]["/Resources"]["/XObject"]
            self.assertTrue(any(
                b"(3) Tj" in obj.get_object().get_data()
                for name, obj in counter.items()
                if name.startswith("/DICTField")
            ))
            self.assertFalse(
                any(
                    annotation.get_object().get("/Subtype") == "/Widget"
                    for page in reader.pages
                    for annotation in page.annotations or []
                )
            )

    def test_conflicting_annex_leaves_dossier_untouched(self):
        first = self.annexes / "a-nouvelle.txt"
        first.write_bytes(b"Nouvelle annexe")
        conflict = self.annexes / "z-notice.txt"
        conflict.write_bytes(b"Version entrante")
        existing = self.output / conflict.name
        existing.write_bytes(b"Version existante")
        original_receipt = self.receipt.read_bytes()

        with self.assertRaises(FileExistsError):
            DossierSaveService().save(self.receipt, self.output, str(self.annexes))

        self.assertEqual(existing.read_bytes(), b"Version existante")
        self.assertEqual(self.receipt.read_bytes(), original_receipt)
        self.assertEqual(set(self.output.iterdir()), {self.receipt, existing})
