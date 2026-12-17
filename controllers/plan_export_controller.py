# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from qgis.core import QgsProject, QgsVectorLayer
from qgis.PyQt.QtCore import QObject, QTimer, pyqtSignal

from ..export.pdf.folio_exporter import FolioPdfExporter
from ..export.pdf.plan_ensemble_exporter import PlanEnsemblePdfExporter
from ..export.vector_plan_exporter import export_vector_plan
from ..layout.atlas_manager import AtlasManager
from ..layout.layout_manager import LayoutManager
from ..mapper.models.demande import Demande
from ..services.logs_service import LogsService
from ..services.overview_network_mask import OverviewNetworkMask
from ..ui.config.model.network import NetworksConfig


@dataclass
class _ExportSession:
    demande: Demande
    layer_id: str
    folio_path: Path
    overview_layout: str
    networks_config: NetworksConfig | None
    emprise_id: str | None
    exporter: FolioPdfExporter | None = None
    total: int = 0
    index: int = 0


class PlanExportController(QObject):
    """Pilote les exports de plans sur le thread de QGIS."""

    busy_changed = pyqtSignal(bool)

    def __init__(
        self,
        layout_manager: LayoutManager,
        logs: LogsService,
        is_current: Callable[[Demande], bool],
        on_completed: Callable[[Demande, Path, Path | None, float | None, Path | None], None],
        parent: QObject | None = None,
    ):
        super().__init__(parent)
        self._layout_manager = layout_manager
        self._logs = logs
        self._is_current = is_current
        self._on_completed = on_completed
        self._session: _ExportSession | None = None
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._step)

    @property
    def busy(self) -> bool:
        return self._session is not None

    def start(
        self,
        demande: Demande,
        folios: QgsVectorLayer,
        output_directory: Path,
        folio_layout: str,
        overview_layout: str,
        networks_config: NetworksConfig | None,
        *,
        emprise: QgsVectorLayer | None = None,
    ) -> None:
        if self.busy:
            self._logs.warning("Un export est déjà en cours.")
            return

        no_teleservice = demande.no_teleservice
        session = _ExportSession(
            demande,
            folios.id(),
            output_directory / f"plans_{no_teleservice}.pdf",
            overview_layout,
            networks_config,
            emprise.id() if emprise is not None and demande.vector_plan_format else None,
        )
        self._session = session
        self.busy_changed.emit(True)
        try:
            if self._session is not session:
                return
            self._folios(session)
            demande.reponse.plans.clear()
            layout = self._layout_manager.get(folio_layout)
            AtlasManager().configure(layout=layout, coverage_layer=folios)
            if self._session is not session:
                return
            exporter = FolioPdfExporter(
                layout=layout,
                coverage_layer=folios,
                no_teleservice=no_teleservice,
                logs_service=self._logs,
            )
            session.exporter = exporter
            session.total = exporter.start(session.folio_path, log_callback=self._logs.info)
            if self._session is session:
                self._timer.start(0)
        except Exception as exc:
            if self._session is session:
                self.stop()
                self._logs.error(f"Erreur lors du lancement de l'export : {exc}")

    @staticmethod
    def _folios(session: _ExportSession) -> QgsVectorLayer:
        folios = QgsProject.instance().mapLayer(session.layer_id)
        if folios is None:
            raise RuntimeError("La couche de folios n'est plus dans le projet.")
        return folios

    def _step(self) -> None:
        session = self._session
        if session is None or session.exporter is None:
            return

        try:
            if not self._is_current(session.demande):
                raise RuntimeError("La demande courante a changé pendant l'export.")

            if session.index < session.total:
                session.exporter.export_folio(session.index, log_callback=self._logs.info)
                if self._session is session:
                    session.index += 1
                    self._timer.start(0)
                return

            session.exporter.finish(log_callback=self._logs.info)
            if self._session is session:
                self._complete(session)
        except Exception as exc:
            if self._session is session:
                self._logs.error(f"Erreur pendant l'export des plans : {exc}")
        finally:
            if self._session is session and not self._timer.isActive():
                self.stop()

    def _complete(self, session: _ExportSession) -> None:
        if not session.folio_path.is_file():
            raise RuntimeError(f"Le PDF des folios n'a pas été créé : {session.folio_path}")

        self._logs.success("PDF des folios créé.", file_path=session.folio_path)
        if self._session is not session:
            return
        overview_path, overview_scale = None, None
        folios = self._folios(session)
        if folios.featureCount() > 1:
            self._logs.info("Export du plan d'ensemble...")
            if self._session is not session:
                return
            try:
                overview_path, overview_scale = self._export_overview(session, folios)
            except Exception as exc:
                if self._session is session:
                    self._logs.warning(f"Le plan d'ensemble a échoué : {exc}")
            else:
                if self._session is session:
                    self._logs.success("Plan d'ensemble exporté.", file_path=overview_path)

        if self._session is not session:
            return
        vector_path = self._export_vector_supplement(session)
        if self._session is session:
            self._on_completed(
                session.demande, session.folio_path, overview_path, overview_scale, vector_path
            )

    def _export_vector_supplement(self, session: _ExportSession) -> Path | None:
        plan_format = session.demande.vector_plan_format
        if plan_format is None:
            return None
        if session.emprise_id is None or session.networks_config is None:
            raise RuntimeError("L'emprise ou la configuration des réseaux est indisponible.")
        emprise = QgsProject.instance().mapLayer(session.emprise_id)
        if not isinstance(emprise, QgsVectorLayer):
            raise RuntimeError("L'emprise de la demande n'est plus dans le projet.")

        self._logs.info(f"Export du complément {plan_format}...")
        result = export_vector_plan(
            plan_format,
            emprise,
            session.networks_config,
            session.folio_path.parent,
            session.demande.no_teleservice,
        )
        if result is None:
            network_kind = "réseau linéaire visible" if plan_format == "DXF" else "réseau visible"
            raise RuntimeError(
                f"Complément {plan_format} impossible. Aucun {network_kind} autour de l'emprise."
            )
        self._logs.success(f"Complément {plan_format} créé.")
        return result

    def _export_overview(
        self, session: _ExportSession, folios: QgsVectorLayer
    ) -> tuple[Path, float]:
        if not self._is_current(session.demande):
            raise RuntimeError("La demande d'origine n'est plus active.")
        if session.networks_config is None:
            raise RuntimeError("La configuration des réseaux est indisponible.")

        output_path = session.folio_path.with_name(f"pe_{session.demande.no_teleservice}.pdf")
        layout = self._layout_manager.get(session.overview_layout).clone()
        if layout is None:
            raise RuntimeError(f"Impossible de copier la mise en page {session.overview_layout}.")

        layout.atlas().setEnabled(False)
        self._layout_manager.get_map(layout).setAtlasDriven(False)

        mask = OverviewNetworkMask(
            QgsProject.instance(),
            folios,
            [
                layer_id
                for network in session.networks_config.networks
                for layer_id in network.layer_ids
            ],
        )
        try:
            mask.apply(layout)
            exporter = PlanEnsemblePdfExporter(layout=layout, folios_layer=folios)
            exporter.export(output_path)
            if exporter.scale is None:
                raise RuntimeError("L'échelle du plan d'ensemble est indisponible.")
            return output_path, exporter.scale
        finally:
            layout.deleteLater()
            mask.clear()

    def stop(self) -> None:
        """Arrête le timer et libère les ressources de la session."""
        self._timer.stop()
        session, self._session = self._session, None
        if session is None:
            return

        try:
            if session.exporter is not None:
                session.exporter.cancel()
        except Exception as exc:
            self._logs.error(f"Erreur pendant le nettoyage de l'export : {exc}")
        finally:
            self.busy_changed.emit(False)

    def stop_for_layers(self, layer_ids: Iterable[str]) -> None:
        session = self._session
        if session is not None and {session.layer_id, session.emprise_id}.intersection(layer_ids):
            self.stop()
            self._logs.warning("Export interrompu : une couche nécessaire va être retirée du projet.")
