# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from qgis.core import QgsProject

from .config import StarDTConfig
from .extraction import SpatialExtractor
from .mapping import MappingEngine
from .exporter import GmlExporter
from .validator import GmlValidator


class StarDTExportError(RuntimeError):
    """Erreur lors de l'export StaR-DT."""


class StarDTExportService:
    """Orchestre la génération d'un fichier StaR-DT."""

    def __init__(self, project=None):
        self.project = (
            project if project is not None
            else QgsProject.instance()
        )

        self.settings = StarDTConfig(self.project)
        self.extractor = SpatialExtractor(self.project)

    def export(self, area, area_crs, path):
        """Génère et valide un fichier StaR-DT."""

        path = Path(path)

        config = self.settings.load()

        if not config["enabled"]:
            raise StarDTExportError(
                "La fonctionnalité StaR-DT est désactivée."
            )

        networks = config["networks"]
        mappings = config["mappings"]

        if not mappings:
            raise StarDTExportError(
                "Aucun mapping StaR-DT n'est configuré."
            )

        if not networks:
            raise StarDTExportError(
                "Aucun réseau StaR-DT n'est configuré."
            )

        if not path.parent.is_dir():
            raise StarDTExportError(
                f"Le dossier de destination est introuvable : "
                f"{path.parent}"
            )

        if path.exists():
            raise StarDTExportError(
                f"Le fichier de destination existe déjà : {path}"
            )

        engine = MappingEngine()
        exporter = GmlExporter()

        exported_networks = set()

        result = {
            "path": None,
            "feature_count": 0,
            "network_count": 0,
            "layers": {},
        }

        for layer_id, mapping in mappings.items():

            layer = self.project.mapLayer(layer_id)

            if layer is None:
                raise StarDTExportError(
                    f"Couche configurée introuvable : "
                    f"{layer_id}"
                )

            network_id = mapping.get("network")

            network = networks.get(network_id)

            if network is None:
                raise StarDTExportError(
                    f"Réseau de rattachement introuvable "
                    f"pour la couche {layer.name()}."
                )

            layer_count = 0

            try:
                features = self.extractor.extract(
                    layer,
                    area,
                    area_crs,
                )

                for feature in features:

                    attributes = engine.map_feature(
                        layer,
                        feature,
                        mapping,
                    )

                    # Ajout unique du réseau de rattachement.
                    if network_id not in exported_networks:

                        exporter.add_feature(
                            class_name="ReseauUtilite",
                            feature_id=network_id,
                            attributes=network,
                        )

                        exported_networks.add(network_id)

                    # Identifiant GML unique pour l'ouvrage.
                    feature_id = (
                        f"ouvrage_{uuid4().hex}"
                    )

                    exporter.add_feature(
                        class_name=mapping["class"],
                        feature_id=feature_id,
                        attributes=attributes,
                    )

                    layer_count += 1
                    result["feature_count"] += 1

            except Exception as exc:
                raise StarDTExportError(
                    f"Échec de l'export de la couche "
                    f"{layer.name()} : {exc}"
                ) from exc

            result["layers"][layer_id] = {
                "name": layer.name(),
                "class": mapping["class"],
                "network": network_id,
                "feature_count": layer_count,
            }

        result["network_count"] = len(
            exported_networks
        )

        # Aucun ouvrage concerné : aucun fichier généré.
        if result["feature_count"] == 0:
            return result

        # Génération et validation avant publication.
        try:
            with TemporaryDirectory(
                prefix=".stardt_",
                dir=path.parent,
            ) as directory:

                temporary_path = (
                    Path(directory) / "stardt.gml"
                )

                exporter.save(temporary_path)

                validator = GmlValidator()

                errors = validator.validate(
                    temporary_path
                )

                if errors:
                    raise StarDTExportError(
                        "Le fichier GML généré est invalide :\n"
                        + "\n".join(errors)
                    )

                # Protection contre un fichier créé
                # pendant le traitement.
                if path.exists():
                    raise StarDTExportError(
                        f"Le fichier existe déjà : {path}"
                    )

                # Déplacement du fichier validé.
                temporary_path.rename(path)

        except StarDTExportError:
            raise

        except Exception as exc:
            raise StarDTExportError(
                f"Impossible de finaliser le fichier "
                f"StaR-DT : {exc}"
            ) from exc

        result["path"] = path

        return result