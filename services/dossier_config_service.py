# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from qgis.PyQt.QtCore import QSettings

from ..ui.config.model.dossiers import DossiersConfig


class DossiersConfigService:
    """Gère les chemins de configuration de DICT Gestion."""

    GROUP = "dict_gestion/dossiers"

    FIELDS = (
        "xml_import_dir",
        "export_dir",
        "templates_dir",
        "annexes_dir",
        "dossiers_layer_id",
    )

    def __init__(self, settings=None):
        self._settings = settings if settings is not None else QSettings()

    def load(self) -> DossiersConfig:
        values = {}

        self._settings.beginGroup(self.GROUP)
        try:
            for field in self.FIELDS:
                values[field] = str(self._settings.value(field, ""))
            values["database_enabled"] = self._settings.value(
                "database_enabled", bool(values["dossiers_layer_id"]), type=bool
            )
        finally:
            self._settings.endGroup()

        return DossiersConfig(**values)

    def save(self, config: DossiersConfig) -> None:
        self._settings.beginGroup(self.GROUP)
        try:
            self._settings.setValue("database_enabled", config.database_enabled)
            for field in self.FIELDS:
                self._settings.setValue(
                    field,
                    getattr(config, field),
                )
        finally:
            self._settings.endGroup()

        self._settings.sync()

    def reset(self) -> None:
        self._settings.beginGroup(self.GROUP)
        try:
            self._settings.remove("")
        finally:
            self._settings.endGroup()

        self._settings.sync()
