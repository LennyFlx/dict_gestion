# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from pathlib import Path
from tempfile import TemporaryDirectory

from qgis.core import QgsFeatureRequest

from .mapping import MappingEngine
from .exporter import GmlExporter
from .validator import GmlValidator


class MappingDiagnostic:
    """Teste un mapping StaR-DT sur un échantillon d'entités."""

    def __init__(self):
        self.engine = MappingEngine()

    def run(self, layer, mapping, network, limit=100):
        """Exécute le diagnostic du mapping."""

        if not isinstance(limit, int) or limit < 1:
            raise ValueError(
                "Le nombre d'entités doit être supérieur à zéro."
            )

        result = {
            "tested": 0,
            "success": 0,
            "failed": 0,
            "errors": [],
            "validation_errors": [],
            "gml_valid": None,
        }

        exporter = GmlExporter()

        network_id = mapping["network"]

        # Ajout du réseau de rattachement.

        exporter.add_feature(
            class_name="ReseauUtilite",
            feature_id=network_id,
            attributes=network,
        )

        request = QgsFeatureRequest().setLimit(limit)

        # Test des entités.

        for feature in layer.getFeatures(request):
            result["tested"] += 1

            try:
                attributes = self.engine.map_feature(
                    layer,
                    feature,
                    mapping,
                )

                exporter.add_feature(
                    class_name=mapping["class"],
                    feature_id=(
                        f"ouvrage_{result['tested']}"
                    ),
                    attributes=attributes,
                )

            except (ValueError, TypeError) as exc:
                result["failed"] += 1

                result["errors"].append({
                    "feature_id": feature.id(),
                    "message": str(exc),
                })

                continue

            result["success"] += 1

        # Validation du GML contenant les entités réussies.

        if result["success"] > 0:
            with TemporaryDirectory(
                prefix="dict_stardt_"
            ) as directory:

                path = Path(directory) / "diagnostic.gml"

                exporter.save(path)

                validator = GmlValidator()

                errors = validator.validate(path)

                result["validation_errors"] = errors
                result["gml_valid"] = not errors

        return result