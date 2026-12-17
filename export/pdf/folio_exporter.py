# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory

from qgis.core import (
    QgsLayout,
    QgsLayoutExporter,
    QgsProject,
    QgsVectorLayer,
)

from ...services.logs_service import LogsService
from .pdf_merger import PdfMerger
from .pdf_options import PdfExportOptions

logger = logging.getLogger(__name__)


class FolioPdfExporter:
    """Exporte les folios un par un, puis les fusionne en PDF."""

    def __init__(
        self,
        layout: QgsLayout,
        coverage_layer: QgsVectorLayer,
        options: PdfExportOptions | None = None,
        pdf_merger: PdfMerger | None = None,
        logs_service: LogsService | None = None,
        no_teleservice: str = "inconnu",
    ) -> None:
        self._layout = layout
        self._coverage_layer = coverage_layer
        self._options = options or PdfExportOptions()
        self._pdf_merger = pdf_merger or PdfMerger()
        self._logs_service = logs_service or LogsService()
        self._no_teleservice = self._safe_name(no_teleservice)

        self._atlas = None
        self._exporter = None
        self._settings = None
        self._temp_dir = None
        self._output_path = None
        self._pdf_files = []
        self._total = 0
        self._hidden_layer_id = None
        self._was_visible = None
        self._atlas_started = False

    @staticmethod
    def _safe_name(value: str) -> str:
        return str(value).strip().replace("/", "-").replace("\\", "-").replace(" ", "-")

    def _log(
        self,
        message: str,
        callback: Callable[[str], None] | None = None,
    ) -> None:
        if callback:
            callback(message)

    def start(
        self,
        output_path: Path,
        log_callback: Callable[[str], None] | None = None,
    ) -> int:
        """Prépare l'export et retourne le nombre de folios."""

        if self._temp_dir is not None:
            raise RuntimeError("Une session d'export est déjà en cours.")

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        layer_tree = QgsProject.instance().layerTreeRoot().findLayer(self._coverage_layer.id())

        if layer_tree is None:
            raise RuntimeError(
                f"Impossible de trouver la couche '{self._coverage_layer.name()}' dans l'arbre."
            )

        self._hidden_layer_id = self._coverage_layer.id()
        self._was_visible = layer_tree.itemVisibilityChecked()
        self._output_path = output_path

        try:
            layer_tree.setItemVisibilityChecked(False)
            self._atlas = self._layout.atlas()

            if not self._atlas.enabled():
                raise RuntimeError("L'atlas n'est pas activé.")

            if self._atlas.coverageLayer() is None:
                raise RuntimeError("Aucune couche de couverture définie pour l'atlas.")

            if self._atlas.coverageLayer().id() != self._coverage_layer.id():
                raise RuntimeError(
                    "La couche de couverture de l'atlas ne correspond "
                    "pas à la couche transmise à l'exporteur."
                )

            self._temp_dir = TemporaryDirectory(prefix=f"dict_{self._no_teleservice}_plans_")

            self._exporter = QgsLayoutExporter(self._layout)
            self._settings = self._create_pdf_settings()
            self._pdf_files = []

            if not self._atlas.beginRender():
                raise RuntimeError("Impossible de démarrer le rendu de l'atlas.")

            self._atlas_started = True
            self._total = self._atlas.count()

            if self._total == 0:
                raise RuntimeError("L'atlas ne contient aucun folio.")

            self._log(
                f"Début de l'export : {self._total} folio(s).",
                log_callback,
            )

            return self._total

        except Exception:
            self.cancel()
            raise

    def export_folio(
        self,
        index: int,
        log_callback: Callable[[str], None] | None = None,
    ) -> Path:
        """Exporte le folio correspondant à l'index de l'atlas."""

        if not self._atlas_started or self._temp_dir is None:
            raise RuntimeError("La session d'export n'est pas démarrée.")

        if index < 0 or index >= self._total:
            raise IndexError(f"Index de folio invalide : {index}")

        folio_number = index + 1

        self._log(
            f"Export du folio {folio_number}/{self._total}...",
            log_callback,
        )

        if not self._atlas.seekTo(index):
            raise RuntimeError(f"Impossible d'accéder au folio {folio_number}.")

        output_file = Path(self._temp_dir.name) / f"folio_{folio_number:04d}.pdf"

        result = self._exporter.exportToPdf(
            str(output_file),
            self._settings,
        )

        if result != QgsLayoutExporter.ExportResult.Success:
            error_message = self._exporter.errorMessage()
            raise RuntimeError(
                f"Échec de l'export du folio {folio_number} : {result}, {error_message}"
            )

        self._pdf_files.append(output_file)

        return output_file

    def finish(
        self,
        log_callback: Callable[[str], None] | None = None,
    ) -> None:
        """Termine l'atlas, fusionne les pages et nettoie la session."""

        if not self._atlas_started:
            raise RuntimeError("La session d'export n'est pas démarrée.")

        try:
            self._atlas.endRender()
            self._atlas_started = False

            if len(self._pdf_files) != self._total:
                raise RuntimeError(
                    f"Export incomplet : {len(self._pdf_files)} folio(s) sur {self._total}."
                )

            self._pdf_merger.merge(
                input_files=self._pdf_files,
                output_file=self._output_path,
            )

        finally:
            self._cleanup()

    def cancel(self) -> None:
        """Interrompt la session et restaure l'état initial."""

        self._cleanup()

    def _cleanup(self) -> None:
        """Libère les ressources en tentant chaque étape de nettoyage."""
        atlas = self._atlas
        atlas_started = self._atlas_started
        hidden_layer_id = self._hidden_layer_id
        was_visible = self._was_visible
        temp_dir = self._temp_dir

        # Détacher les ressources pour rendre les appels suivants inoffensifs.
        self._atlas_started = False
        self._temp_dir = None
        self._atlas = None
        self._exporter = None
        self._settings = None
        self._pdf_files = []
        self._total = 0
        self._hidden_layer_id = None
        self._was_visible = None
        self._output_path = None

        errors = []

        if atlas_started and atlas is not None:
            try:
                atlas.endRender()
            except Exception as exc:
                logger.exception("Impossible de terminer le rendu de l'atlas.")
                errors.append(f"Fin du rendu de l'atlas : {exc}")

        if hidden_layer_id is not None and was_visible is not None:
            try:
                # Retrouver le nœud actuel plutôt que conserver une
                # référence susceptible d'avoir été supprimée.
                node = QgsProject.instance().layerTreeRoot().findLayer(hidden_layer_id)

                if node is not None:
                    node.setItemVisibilityChecked(was_visible)

            except Exception as exc:
                logger.exception("Impossible de restaurer la visibilité des folios.")
                errors.append(f"Restauration de la visibilité : {exc}")

        if temp_dir is not None:
            try:
                temp_dir.cleanup()
            except Exception as exc:
                logger.exception("Impossible de supprimer les PDF temporaires.")
                errors.append(f"Suppression des fichiers temporaires : {exc}")

        if errors:
            self._logs_service.warning("Nettoyage de l'export incomplet : " + " ; ".join(errors))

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
