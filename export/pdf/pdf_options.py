# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from dataclasses import dataclass

from qgis.core import Qgis


@dataclass(frozen=True)
class PdfExportOptions:
    dpi: int = 300

    simplify_geometries: bool = True
    include_metadata: bool = True
    force_vector_output: bool = False

    text_render_format: Qgis.TextRenderFormat = Qgis.TextRenderFormat.AlwaysText

    exclude_invisible_layers: bool = True

    write_geo_pdf: bool = True
    append_georeference: bool = True
    include_geo_pdf_features: bool = False
    use_iso32000_georeferencing: bool = True
