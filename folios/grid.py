# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

import math
from dataclasses import dataclass

from qgis.core import QgsGeometry, QgsLayout, QgsPointXY, QgsRectangle, QgsSpatialIndex


@dataclass(frozen=True)
class FolioDimensions:
    width: float
    height: float


def calculate_grid_dimensions(
    extent: QgsRectangle,
    dimensions: FolioDimensions,
) -> tuple[int, int]:
    import math

    width = extent.width()
    height = extent.height()

    columns = math.ceil(width / dimensions.width)
    rows = math.ceil(height / dimensions.height)

    return columns, rows


def generate_grid(
    extent: QgsRectangle,
    dimensions: FolioDimensions,
) -> list[QgsGeometry]:

    columns = math.ceil(extent.width() / dimensions.width)

    rows = math.ceil(extent.height() / dimensions.height)

    total_width = columns * dimensions.width
    total_height = rows * dimensions.height

    margin_x = (total_width - extent.width()) / 2
    margin_y = (total_height - extent.height()) / 2

    x_origin = extent.xMinimum() - margin_x
    y_origin = extent.yMaximum() + margin_y

    cells: list[QgsGeometry] = []

    for row in range(rows):
        for column in range(columns):
            x = x_origin + column * dimensions.width

            y = y_origin - row * dimensions.height

            points = [
                QgsPointXY(
                    x,
                    y,
                ),
                QgsPointXY(
                    x + dimensions.width,
                    y,
                ),
                QgsPointXY(
                    x + dimensions.width,
                    y - dimensions.height,
                ),
                QgsPointXY(
                    x,
                    y - dimensions.height,
                ),
                QgsPointXY(
                    x,
                    y,
                ),
            ]

            cells.append(QgsGeometry.fromPolygonXY([points]))

    return cells


def filter_grid_by_networks(
    cells: list[QgsGeometry],
    network_layers: list,
) -> list[QgsGeometry]:

    indexes = []

    for layer in network_layers:
        features_by_id = {}

        index = QgsSpatialIndex()

        for feature in layer.getFeatures():
            features_by_id[feature.id()] = feature
            index.addFeature(feature)

        if not features_by_id:
            continue

        indexes.append(
            (
                index,
                features_by_id,
            )
        )

    if not indexes:
        return []

    filtered_cells: list[QgsGeometry] = []

    for cell in cells:
        intersects_network = False

        for index, features_by_id in indexes:
            candidate_ids = index.intersects(cell.boundingBox())

            for feature_id in candidate_ids:
                feature = features_by_id.get(feature_id)

                if feature is None:
                    continue

                if cell.intersects(feature.geometry()):
                    intersects_network = True
                    break

            if intersects_network:
                break

        if intersects_network:
            filtered_cells.append(cell)

    return filtered_cells


def calculate_folio_dimensions(
    layout: QgsLayout,
    scale: int,
) -> FolioDimensions:
    carte = layout.itemById("Carte")

    if carte is None:
        raise ValueError("L'item 'Carte' est introuvable dans le layout.")

    size = carte.sizeWithUnits()

    width = size.width() / 1000 * scale
    height = size.height() / 1000 * scale

    if width <= 0 or height <= 0:
        raise ValueError("Les dimensions du folio doivent être positives.")

    return FolioDimensions(
        width=width,
        height=height,
    )
