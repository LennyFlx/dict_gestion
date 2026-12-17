# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from qgis.core import (
    QgsFeature,
    QgsFillSymbol,
    QgsGeometry,
    QgsSingleSymbolRenderer,
    QgsVectorLayer,
)

from ..mapper.models.emprise import Emprise
from ..services.style_config_service import StyleConfigService


def create_emprise_layer(emprise: Emprise) -> QgsVectorLayer:
    layer = QgsVectorLayer(
        f"Polygon?crs={emprise.epsg}",
        "Emprise des travaux",
        "memory",
    )

    if not layer.isValid():
        raise RuntimeError("Impossible de créer la couche mémoire de l'emprise.")

    feature = QgsFeature()
    feature.setGeometry(QgsGeometry.fromWkt(emprise.geometry.wkt))

    layer.dataProvider().addFeature(feature)
    layer.updateExtents()

    if not StyleConfigService().apply(layer, "emprise"):
        symbol = QgsFillSymbol.createSimple(
            {
                "color": "255,246,246,51",
                "outline_color": "#000000",
                "outline_width": "0.6",
            }
        )
        layer.setRenderer(QgsSingleSymbolRenderer(symbol))

    layer.triggerRepaint()

    return layer
