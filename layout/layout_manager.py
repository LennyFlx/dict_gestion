# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations
from pathlib import Path

from ..services.dossier_config_service import DossiersConfigService
from qgis.PyQt.QtXml import QDomDocument
from qgis.core import (
    QgsLayoutItemMap,
    QgsPrintLayout,
    QgsProject,
    QgsReadWriteContext,
    QgsPathResolver
)


class LayoutManager:
    """Gère les mises en page QGIS utilisées par le plugin."""

    MAP_ITEM_ID = "Carte"

    DEFAULT_TEMPLATES_DIR = (
        Path(__file__).resolve().parents[1]
        / "resources"
        / "layouts"
    )

    def __init__(
        self,
        project: QgsProject | None = None,
    ) -> None:
        self._project = project or QgsProject.instance()

    def names(self) -> list[str]:
        project_names = {
            layout.name()
            for layout in self._project.layoutManager().printLayouts()
            if isinstance(
                layout.itemById(self.MAP_ITEM_ID),
                QgsLayoutItemMap
            )
        }

        return sorted(project_names | self._template_files().keys())

    def _template_files(self) -> dict[str, Path]:
        directory = self.get_templates_dir()

        return {
            path.stem: path
            for path in directory.glob("*.qpt")
            if path.is_file()
        }

    def get_templates_dir(self) -> Path:
        config = DossiersConfigService().load()
        custom_dir = config.templates_dir.strip()

        if custom_dir:
            return Path(custom_dir)

        return self.DEFAULT_TEMPLATES_DIR

    def get(self, name: str) -> QgsPrintLayout:
        # Recherche dans le projet QGIS
        layout = self._project.layoutManager().layoutByName(name)

        if layout is not None:
            return layout

        # Recherche parmi les fichiers QPT
        template_path = self._template_files().get(name)

        if template_path is None:
            raise ValueError(f"Le gabarit '{name}' est introuvable.")

        # Lecture du fichier QPT
        document = QDomDocument()

        result = document.setContent(
            template_path.read_text(encoding="utf-8-sig")
        )

        ok = result[0] if isinstance(result, tuple) else bool(result)

        if not ok:
            raise ValueError(f"Le gabarit '{name}' est invalide.")

        # Création de la mise en page
        layout = QgsPrintLayout(self._project)
        layout.initializeDefaults()

        context = QgsReadWriteContext()
        context.setPathResolver(QgsPathResolver(str(template_path)))

        _, ok = layout.loadFromTemplate(document, context)

        if not ok:
            raise ValueError(f"Impossible de charger le gabarit '{name}'.")

        layout.setName(name)
        self.get_map(layout)

        return layout

    def get_map(
        self,
        layout: QgsPrintLayout,
    ) -> QgsLayoutItemMap:
        """Retourne la carte principale du gabarit.

        La carte doit avoir l'ID 'Carte'.

        Raises:
            ValueError: si aucune carte avec cet ID n'existe.
        """
        map_item = layout.itemById(self.MAP_ITEM_ID)

        if not isinstance(map_item, QgsLayoutItemMap):
            raise ValueError(
                f"La mise en page '{layout.name()}' doit contenir "
                f"une carte avec l'ID '{self.MAP_ITEM_ID}'."
            )

        return map_item
