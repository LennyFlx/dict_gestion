# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from pathlib import Path

from qgis.core import (
    QgsLayout,
    QgsLayoutExporter,
    QgsLayoutItemMap,
    QgsRectangle,
    QgsVectorLayer,
)

from .pdf_options import PdfExportOptions


class PlanEnsemblePdfExporter:
    """Exporte le plan d'ensemble en PDF."""

    MAP_ITEM_ID = "Carte"

    def __init__(
        self,
        layout: QgsLayout,
        folios_layer: QgsVectorLayer,
        options: PdfExportOptions | None = None,
    ) -> None:
        self._layout = layout
        self._folios_layer = folios_layer
        self._options = options or PdfExportOptions()
        self.scale = None

    def export(self, output_path: Path) -> None:
        """Exporte le plan d'ensemble et restaure le cadrage initial."""
        output_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        map_item = self._get_map_item()
        folios_crs = self._folios_layer.crs()

        if not folios_crs.isValid():
            raise ValueError("Le CRS des folios est invalide.")

        previous_crs = map_item.crs()
        previous_extent = QgsRectangle(map_item.extent())

        try:
            map_item.setCrs(folios_crs)
            extent = self._build_extent(map_item)
            map_item.setExtent(extent)

            exporter = QgsLayoutExporter(self._layout)
            settings = self._create_pdf_settings()

            result = exporter.exportToPdf(
                str(output_path),
                settings,
            )

            if result != QgsLayoutExporter.ExportResult.Success:
                raise RuntimeError(f"Échec de l'export du plan d'ensemble : {result}")

        finally:
            map_item.setCrs(previous_crs)
            map_item.setExtent(previous_extent)
            map_item.refresh()

    def _get_map_item(self) -> QgsLayoutItemMap:

        item = self._layout.itemById(self.MAP_ITEM_ID)

        if item is None:
            raise RuntimeError(
                f"Impossible de trouver l'élément '{self.MAP_ITEM_ID}' dans le layout."
            )
        if not isinstance(item, QgsLayoutItemMap):
            raise RuntimeError(f"L'élément '{self.MAP_ITEM_ID}' n'est pas une carte.")
        return item

    def _build_extent(
        self,
        map_item: QgsLayoutItemMap,
    ) -> QgsRectangle:
        """Construit l'extent final du plan d'ensemble."""

        extent = self._folios_layer.extent()

        if extent.isEmpty():
            raise RuntimeError("Impossible de déterminer l'emprise des folios.")

        extent = self._add_margin(extent)

        required_scale = self._calculate_required_scale(
            extent=extent,
            map_item=map_item,
        )

        scale = self._get_standard_scale(required_scale)
        self.scale = scale

        return self._build_extent_for_scale(
            center=extent.center(),
            scale=scale,
            map_item=map_item,
        )

    def _build_extent_for_scale(
        self,
        center,
        scale: float,
        map_item: QgsLayoutItemMap,
    ) -> QgsRectangle:
        """Construit un extent centré à une échelle donnée."""

        map_width_mm = map_item.rect().width()
        map_height_mm = map_item.rect().height()

        width = scale * map_width_mm / 1000
        height = scale * map_height_mm / 1000

        return QgsRectangle(
            center.x() - width / 2,
            center.y() - height / 2,
            center.x() + width / 2,
            center.y() + height / 2,
        )

    def _configure_map(
        self,
        map_item: QgsLayoutItemMap,
    ) -> None:
        """Configure le cadrage et l'échelle du plan d'ensemble."""

        extent = self._folios_layer.extent()

        if extent.isEmpty():
            raise RuntimeError("Impossible de déterminer l'emprise des folios.")

        extent = self._add_margin(extent)

        required_scale = self._calculate_required_scale(
            extent=extent,
            map_item=map_item,
        )

        scale = self._get_standard_scale(required_scale)

        map_item.setCenter(extent.center())
        map_item.setScale(scale)

    @staticmethod
    def _calculate_required_scale(
        extent: QgsRectangle,
        map_item: QgsLayoutItemMap,
    ) -> float:
        """Calcule l'échelle minimale nécessaire pour contenir l'extent."""

        map_width_mm = map_item.rect().width()
        map_height_mm = map_item.rect().height()

        if map_width_mm <= 0 or map_height_mm <= 0:
            raise RuntimeError("Les dimensions de l'élément carte sont invalides.")

        scale_x = extent.width() * 1000 / map_width_mm

        scale_y = extent.height() * 1000 / map_height_mm

        return max(scale_x, scale_y)

    def _get_standard_scale(
        self,
        required_scale: float,
    ) -> float:
        """Retourne la première échelle standard suffisante."""

        for scale in self.STANDARD_SCALES:
            if scale >= required_scale:
                return scale

        return self.STANDARD_SCALES[-1]

    @staticmethod
    def _add_margin(
        extent: QgsRectangle,
        margin_ratio: float = 0.10,
    ) -> QgsRectangle:
        """Ajoute une marge autour de l'emprise."""

        margin_x = extent.width() * margin_ratio
        margin_y = extent.height() * margin_ratio

        return QgsRectangle(
            extent.xMinimum() - margin_x,
            extent.yMinimum() - margin_y,
            extent.xMaximum() + margin_x,
            extent.yMaximum() + margin_y,
        )

    @staticmethod
    def _fit_extent_to_map(
        extent: QgsRectangle,
        map_item: QgsLayoutItemMap,
    ) -> QgsRectangle:
        """
        Adapte l'emprise au ratio largeur/hauteur de la carte.

        Cela évite d'avoir une marge différente suivant les axes
        lorsque QGIS ajuste l'affichage de l'extent au cadre.
        """

        map_width = map_item.rect().width()
        map_height = map_item.rect().height()

        if map_width <= 0 or map_height <= 0:
            raise RuntimeError("Les dimensions de l'élément carte sont invalides.")

        extent_width = extent.width()
        extent_height = extent.height()

        if extent_width <= 0 or extent_height <= 0:
            raise RuntimeError("L'emprise des folios est invalide.")

        map_ratio = map_width / map_height
        extent_ratio = extent_width / extent_height

        if extent_ratio > map_ratio:
            target_height = extent_width / map_ratio
            delta = (target_height - extent_height) / 2

            return QgsRectangle(
                extent.xMinimum(),
                extent.yMinimum() - delta,
                extent.xMaximum(),
                extent.yMaximum() + delta,
            )

        # L'emprise est trop haute :
        # on augmente la largeur.
        target_width = extent_height * map_ratio
        delta = (target_width - extent_width) / 2

        return QgsRectangle(
            extent.xMinimum() - delta,
            extent.yMinimum(),
            extent.xMaximum() + delta,
            extent.yMaximum(),
        )

    def _create_pdf_settings(
        self,
    ) -> QgsLayoutExporter.PdfExportSettings:
        settings = QgsLayoutExporter.PdfExportSettings()

        settings.dpi = self._options.dpi
        settings.simplifyGeometries = self._options.simplify_geometries
        settings.exportMetadata = self._options.include_metadata
        settings.forceVectorOutput = self._options.force_vector_output
        settings.textRenderFormat = self._options.text_render_format

        settings.writeGeoPdf = self._options.write_geo_pdf
        settings.appendGeoreference = self._options.append_georeference
        settings.includeGeoPdfFeatures = self._options.include_geo_pdf_features
        settings.useIso32000ExtensionFormatGeoreferencing = (
            self._options.use_iso32000_georeferencing
        )

        return settings

    STANDARD_SCALES = (
        100,
        125,
        150,
        200,
        250,
        300,
        400,
        500,
        750,
        1_000,
        1_250,
        1_500,
        2_000,
        2_500,
        3_000,
        4_000,
        5_000,
        7_500,
        10_000,
        15_000,
        20_000,
        25_000,
        50_000,
    )
