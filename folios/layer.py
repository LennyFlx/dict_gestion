# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from qgis.core import (
    Qgis,
    QgsCoordinateReferenceSystem,
    QgsFeature,
    QgsField,
    QgsFillSymbol,
    QgsGeometry,
    QgsPalLayerSettings,
    QgsSimpleFillSymbolLayer,
    QgsSingleSymbolRenderer,
    QgsTextBufferSettings,
    QgsTextFormat,
    QgsVectorLayer,
    QgsVectorLayerSimpleLabeling,
)
from qgis.PyQt.QtCore import QVariant
from qgis.PyQt.QtGui import QColor, QFont

from ..services.style_config_service import StyleConfigService


def create_folio_layer(
    geometries: list[QgsGeometry],
    layout_name: str,
    print_scale: int,
    crs: QgsCoordinateReferenceSystem,
) -> QgsVectorLayer:

    if not crs.isValid():
        raise ValueError("Le CRS des folios est invalide.")

    layer = QgsVectorLayer(
        "Polygon",
        "Folios",
        "memory",
    )
    layer.setCrs(crs)

    if not layer.isValid():
        raise RuntimeError("Impossible de créer la couche mémoire des folios.")

    provider = layer.dataProvider()

    provider.addAttributes(
        [
            QgsField("numero", QVariant.Int),
            QgsField("layout", QVariant.String),
            QgsField("print_scale", QVariant.Int),
        ]
    )

    layer.updateFields()

    features: list[QgsFeature] = []

    for numero, geometry in enumerate(geometries, start=1):
        feature = QgsFeature(layer.fields())

        feature.setGeometry(geometry)

        feature.setAttributes(
            [
                numero,
                layout_name,
                print_scale,
            ]
        )

        features.append(feature)

    provider.addFeatures(features)
    layer.updateExtents()

    return layer


def apply_folio_style(layer: QgsVectorLayer) -> None:
    if not StyleConfigService().apply(layer, "folios"):
        symbol = QgsFillSymbol.createSimple(
            {"style": "no", "outline_color": "#ffffff", "outline_width": "0.8"}
        )
        symbol.appendSymbolLayer(
            QgsSimpleFillSymbolLayer.create(
                {
                    "style": "no",
                    "outline_color": "#3b3b3b",
                    "outline_width": "0.2",
                    "outline_style": "dash",
                }
            )
        )
        layer.setRenderer(QgsSingleSymbolRenderer(symbol))

        labels = QgsPalLayerSettings()
        labels.fieldName = "numero"
        labels.geometryGenerator = "make_point(x_min($geometry), y_max($geometry))"
        labels.geometryGeneratorEnabled = True
        labels.geometryGeneratorType = Qgis.GeometryType.Point
        labels.placement = Qgis.LabelPlacement.AroundPoint
        text_format = QgsTextFormat()
        font = QFont("Consolas")
        font.setBold(True)
        text_format.setFont(font)
        text_format.setSize(10)
        text_format.setSizeUnit(Qgis.RenderUnit.MapUnits)
        text_format.setColor(QColor("white"))
        buffer = QgsTextBufferSettings()
        buffer.setEnabled(True)
        buffer.setSize(0.6)
        buffer.setColor(QColor("black"))
        text_format.setBuffer(buffer)
        labels.setFormat(text_format)
        layer.setLabeling(QgsVectorLayerSimpleLabeling(labels))
        layer.setLabelsEnabled(True)

    layer.triggerRepaint()
