# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from dataclasses import dataclass

from qgis.core import QgsVectorLayer


@dataclass(frozen=True)
class FolioGenerationResult:
    layer: QgsVectorLayer | None
    network_types: list[str]
