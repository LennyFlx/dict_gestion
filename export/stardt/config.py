# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

import json

from qgis.core import QgsProject


class StarDTConfig:
    """Gestion de la configuration StaR-DT du projet QGIS."""

    SCOPE = "dict_stardt"
    KEY = "config"

    def __init__(self, project=None):
        self.project = (
            project if project is not None
            else QgsProject.instance()
        )

    @staticmethod
    def default_config():
        """Retourne la configuration par défaut."""

        return {
            "enabled": False,
            "networks": {},
            "mappings": {},
        }

    def load(self):
        """Charge la configuration du projet QGIS."""

        raw, exists = self.project.readEntry(
            self.SCOPE,
            self.KEY,
            "",
        )

        if not exists:
            return self.default_config()

        try:
            config = json.loads(raw)

        except (json.JSONDecodeError, TypeError) as exc:
            raise ValueError(
                "La configuration StaR-DT est invalide."
            ) from exc

        self._validate_structure(config)

        return config

    def save(self, config):
        """Enregistre la configuration dans le projet QGIS."""

        self._validate_structure(config)

        raw = json.dumps(
            config,
            ensure_ascii=False,
            allow_nan=False,
        )

        success = self.project.writeEntry(
            self.SCOPE,
            self.KEY,
            raw,
        )

        if not success:
            raise RuntimeError(
                "Impossible d'enregistrer la configuration StaR-DT."
            )

        self.project.setDirty(True)

    def is_enabled(self):
        """Indique si le StaR-DT est activé."""

        return self.load()["enabled"]

    def get_networks(self):
        """Retourne les réseaux configurés."""

        return self.load()["networks"]

    def get_mappings(self):
        """Retourne les mappings configurés."""

        return self.load()["mappings"]

    def get_mapping(self, layer_id):
        """Retourne le mapping associé à une couche."""

        return self.get_mappings().get(layer_id)

    @staticmethod
    def _validate_structure(config):
        """Vérifie la structure générale de la configuration."""

        if not isinstance(config, dict):
            raise ValueError(
                "La configuration doit être un dictionnaire."
            )

        if not isinstance(config.get("enabled"), bool):
            raise ValueError(
                "Le paramètre enabled doit être un booléen."
            )

        if not isinstance(config.get("networks"), dict):
            raise ValueError(
                "La configuration des réseaux est invalide."
            )

        if not isinstance(config.get("mappings"), dict):
            raise ValueError(
                "La configuration des mappings est invalide."
            )

    def reset(self):
        """Réinitialise la configuration StaR-DT."""

        self.save(self.default_config())