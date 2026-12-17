# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from dataclasses import dataclass

from qgis.core import QgsCoordinateReferenceSystem, QgsRectangle, QgsVectorLayer

from .geometry import (
    buffer_layer,
    clip_layer,
    extract_by_location,
    fix_geometries,
    reproject_layer,
)


@dataclass(frozen=True)
class DetectedNetwork:
    type: str
    type_name: str
    layer: QgsVectorLayer


def detect_networks(
    networks: list[dict],
    extent_layer: QgsVectorLayer,
    target_crs: QgsCoordinateReferenceSystem,
) -> list[DetectedNetwork]:
    """Détecte et découpe les réseaux dans le CRS métrique de travail."""
    if not target_crs.isValid():
        raise ValueError("Le CRS de travail est invalide.")

    if not extent_layer.crs().isValid():
        raise ValueError("Le CRS de l'emprise est invalide.")

    if not networks:
        return []

    extent_layer_fix = fix_geometries(extent_layer)

    if extent_layer_fix.crs() != target_crs:
        extent_layer_fix = reproject_layer(
            extent_layer_fix,
            target_crs,
        )

    buffered_extent = buffer_layer(
        extent_layer_fix,
        distance=5,
    )

    detected: list[DetectedNetwork] = []

    for network in networks:
        layer = network.get("layer")

        if layer is None or not layer.isValid():
            continue

        if not layer.crs().isValid():
            raise ValueError(f"Le CRS de la couche réseau '{layer.name()}' est invalide.")

        if layer.crs() != target_crs:
            layer = reproject_layer(layer, target_crs)

        selected = extract_by_location(
            layer,
            buffered_extent,
        )

        if selected.featureCount() == 0:
            continue

        clipped = clip_layer(
            selected,
            buffered_extent,
        )

        if clipped.featureCount() == 0:
            continue

        detected.append(
            DetectedNetwork(
                type=network["type"],
                type_name=network["type_name"],
                layer=clipped,
            )
        )

    return detected


def calculate_network_extent(
    networks: list[DetectedNetwork],
) -> QgsRectangle | None:

    extent = QgsRectangle()

    has_geometry = False

    for network in networks:
        for feature in network.layer.getFeatures():
            geometry = feature.geometry()

            if geometry.isEmpty():
                continue

            if not has_geometry:
                extent = geometry.boundingBox()
                has_geometry = True
            else:
                extent.combineExtentWith(geometry.boundingBox())

    return extent if has_geometry else None
