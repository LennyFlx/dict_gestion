# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from qgis.core import QgsCoordinateTransform, QgsProject

from ..emprise.emprise_layer import create_emprise_layer
from .layer_group_service import add_generated_layer


class EmpriseService:
    LAYER_ROLE_PROPERTY = "dict_gestion/layer_role"
    LAYER_ROLE = "emprise"

    def __init__(self, iface):
        self.iface = iface

    def create_and_add(self, emprise):
        project = QgsProject.instance()

        layer = create_emprise_layer(emprise)
        layer.setCustomProperty(
            self.LAYER_ROLE_PROPERTY,
            self.LAYER_ROLE,
        )

        previous_layer_ids = [
            existing.id()
            for existing in project.mapLayers().values()
            if existing.customProperty(self.LAYER_ROLE_PROPERTY, "") == self.LAYER_ROLE
        ]

        project.removeMapLayers(previous_layer_ids)
        add_generated_layer(project, layer)

        self.zoom_to_layer(layer)
        return layer

    def zoom_to_layer(self, layer):
        canvas = self.iface.mapCanvas()

        layer.updateExtents()

        extent = layer.extent()

        transform = QgsCoordinateTransform(
            layer.crs(),
            canvas.mapSettings().destinationCrs(),
            QgsProject.instance(),
        )

        extent = transform.transformBoundingBox(extent)

        canvas.setExtent(extent)
        canvas.refresh()
