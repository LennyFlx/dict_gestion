# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from qgis.PyQt.QtCore import QSettings

from ..ui.config.model.recepisse import RecepisseConfig


class ConfigService:
    """Gère la configuration du récépissé dans les paramètres QGIS."""

    GROUP = "dict_gestion/recepisse"

    FIELDS = (
        "raison_sociale",
        "personne_a_contacter",
        "adresse",
        "lieu_dit_bp",
        "code_postal",
        "commune",
        "telephone_exp",
        "fax",
        "tel_endommagement",
        "resp_nom",
        "resp_designation_service",
        "resp_tel",
        "nom_signataire",
    )

    def __init__(self, settings=None):
        self._settings = settings if settings is not None else QSettings()

    def load(self) -> RecepisseConfig:
        values = {}

        self._settings.beginGroup(self.GROUP)
        try:
            for field in self.FIELDS:
                values[field] = str(self._settings.value(field, ""))
        finally:
            self._settings.endGroup()

        return RecepisseConfig(**values)

    def save(self, config: RecepisseConfig) -> None:
        self._settings.beginGroup(self.GROUP)
        try:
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
