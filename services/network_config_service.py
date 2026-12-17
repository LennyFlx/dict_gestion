# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

import json
import logging
from typing import ClassVar

from qgis.core import (
    QgsExpressionContextUtils,
    QgsMapLayerType,
    QgsProject,
)

from ..ui.config.model.network import NetworkConfig, NetworksConfig

logger = logging.getLogger(__name__)


class NetworkConfigService:
    VARIABLE_NAME = "dict_reseaux"

    NETWORK_TYPES: ClassVar[dict[str, str]] = {
        "EA": "Eau potable",
        "EU": "Eaux usées",
        "EL": "Électricité / éclairage public",
        "HC": "Hydrocarbures",
        "PC": "Produits chimiques",
        "GA": "Gaz combustibles",
        "CU": "Réseaux thermiques",
        "TL": "Télécommunications",
        "TR": "Transport ferroviaire / guidé",
        "DE": "Transport de déchets",
        "DI": "Ouvrage anti-inondation",
    }

    def __init__(self, project=None):
        self._project = project or QgsProject.instance()

    def get_network_config(self) -> list[dict]:
        """Lit la configuration brute des réseaux du projet."""
        value = QgsExpressionContextUtils.projectScope(self._project).variable(self.VARIABLE_NAME)

        if not value:
            return []

        try:
            data = json.loads(str(value))
        except (TypeError, ValueError):
            logger.exception("Impossible de lire dict_reseaux.")
            return []

        if not isinstance(data, list):
            logger.error("dict_reseaux doit contenir une liste.")
            return []

        result = []

        for item in data:
            if not isinstance(item, dict):
                continue

            code = str(item.get("type", "")).strip()
            if not code:
                continue

            # Nouveau format : layer_ids.
            layer_ids = item.get("layer_ids")

            # Compatibilité temporaire avec l'ancien format.
            if layer_ids is None:
                old_name = str(item.get("layer_name", "")).strip()

                matches = self._project.mapLayersByName(old_name) if old_name else []
                layer_ids = [matches[0].id()] if matches else []

            if not isinstance(layer_ids, list):
                layer_ids = []

            clean_ids = [
                str(layer_id) for layer_id in layer_ids if isinstance(layer_id, str) and layer_id
            ]

            result.append(
                {
                    "type": code,
                    "type_name": str(item.get("type_name", self.NETWORK_TYPES.get(code, code))),
                    "layer_ids": list(dict.fromkeys(clean_ids)),
                }
            )

        return result

    def load(self) -> NetworksConfig:
        raw_networks = self.get_network_config()

        return NetworksConfig(
            networks=[
                NetworkConfig(
                    type=item["type"],
                    type_name=item["type_name"],
                    layer_ids=item["layer_ids"],
                )
                for item in raw_networks
            ]
        )

    def save(self, config: NetworksConfig) -> None:
        self.save_network_config(
            [
                {
                    "type": network.type,
                    "type_name": network.type_name,
                    "layer_ids": network.layer_ids,
                }
                for network in config.networks
            ]
        )

    def save_network_config(
        self,
        networks: list[dict],
    ) -> None:
        """Enregistre la configuration dans les variables du projet."""
        payload = json.dumps(
            networks,
            ensure_ascii=False,
        )

        QgsExpressionContextUtils.setProjectVariable(
            self._project,
            self.VARIABLE_NAME,
            payload,
        )

    def get_vector_layers(self):
        """Retourne les couches vectorielles du projet."""
        return [
            layer
            for layer in self._project.mapLayers().values()
            if (layer.type() == QgsMapLayerType.VectorLayer and layer.isValid())
        ]

    def get_layer(self, layer_id: str):
        """Résout un identifiant de couche."""
        layer = self._project.mapLayer(layer_id)

        if layer is None or layer.type() != QgsMapLayerType.VectorLayer or not layer.isValid():
            return None

        return layer

    def get_layer_name(self, layer_id: str) -> str:
        layer = self.get_layer(layer_id)
        return layer.name() if layer else "Couche introuvable"

    def get_project_layers(self):

        return [
            layer
            for layer in self._project.mapLayers().values()
            if (layer.type() == QgsMapLayerType.VectorLayer and layer.isValid())
        ]
