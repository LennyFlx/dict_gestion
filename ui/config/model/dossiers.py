# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from dataclasses import dataclass


@dataclass
class DossiersConfig:
    """Chemins utilisés par le plugin."""

    xml_import_dir: str = ""
    export_dir: str = ""
    templates_dir: str = ""
    annexes_dir: str = ""
    dossiers_layer_id: str = ""
    database_enabled: bool = False
