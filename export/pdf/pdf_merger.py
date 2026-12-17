# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from pathlib import Path

from ...vendor.pypdf import PdfWriter


class PdfMerger:
    """Assemble plusieurs fichiers PDF en un seul document."""

    def merge(
        self,
        input_files: list[Path],
        output_file: Path,
    ) -> None:
        if not input_files:
            raise ValueError("Aucun fichier PDF à assembler.")

        output_file.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        writer = PdfWriter()

        try:
            for input_file in input_files:
                if not input_file.is_file():
                    raise FileNotFoundError(f"Fichier PDF introuvable : {input_file}")

                writer.append(str(input_file))

            with output_file.open("wb") as file:
                writer.write(file)

        finally:
            writer.close()
