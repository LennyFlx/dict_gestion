# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from qgis.core import (
    Qgis,
    QgsCoordinateTransform,
    QgsFeatureRequest,
    QgsGeometry,
    QgsProject,
    QgsVectorLayer,
    QgsWkbTypes,
)


class ExtractionError(ValueError):
    """Erreur lors de l'extraction spatiale des ouvrages."""


class SpatialExtractor:
    """Extraction des ouvrages concernés par une zone."""

    def __init__(self, project=None):
        self.project = (
            project if project is not None
            else QgsProject.instance()
        )

    @staticmethod
    def _validate_area(area, area_crs):
        """Vérifie la zone d'extraction."""

        if area is None or area.isEmpty():
            raise ExtractionError(
                "La zone d'extraction est vide."
            )

        if not area_crs.isValid():
            raise ExtractionError(
                "Le SCR de la zone d'extraction est invalide."
            )

        if area.type() != QgsWkbTypes.GeometryType.Polygon:
            raise ExtractionError(
                "La zone d'extraction doit être polygonale."
            )

        if not area.isGeosValid():
            raise ExtractionError(
                "La géométrie de la zone est invalide."
            )

    @staticmethod
    def _validate_layer(layer):
        """Vérifie la couche source."""

        if not isinstance(layer, QgsVectorLayer):
            raise ExtractionError(
                "La couche source n'est pas vectorielle."
            )

        if not layer.isValid() or not layer.isSpatial():
            raise ExtractionError(
                f"Couche invalide ou non spatiale : "
                f"{layer.name()}"
            )

        if not layer.crs().isValid():
            raise ExtractionError(
                f"SCR invalide pour la couche : "
                f"{layer.name()}"
            )

    def _transform_area(self, area, area_crs, layer):
        """Reprojette la zone dans le SCR de la couche."""

        geometry = QgsGeometry(area)

        if area_crs == layer.crs():
            return geometry

        transform = QgsCoordinateTransform(
            area_crs,
            layer.crs(),
            self.project,
        )

        try:
            result = geometry.transform(transform)

        except Exception as exc:
            raise ExtractionError(
                f"Impossible de reprojeter la zone "
                f"pour la couche {layer.name()} : {exc}"
            ) from exc

        if result != Qgis.GeometryOperationResult.Success:
            raise ExtractionError(
                f"Échec de la reprojection pour "
                f"la couche {layer.name()}."
            )

        return geometry

    def extract(self, layer, area, area_crs):
        """Retourne les entités intersectant la zone."""

        self._validate_area(area, area_crs)
        self._validate_layer(layer)

        local_area = self._transform_area(
            area,
            area_crs,
            layer,
        )

        if (
            local_area.isEmpty()
            or not local_area.isGeosValid()
            or local_area.boundingBox().isEmpty()
        ):
            raise ExtractionError(
                "La zone reprojetée est invalide."
            )

        # Préfiltrage spatial auprès du fournisseur.
        request = QgsFeatureRequest()

        request.setFilterRect(
            local_area.boundingBox()
        )

        # Préparation du moteur géométrique.
        geometry_engine = QgsGeometry.createGeometryEngine(
            local_area.constGet()
        )

        geometry_engine.prepareGeometry()

        for feature in layer.getFeatures(request):
            geometry = feature.geometry()

            if geometry.isEmpty():
                raise ExtractionError(
                    f"Couche : {layer.name()} | "
                    f"Entité : {feature.id()} | "
                    "Géométrie vide."
                )

            # Intersection exacte avec la zone.
            if geometry_engine.intersects(
                geometry.constGet()
            ):
                yield feature