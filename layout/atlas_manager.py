# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from qgis.core import (
    QgsLayoutItemMap,
    QgsPrintLayout,
    QgsVectorLayer,
)


class AtlasManager:
    """Configure l'atlas d'une mise en page QGIS."""

    MAP_ITEM_ID = "Carte"

    def configure(
        self,
        layout: QgsPrintLayout,
        coverage_layer: QgsVectorLayer,
    ) -> None:
        """Configure l'atlas avec la couche de couverture fournie."""

        if not coverage_layer.isValid():
            raise ValueError(f"La couche '{coverage_layer.name()}' est invalide.")

        atlas = layout.atlas()

        # Réinitialiser la configuration précédente
        atlas.setEnabled(False)

        map_item = layout.itemById(self.MAP_ITEM_ID)

        if not isinstance(map_item, QgsLayoutItemMap):
            raise ValueError(
                f"La mise en page '{layout.name()}' doit contenir "
                f"une carte avec l'ID '{self.MAP_ITEM_ID}'."
            )

        coverage_crs = coverage_layer.crs()

        if not coverage_crs.isValid():
            raise ValueError("Le CRS de la couche de couverture est invalide.")

        map_item.setCrs(coverage_crs)

        map_item.setAtlasDriven(False)

        # Nouvelle configuration
        atlas.setCoverageLayer(coverage_layer)
        atlas.setSortFeatures(True)
        atlas.setSortExpression('"numero"')
        atlas.setSortAscending(True)

        atlas.setFilenameExpression("@dict_map_filename || '-' || @atlas_featurenumber")

        atlas.setHideCoverage(True)

        atlas.updateFeatures()
        map_item.refreshDataDefinedProperty()
        map_item.refresh()
        layout.refresh()
        atlas.setEnabled(True)

        map_item.setAtlasDriven(True)
        map_item.setAtlasMargin(0)

        layout.refresh()
