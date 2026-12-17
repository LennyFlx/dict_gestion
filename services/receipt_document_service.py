# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

"""Génération et remplacement du récépissé."""

from pathlib import Path
from tempfile import TemporaryDirectory


def generate_receipt(prefill_service, demande, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".cerfa-", dir=output_path.parent) as folder:
        staged = Path(folder) / output_path.name
        prefill_service.prefill(demande, output_path=staged)
        if not staged.is_file():
            raise RuntimeError("Le récépissé n’a pas été créé.")
        staged.replace(output_path)
