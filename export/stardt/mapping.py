# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsExpression,
    QgsExpressionContext,
    QgsExpressionContextUtils,
    QgsGeometry,
    QgsCurve,
    QgsProject,
    QgsVariantUtils,
    QgsWkbTypes,
)

from math import isfinite

from .catalog import Catalog
from .datatypes import (
    is_measure,
    normalize_measure,
    normalize_value,
    property_items,
)

class MappingError(ValueError):
    """Erreur lors de l'application du mapping."""


class MappingEngine:
    """Conversion des entités QGIS vers le modèle StaR-DT."""

    def __init__(self):
        self.catalog = Catalog()

    def _evaluate(self, layer, feature, rule):
        """Évalue une règle de mapping."""

        mode = rule["mode"]
        value = rule.get("value")

        if mode == "omit":
            return None

        if mode == "field":
            if value not in feature.fields().names():
                raise MappingError(
                    f"Champ source introuvable : {value}"
                )

            result = feature[value]

        elif mode == "constant":
            result = value

        elif mode == "expression":
            expression = QgsExpression(value)

            if expression.hasParserError():
                raise MappingError(
                    expression.parserErrorString()
                )

            context = QgsExpressionContext()

            context.appendScopes(
                QgsExpressionContextUtils.globalProjectLayerScopes(
                    layer
                )
            )

            context.setFeature(feature)

            result = expression.evaluate(context)

            if expression.hasEvalError():
                raise MappingError(
                    expression.evalErrorString()
                )

        else:
            raise MappingError(
                f"Mode de mapping inconnu : {mode}"
            )

        if result is None or QgsVariantUtils.isNull(result):
            return None

        conversions = rule.get("values")

        def convert(item):
            if item is None or QgsVariantUtils.isNull(item):
                raise MappingError(
                    "Une liste contient une valeur nulle."
                )

            if conversions is None:
                return item

            key = str(item)

            if key not in conversions:
                raise MappingError(
                    f"Valeur métier non associée : {item}"
                )

            return conversions[key]

        if isinstance(result, (list, tuple)):
            return [convert(item) for item in result]

        return convert(result)

    def _geometry(self, layer, feature, class_name):
        """Convertit la géométrie source vers le StaR-DT."""

        geometry = QgsGeometry(feature.geometry())

        if geometry.isEmpty():
            raise MappingError("Géométrie vide.")

        if not layer.crs().isValid():
            raise MappingError(
                "Le SCR de la couche source est invalide."
            )

        wkb_type = geometry.wkbType()

        if QgsWkbTypes.hasZ(wkb_type) or QgsWkbTypes.hasM(wkb_type):
            raise MappingError(
                "Les géométries Z et M ne sont pas encore prises en charge."
            )

        # Extraction de la géométrie simple.
        if geometry.isMultipart():
            parts = geometry.asGeometryCollection()

            if len(parts) != 1:
                raise MappingError(
                    "Les géométries comportant plusieurs parties "
                    "ne sont pas encore prises en charge."
                )

            geometry = parts[0]

        # Conversion explicite des courbes en LineString.
        abstract_geometry = geometry.constGet()

        if isinstance(abstract_geometry, QgsCurve):
            geometry = QgsGeometry(
                abstract_geometry.curveToLine()
            )

        # Reprojection en Lambert-93.
        target_crs = QgsCoordinateReferenceSystem("EPSG:2154")

        if layer.crs() != target_crs:
            transform = QgsCoordinateTransform(
                layer.crs(),
                target_crs,
                QgsProject.instance(),
            )

            result = geometry.transform(transform)

            if result != 0:
                raise MappingError(
                    "Impossible de reprojeter la géométrie."
                )

        if geometry.isEmpty():
            raise MappingError(
                "Géométrie vide après conversion."
            )

        wkb_type = geometry.wkbType()

        allowed_types = self.catalog.geometry_types(class_name)

        if wkb_type == QgsWkbTypes.Type.Point:
            if "point" not in allowed_types:
                raise MappingError(
                    f"La classe {class_name} "
                    "n'accepte pas les points."
                )

            point = geometry.asPoint()

            coordinates = [
                (point.x(), point.y())
            ]

            geometry_type = "Point"

        elif wkb_type == QgsWkbTypes.Type.LineString:
            if "curve" not in allowed_types:
                raise MappingError(
                    f"La classe {class_name} "
                    "n'accepte pas les lignes."
                )

            coordinates = [
                (point.x(), point.y())
                for point in geometry.asPolyline()
            ]

            if len(coordinates) < 2:
                raise MappingError(
                    "Géométrie linéaire invalide."
                )

            geometry_type = "LineString"

        else:
            raise MappingError(
                "Type de géométrie non pris en charge : "
                f"{QgsWkbTypes.displayString(wkb_type)}"
            )

        if not all(
                isfinite(x) and isfinite(y)
                for x, y in coordinates
        ):
            raise MappingError(
                "La géométrie contient des coordonnées invalides."
            )

        return {
            "type": geometry_type,
            "coordinates": coordinates,
        }

    def _normalize_property(self, prop, value, rule):
        """Normalise les valeurs d'une propriété StaR-DT."""

        items = property_items(prop, value)

        if not items:
            return None

        allowed_values = self.catalog.values(prop)

        allowed_codes = {
            item["code"]
            for item in allowed_values
        }

        normalized = []

        for item in items:
            if allowed_codes:
                item = str(item)

                if item not in allowed_codes:
                    raise MappingError(
                        f"Valeur StaR-DT invalide : {item}"
                    )

            elif prop.get("code_list"):
                raise MappingError(
                    "Nomenclature absente ou non exploitable."
                )

            if is_measure(prop):
                item = normalize_measure(
                    prop,
                    item,
                    rule.get("unit"),
                )

            else:
                item = normalize_value(prop, item)

            normalized.append(item)

        if prop["max_occurs"] == 1:
            return normalized[0]

        return normalized

    def map_feature(self, layer, feature, mapping):
        """Applique un mapping à une entité QGIS."""

        class_name = mapping["class"]
        rules = mapping["attributes"]

        definition = self.catalog.get_class(class_name)

        if definition["abstract"]:
            raise MappingError(
                f"La classe {class_name} est abstraite."
            )

        properties = self.catalog.properties(class_name)

        property_names = {
            prop["name"]
            for prop in properties
        }

        unknown = set(rules) - property_names

        if unknown:
            raise MappingError(
                f"Attributs StaR-DT inconnus : "
                f"{', '.join(sorted(unknown))}"
            )

        attributes = {}

        for prop in properties:
            name = prop["name"]

            try:
                if name == "reseau":
                    value = mapping.get("network")

                    if not isinstance(value, str) or not value.strip():
                        raise MappingError(
                            "Réseau de rattachement non renseigné."
                        )

                elif name == "geometrie":
                    value = self._geometry(
                        layer,
                        feature,
                        class_name,
                    )

                else:
                    rule = rules.get(name, {})
                    value = None

                    if rule:
                        value = self._evaluate(
                            layer,
                            feature,
                            rule,
                        )

                    if value is not None and (
                            prop.get("target")
                            or prop.get("inline_type")
                            or prop.get("geometry_family")
                    ):
                        raise MappingError(
                            "Propriété complexe non prise en charge."
                        )

                    value = self._normalize_property(
                        prop,
                        value,
                        rule,
                    )

                if value is not None:
                    attributes[name] = value

            except (ValueError, TypeError) as exc:
                raise MappingError(
                    f"Couche : {layer.name()} | "
                    f"Entité : {feature.id()} | "
                    f"Attribut : {name} | "
                    f"{exc}"
                ) from exc

        return attributes