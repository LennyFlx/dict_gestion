# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from qgis.core import (
    QgsLayoutItemMap,
    QgsPrintLayout,
    QgsProject,
)


class LayoutManager:
    """Gère les mises en page QGIS utilisées par le plugin."""

    MAP_ITEM_ID = "Carte"

    def __init__(
        self,
        project: QgsProject | None = None,
    ) -> None:
        self._project = project or QgsProject.instance()

    def names(self) -> list[str]:
        """Liste les gabarits d'impression disposant de la carte principale."""
        return sorted(
            layout.name()
            for layout in self._project.layoutManager().printLayouts()
            if isinstance(layout.itemById(self.MAP_ITEM_ID), QgsLayoutItemMap)
        )

    def get(self, name: str) -> QgsPrintLayout:
        """Retourne une mise en page du projet par son nom.

        Raises:
            ValueError: si aucune mise en page ne porte ce nom.
        """
        layout = self._project.layoutManager().layoutByName(name)

        if layout is None:
            raise ValueError(f"La mise en page '{name}' n'existe pas dans le projet QGIS.")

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
