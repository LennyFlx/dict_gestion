# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from pathlib import Path

from qgis.core import Qgis, QgsMapLayer, QgsMessageLog, QgsVectorLayer
from qgis.PyQt.QtCore import QSettings


class StyleConfigService:
    GROUP = "dict_gestion/styles"
    LAYERS = {"emprise": "Emprise des travaux", "folios": "Folios"}
    CATEGORIES = QgsMapLayer.StyleCategory.Symbology | QgsMapLayer.StyleCategory.Labeling

    def __init__(self):
        self.settings = QSettings()

    def path(self, role: str) -> str:
        return self.settings.value(f"{self.GROUP}/{role}", "", type=str)

    def save(self, paths: dict[str, str]) -> None:
        for role, path in paths.items():
            if not path:
                continue
            # Les deux couches générées sont polygonales et les folios utilisent ces champs.
            uri = "Polygon"
            if role == "folios":
                uri += "?field=numero:integer&field=layout:string&field=print_scale:integer"
            preview = QgsVectorLayer(uri, self.LAYERS[role], "memory")
            message, loaded = self._load(preview, path)
            if not loaded:
                raise ValueError(f"{self.LAYERS[role]} : {message}")

        for role, path in paths.items():
            self.settings.setValue(f"{self.GROUP}/{role}", path)
        self.settings.sync()

    def reset(self) -> None:
        self.settings.remove(self.GROUP)
        self.settings.sync()

    def apply(self, layer: QgsVectorLayer, role: str) -> bool:
        path = self.path(role)
        if not path:
            return False
        message, loaded = self._load(layer, path)
        if not loaded:
            QgsMessageLog.logMessage(
                f"{self.LAYERS[role]} : {message}",
                "DICT Gestion",
                Qgis.MessageLevel.Warning,
            )
        return loaded

    def _load(self, layer: QgsVectorLayer, path: str) -> tuple[str, bool]:
        file = Path(path)
        if file.suffix.lower() != ".qml" or not file.is_file():
            return f"Fichier QML introuvable ou invalide : {path}", False
        message, loaded = layer.loadNamedStyle(path, categories=self.CATEGORIES)
        return (message if loaded else f"{path} — {message}"), loaded
