# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from typing import ClassVar

from qgis.PyQt.QtCore import QSettings


class PlanConfigService:
    """Gabarits et échelle utilisés pour les nouveaux dossiers."""

    DEFAULTS: ClassVar[dict[str, str]] = {
        "layout": "DICT-A4-demo",
        "overview": "DICT-ENSEMBLE-A4-demo",
        "scale": "200",
    }
    SCALES = (200, 500, 1000)
    GROUP = "dict_gestion/plans"

    def __init__(self, settings=None):
        self.settings = settings if settings is not None else QSettings()

    def load(self):
        values = {
            key: str(self.settings.value(f"{self.GROUP}/{key}", default) or default)
            for key, default in self.DEFAULTS.items()
        }
        if values["scale"] not in {str(scale) for scale in self.SCALES}:
            values["scale"] = self.DEFAULTS["scale"]
        return values

    def save(self, values):
        for key, default in self.DEFAULTS.items():
            self.settings.setValue(f"{self.GROUP}/{key}", str(values.get(key, default)).strip() or default)
        self.settings.sync()

    def reset(self):
        self.save(self.DEFAULTS)
