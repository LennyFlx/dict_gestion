# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

import processing
from qgis.core import (
    QgsFeatureRequest,
    QgsProcessingException,
    QgsProcessingFeatureSourceDefinition,
    QgsVectorLayer,
)


def fix_geometries(layer: QgsVectorLayer) -> QgsVectorLayer:
    return processing.run(
        "native:fixgeometries",
        {
            "INPUT": layer,
            "OUTPUT": "memory:",
        },
    )["OUTPUT"]


def reproject_layer(
    layer: QgsVectorLayer,
    target_crs,
) -> QgsVectorLayer:
    return processing.run(
        "native:reprojectlayer",
        {
            "INPUT": layer,
            "TARGET_CRS": target_crs,
            "OUTPUT": "memory:",
        },
    )["OUTPUT"]


def buffer_layer(
    layer: QgsVectorLayer,
    distance: float,
) -> QgsVectorLayer:
    return processing.run(
        "native:buffer",
        {
            "INPUT": layer,
            "DISTANCE": distance,
            "SEGMENTS": 5,
            "END_CAP_STYLE": 0,
            "JOIN_STYLE": 0,
            "MITER_LIMIT": 2,
            "DISSOLVE": False,
            "OUTPUT": "memory:",
        },
    )["OUTPUT"]


def extract_by_location(
    input_layer: QgsVectorLayer,
    intersect_layer: QgsVectorLayer,
) -> QgsVectorLayer:
    try:
        return processing.run(
            "native:extractbylocation",
            {
                "INPUT": input_layer,
                "PREDICATE": [0],
                "INTERSECT": intersect_layer,
                "OUTPUT": "memory:",
            },
        )["OUTPUT"]

    except QgsProcessingException:
        source = QgsProcessingFeatureSourceDefinition(
            input_layer.source(),
            selectedFeaturesOnly=False,
            featureLimit=-1,
            flags=(QgsProcessingFeatureSourceDefinition.FlagOverrideDefaultGeometryCheck),
            geometryCheck=QgsFeatureRequest.GeometrySkipInvalid,
        )

        return processing.run(
            "native:extractbylocation",
            {
                "INPUT": source,
                "PREDICATE": [0],
                "INTERSECT": intersect_layer,
                "OUTPUT": "memory:",
            },
        )["OUTPUT"]


def clip_layer(
    input_layer: QgsVectorLayer,
    overlay_layer: QgsVectorLayer,
) -> QgsVectorLayer:
    return processing.run(
        "native:clip",
        {
            "INPUT": input_layer,
            "OVERLAY": overlay_layer,
            "OUTPUT": "memory:",
        },
    )["OUTPUT"]
