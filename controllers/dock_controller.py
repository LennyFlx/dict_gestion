# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from datetime import date
from pathlib import Path

from hashlib import sha256

from qgis.PyQt import sip
from qgis.PyQt.QtCore import QObject, QTimer, QUrl
from qgis.PyQt.QtGui import QDesktopServices
from qgis.PyQt.QtWidgets import QMessageBox

from qgis.core import (
    QgsProject,
    QgsGeometry,
    QgsCoordinateReferenceSystem,
)

from ..context.project_variables import ProjectVariableService
from ..folios.map_tool import FolioMapTool
from ..folios.service import FolioService
from ..layout.layout_manager import LayoutManager
from ..mail.mail_dialog import MailDialog, MailInfos
from ..mail.template_variables import dossier_variables
from ..mapper.models.reponse import PlanJoint
from ..services.cerfa_prefill_service import CerfaPrefillService
from ..services.consultation_service import ConsultationService
from ..services.dossier_config_service import DossiersConfigService
from ..services.dossier_layer_service import DossierLayerService
from ..services.dossier_statistics_service import DossierStatisticsService
from ..services.dossier_save_service import DossierSaveService, dossier_attachment_paths
from ..services.emprise_service import EmpriseService
from ..services.logs_service import LogsService
from ..services.mail_config_service import MailConfigService
from ..services.network_config_service import NetworkConfigService
from ..services.output_dir_service import OutputDirectoryService
from ..services.plan_config_service import PlanConfigService
from ..services.receipt_document_service import generate_receipt
from ..ui.dock import DictDockWidget
from .plan_export_controller import PlanExportController
from ..export.stardt import (
    StarDTResponseService,
    StarDTConfig,
)

from ..folios.geometry import (
    fix_geometries,
    reproject_layer,
    buffer_layer,
)


class DockController(QObject):

    def __init__(
        self,
        dock: DictDockWidget,
        canvas,
        output_dir_service: OutputDirectoryService,
        consultation_service: ConsultationService,
        project_variable_service: ProjectVariableService,
        emprise_service: EmpriseService,
        layout_manager: LayoutManager,
        folio_service: FolioService,
        network_config_service: NetworkConfigService,
        logs_service: LogsService,
        dossier_save_service: DossierSaveService,
        dossier_layer_service: DossierLayerService,
        cerfa_service: CerfaPrefillService,
        parent=None,
    ):
        super().__init__(parent)

        self.dock = dock
        self.consultation_service = consultation_service
        self.project_variable_service = project_variable_service
        self.emprise_service = emprise_service
        self.layout_manager = layout_manager
        self.folio_service = folio_service
        self.network_config_service = network_config_service
        self.output_dir_service = output_dir_service
        self.output_directory = None
        self._stardt_path = None
        self._stardt_hash = None
        self.logs_service = logs_service
        self.dossier_save_service = dossier_save_service
        self.dossier_layer_service = dossier_layer_service
        self.cerfa_service = cerfa_service

        self.demande = None
        self.emprise_layer = None
        self.networks = []
        self.networks_config = None
        self.folio_layer = None

        self._plan_export = PlanExportController(
            layout_manager,
            logs_service,
            is_current=lambda demande: self.demande is demande,
            on_completed=self._on_export_completed,
            parent=self,
        )
        self._plan_export.busy_changed.connect(self._on_export_busy_changed)

        self.canvas = canvas
        self._folio_map_tool = None
        self._previous_map_tool = None
        self._receipt_needs_refresh = False

        self._plan_config = PlanConfigService().load()
        self._folios_manually_changed = False
        self._workflow_completed = {}
        self._connect_signals()
        self._update_workflow()
        self._statistics_timer = QTimer(self)
        self._statistics_timer.setSingleShot(True)
        self._statistics_timer.timeout.connect(self.refresh_statistics)

    def refresh_statistics(self):
        try:
            today, month = DossierStatisticsService.counts()
        except Exception as exc:
            self.dock.set_statistics(tooltip=f"Statistiques indisponibles : {exc}")
        else:
            self.dock.set_statistics(today, month)

    def _schedule_statistics_refresh(self, *args):
        self._statistics_timer.start(0)

    def _on_statistics_layers_removed(self, layer_ids):
        if DossiersConfigService().load().dossiers_layer_id in layer_ids:
            self._schedule_statistics_refresh()

    def _on_statistics_layers_added(self, layers):
        layer_id = DossiersConfigService().load().dossiers_layer_id
        if any(layer.id() == layer_id for layer in layers):
            self._schedule_statistics_refresh()

    def _update_workflow(self) -> None:
        plan_format = self.demande.vector_plan_format if self.demande is not None else None
        loaded = (
            self.demande is not None
            and self.output_directory is not None
            and self.folio_layer is not None
            and self.folio_layer.layer is not None
        )
        sans_reseau = (
            self.demande is not None
            and self.output_directory is not None
            and self.demande.reponse.concerne is False
        )
        formats = f"PDF + {plan_format}" if plan_format else "PDF"
        self.dock.workflow.export_button.setToolTip(f"Exporter les plans ({formats})")
        self.dock.workflow.set_progress(
            loaded,
            self._plan_export.busy,
            self._workflow_completed,
            mail_enabled=MailConfigService().load()["enabled"],
            sans_reseau=sans_reseau,
        )
        ready = self.demande is not None and not self._plan_export.busy
        self.dock.xml_selector.set_reset_available(ready)
        self.dock.layout_options.setEnabled(ready and not sans_reseau)

    def _invalidate_workflow(self, stage="plans") -> None:
        stages = ("plans", "receipt", "save", "mail")

        invalidated = stages[stages.index(stage):]

        for key in invalidated:
            self._workflow_completed[key] = False

        if "save" in invalidated:
            self._stardt_path = None
            self._stardt_hash = None

        self._update_workflow()

    def _complete_workflow(self, stage) -> None:
        self._workflow_completed[stage] = True
        self._update_workflow()

    def _connect_signals(self) -> None:
        self.dock.xml_selector.xml_selected.connect(self._on_xml_selected)
        self.dock.xml_selector.reset_button.clicked.connect(self._on_reset)
        self.dock.workflow.export_button.clicked.connect(self._on_export)
        self.dock.workflow.receipt_button.clicked.connect(self._on_receipt)
        self.dock.workflow.regenerate_receipt_action.triggered.connect(
            lambda: self._on_receipt(regenerate=True)
        )
        self.dock.workflow.save_button.clicked.connect(self._on_save)
        self.dock.workflow.send_button.clicked.connect(self._on_send)
        self.dock.workflow.add_folio_button.clicked.connect(self._on_add_folio)
        self.dock.workflow.remove_folio_button.clicked.connect(self._on_remove_folio)
        self.dock.layout_options.folios_combo.textActivated.connect(self._on_folio_layout_changed)
        self.dock.layout_options.overview_combo.textActivated.connect(self._on_overview_layout_changed)

        project = QgsProject.instance()
        project.aboutToBeCleared.connect(self._on_project_about_to_clear)
        project.layersWillBeRemoved.connect(self._on_layers_will_be_removed)
        project.layersRemoved.connect(self._on_statistics_layers_removed)
        project.layersAdded.connect(self._on_statistics_layers_added)
        project.readProject.connect(self._schedule_statistics_refresh)

    def _on_reset(self) -> None:
        """Revient à une session vide sans toucher aux fichiers exportés."""
        try:
            self._plan_export.stop()
            self._clear_current_demande()
            self.dock.xml_selector.line_edit.clear()
            self.dock.layout_options.set_layouts([], "", "")
            self.logs_service.clear()
        except Exception as exc:
            self.logs_service.error(f"Erreur pendant la réinitialisation : {exc}")

    def _on_xml_selected(self, file_path: str) -> None:

        if self._plan_export.busy:
            self.logs_service.warning(
                "Veuillez attendre la fin de l'export avant de charger un autre XML."
            )
            return

        self.logs_service.clear()

        try:
            self._clear_current_demande()

            _, demande = self.consultation_service.load(file_path)
            self.logs_service.success("Fichier XML chargé")

            self._load_plan_defaults()
            networks_config = self.network_config_service.load()
            layout = self.layout_manager.get(self._plan_config["layout"])

            output_directory = self.output_dir_service.create_demande_directory(
                no_teleservice=demande.no_teleservice,
                type_demande=demande.type_demande,
            )

            emprise_layer = self.emprise_service.create_and_add(demande.emprise)
            self.logs_service.success("Emprise des travaux créée")

            folio_layer = self.folio_service.generate(
                emprise=emprise_layer,
                networks_config=networks_config,
                layout=layout,
                print_scale=int(self._plan_config["scale"]),
                demande=demande,
            )

            self.project_variable_service.set_demande(demande)
            self.dock.informations.set_demande(demande)

            self.demande = demande
            self.emprise_layer = emprise_layer
            self.folio_layer = folio_layer
            self.networks_config = networks_config
            self.output_directory = output_directory
            self._update_workflow()

            if folio_layer is not None and folio_layer.layer is not None:
                self.logs_service.success("Folio(s) généré(s) avec succès")
            elif demande.reponse.concerne is False:
                self.logs_service.info(
                    "Aucun réseau concerné."
                )
            else:
                self.logs_service.warning("Aucun folio généré.")

        except Exception as exc:
            try:
                self._clear_current_demande()
            except Exception as cleanup_exc:
                self.logs_service.error(f"Erreur pendant le nettoyage du dossier : {cleanup_exc}")

            self.logs_service.error(f"Erreur lors du chargement : {exc}")

    def _load_plan_defaults(self) -> None:
        self._plan_config = PlanConfigService().load()
        names = self.layout_manager.names()
        for key, label in (("layout", "des folios"), ("overview", "du plan d'ensemble")):
            configured = self._plan_config[key]
            if names and configured not in names:
                self._plan_config[key] = names[0]
                self.logs_service.warning(
                    f"Gabarit {label} « {configured} » indisponible. "
                    f"« {names[0]} » est sélectionné pour cette demande."
                )
        self.dock.layout_options.set_layouts(
            names, self._plan_config["layout"], self._plan_config["overview"]
        )

    def _on_folio_layout_changed(self, name: str) -> None:
        previous = self._plan_config["layout"]
        if self.demande is None or name == previous or self._plan_export.busy:
            return

        combo = self.dock.layout_options.folios_combo
        layer = self.folio_layer.layer if self.folio_layer is not None else None
        if layer is not None and layer.isEditable():
            combo.setCurrentText(previous)
            self.logs_service.warning("Quittez le mode édition des folios pour changer de gabarit.")
            return

        if self._folios_manually_changed:
            answer = QMessageBox.question(
                self.dock,
                "Changer le gabarit des folios",
                "Les folios seront régénérés et les ajustements manuels seront perdus. Continuer ?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                combo.setCurrentText(previous)
                return

        self._stop_folio_tool()
        try:
            if self.emprise_layer is None:
                raise ValueError("L'emprise des travaux est indisponible.")
            folios = self.folio_service.generate(
                emprise=self.emprise_layer,
                networks_config=self.networks_config,
                layout=self.layout_manager.get(name),
                print_scale=int(self._plan_config["scale"]),
                demande=self.demande,
            )
        except Exception as exc:
            combo.setCurrentText(previous)
            self.logs_service.error(f"Impossible de changer le gabarit des folios : {exc}")
            return

        self.folio_layer = folios
        self._plan_config["layout"] = name
        self._folios_manually_changed = False
        self._invalidate_plans(f"Gabarit des folios sélectionné : {name}.")

    def _on_overview_layout_changed(self, name: str) -> None:
        if self.demande is None or name == self._plan_config["overview"] or self._plan_export.busy:
            return
        self._plan_config["overview"] = name
        self._invalidate_plans(f"Gabarit du plan d'ensemble sélectionné : {name}.")

    def _on_export(self) -> None:
        if self._plan_export.busy:
            self.logs_service.warning("Un export est déjà en cours.")
            return

        if self.output_directory is None:
            self.logs_service.warning("Aucun dossier de sortie disponible.")
            return

        if self.demande is None:
            self.logs_service.warning("Aucune demande chargée.")
            return

        self._stop_folio_tool()

        if self.folio_layer is None or self.folio_layer.layer is None:
            self.logs_service.warning("Aucun folio à exporter.")
            return

        if self.folio_layer.layer.isEditable():
            self.logs_service.warning("Quittez le mode édition de la couche Folios avant l'export.")
            return

        if self.folio_layer.layer.featureCount() == 0:
            self.logs_service.warning("Aucun folio à exporter. Ajoutez au moins un folio.")
            return
        if self.demande.vector_plan_format and self.emprise_layer is None:
            self.logs_service.warning("L'emprise est indisponible pour le complément vectoriel.")
            return

        self._receipt_needs_refresh = (
            self.output_directory / f"recepisse_{self.demande.no_teleservice}.pdf"
        ).is_file()
        self.demande.reponse.nb_pieces_jointes = None
        self._invalidate_workflow()
        self._plan_export.start(
            self.demande,
            self.folio_layer.layer,
            self.output_directory,
            self._plan_config["layout"],
            self._plan_config["overview"],
            self.networks_config,
            emprise=self.emprise_layer,
        )

    def _on_receipt(self, regenerate=False) -> None:
        if self._plan_export.busy:
            self.logs_service.warning(
                "Veuillez attendre la fin de l'export avant de générer le récépissé."
            )
            return

        if self.demande is None:
            self.logs_service.warning(
                "Aucune demande chargée. Veuillez sélectionner un fichier XML."
            )
            return

        if self.output_directory is None:
            self.logs_service.warning("Aucun dossier de sortie disponible.")
            return

        if self.demande.reponse.concerne is None:
            self.logs_service.warning("L'analyse des réseaux n'est pas terminée.")
            return
        if self.demande.reponse.concerne and not self._workflow_completed.get("plans"):
            self.logs_service.warning("Générez les plans avant le récépissé.")
            return

        output_path = self.output_directory / f"recepisse_{self.demande.no_teleservice}.pdf"
        exists = output_path.is_file()
        if exists and self._receipt_needs_refresh and not regenerate:
            choice = QMessageBox(self.dock)
            choice.setWindowTitle("Récépissé existant")
            choice.setText(
                "Les plans ont changé. Régénérer le récépissé remplacera le PDF existant."
            )
            open_button = choice.addButton(
                "Ouvrir le PDF existant", QMessageBox.ButtonRole.AcceptRole
            )
            regenerate_button = choice.addButton(
                "Régénérer le récépissé", QMessageBox.ButtonRole.DestructiveRole
            )
            choice.addButton(QMessageBox.StandardButton.Cancel)
            choice.exec()
            if choice.clickedButton() == regenerate_button:
                regenerate = True
            elif choice.clickedButton() != open_button:
                return
        elif exists and regenerate:
            answer = QMessageBox.question(
                self.dock,
                "Régénérer le récépissé",
                "Le nouveau PDF remplacera le récépissé existant. Continuer ?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return

        try:
            if not exists or regenerate:
                self.demande.reponse.validate_for_receipt()
                self._invalidate_workflow("receipt")
                generate_receipt(self.cerfa_service, self.demande, output_path)
                self._receipt_needs_refresh = False
                self._complete_workflow("receipt")
                self.logs_service.success(f"Récépissé généré.")
            elif not self._receipt_needs_refresh:
                self._complete_workflow("receipt")
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(output_path))):
                self.logs_service.warning(f"Impossible d’ouvrir le récépissé : {output_path}")
            elif exists and not regenerate:
                self.logs_service.info(f"Récépissé existant ouvert : {output_path}")
        except Exception as exc:
            self.logs_service.error(f"Erreur pendant la préparation du récépissé : {exc}")

    def _on_send(self) -> None:
        if not MailConfigService().load()["enabled"]:
            self.logs_service.warning("L'envoi d'emails est désactivé dans la configuration.")
            return
        if not self._workflow_completed.get("save"):
            self.logs_service.warning("Enregistrez le dossier avant de préparer le mail.")
            return
        if self._plan_export.busy:
            self.logs_service.warning("Attendez la fin de l'export avant l'envoi.")
            return
        if self.demande is None or self.output_directory is None:
            self.logs_service.warning("Chargez d'abord une demande.")
            return
        if self._receipt_needs_refresh:
            self.logs_service.warning(
                "Réexportez les plans et régénérez le récépissé avant l'envoi."
            )
            return
        try:
            receipt = self.output_directory / f"recepisse_{self.demande.no_teleservice}.pdf"
            if not receipt.is_file():
                self.logs_service.warning("Générez et vérifiez le récépissé avant l'envoi.")
                return
            # Vérification du fichier StaR-DT courant.
            if self._stardt_path is not None:
                if not self._stardt_path.is_file():
                    raise FileNotFoundError(
                        "Le fichier StaR-DT est introuvable. "
                        "Régénérez le récépissé et finalisez "
                        "de nouveau le dossier."
                    )

                if (
                        self._file_hash(self._stardt_path)
                        != self._stardt_hash
                ):
                    raise ValueError(
                        "Le fichier StaR-DT a été modifié "
                        "depuis la finalisation du dossier."
                    )

                if not self.demande.stardt_demande:
                    raise ValueError(
                        "Le fichier StaR-DT ne correspond plus "
                        "aux souhaits du déclarant."
                    )

            files = sorted([
                receipt,
                *dossier_attachment_paths(
                    self.output_directory,
                    receipt,
                    stardt_path=self._stardt_path,
                ),
            ])
            infos = MailInfos(
                destinataire=self.demande.dec_email or "",
                sujet=MailConfigService().load()["subject"],
                fichiers=[str(path) for path in files],
                sizes=[path.stat().st_size for path in files],
                variables=dossier_variables(self.demande),
            )
            dialog = MailDialog(infos, self.dock)
            if dialog.exec():
                self._complete_workflow("mail")
                self.logs_service.success("Email envoyé.")
        except Exception as exc:
            self.logs_service.error(f"Impossible de préparer le email : {exc}")

    def _get_stardt_area(self):
        """Construit la zone d'extraction StaR-DT."""

        if self.emprise_layer is None:
            raise ValueError(
                "L'emprise des travaux est indisponible."
            )

        if not self.emprise_layer.isValid():
            raise ValueError(
                "La couche d'emprise est invalide."
            )

        target_crs = QgsCoordinateReferenceSystem(
            "EPSG:2154"
        )

        extent_layer = fix_geometries(
            self.emprise_layer
        )

        if extent_layer.crs() != target_crs:
            extent_layer = reproject_layer(
                extent_layer,
                target_crs,
            )

        buffered_layer = buffer_layer(
            extent_layer,
            distance=5,
        )

        geometries = [
            feature.geometry()
            for feature in buffered_layer.getFeatures()
            if not feature.geometry().isEmpty()
        ]

        if not geometries:
            raise ValueError(
                "Impossible de construire la zone "
                "d'extraction StaR-DT."
            )

        area = QgsGeometry.unaryUnion(
            geometries
        )

        if area.isEmpty() or not area.isGeosValid():
            raise ValueError(
                "La zone d'extraction StaR-DT est invalide."
            )

        return area, target_crs

    def _prepare_stardt(self):
        """Prépare le StaR-DT avant la finalisation."""

        service = StarDTResponseService()

        # Retire un éventuel ancien export du dossier courant.
        backup = service.archive_previous_export(
            self.output_directory
        )

        if backup is not None:
            self.logs_service.info(
                "Ancien fichier StaR-DT archivé."
            )

        # Aucun souhait StaR-DT.
        if not self.demande.stardt_demande:
            return True

        try:
            # L'emprise n'est nécessaire que si
            # la fonctionnalité est activée.

            if StarDTConfig().is_enabled():
                area, area_crs = self._get_stardt_area()

            else:
                area = None
                area_crs = None

            result = service.prepare(
                demande=self.demande,
                area=area,
                area_crs=area_crs,
                output_directory=self.output_directory,
            )

        except Exception as exc:
            result = {
                "status": "error",
                "message": str(exc),
                "path": None,
            }

        status = result["status"]

        if status == "success":
            self._stardt_path = result["path"]

            self._stardt_hash = self._file_hash(
                self._stardt_path
            )

            self.logs_service.success(
                result["message"],
                file_path=self._stardt_path,
            )

            return True

        if status == "not_requested":
            return True

        # Aucun ouvrage extrait pour une déclaration
        # déjà identifiée comme ne concernant pas les réseaux.
        if (
                status == "empty"
                and self.demande.reponse.concerne is False
        ):
            self.logs_service.info(
                result["message"]
            )

            return True

        # Fonctionnalité désactivée, erreur d'export
        # ou extraction vide inattendue.

        self.logs_service.warning(
            result["message"]
        )

        dialog = QMessageBox(self.dock)

        dialog.setIcon(
            QMessageBox.Icon.Warning
        )

        dialog.setWindowTitle(
            "Export StaR-DT"
        )

        dialog.setText(
            "Le déclarant souhaite recevoir les données "
            "au format StaR-DT, mais aucun fichier "
            "n'a pu être généré."
        )

        dialog.setInformativeText(
            "Souhaitez-vous finaliser le dossier "
            "sans fichier StaR-DT ?"
        )

        dialog.setDetailedText(
            result["message"]
        )

        continue_button = dialog.addButton(
            "Poursuivre sans StaR-DT",
            QMessageBox.ButtonRole.AcceptRole,
        )

        cancel_button = dialog.addButton(
            QMessageBox.StandardButton.Cancel
        )

        dialog.setDefaultButton(cancel_button)

        dialog.exec()

        if dialog.clickedButton() != continue_button:
            self.logs_service.info(
                "Finalisation du dossier annulée."
            )

            return False

        self.logs_service.warning(
            "Finalisation du dossier sans StaR-DT "
            "confirmée par l'utilisateur."
        )

        return True

    def _on_save(self) -> None:
        if not self._workflow_completed.get("receipt"):
            self.logs_service.warning("Générez le récépissé avant de finaliser le dossier.")
            return
        if self._plan_export.busy:
            self.logs_service.warning(
                "Veuillez attendre la fin de l'export avant de finaliser le dossier."
            )
            return

        if self.demande is None or self.output_directory is None:
            self.logs_service.warning("Aucune déclaration chargée à finaliser.")
            return

        if self._receipt_needs_refresh:
            self.logs_service.warning(
                "Les folios ont été modifiés. Réexportez les plans "
                "et régénérez le récépissé avant l'enregistrement."
            )
            return

        self._invalidate_workflow("save")
        try:
            receipt_path = self.output_directory / f"recepisse_{self.demande.no_teleservice}.pdf"

            config = DossiersConfigService().load()

            if config.database_enabled:
                prepared = self.dossier_layer_service.prepare(
                    layer_id=config.dossiers_layer_id,
                    demande=self.demande,
                )

                layer, feature, updating, attributes = prepared

                if updating:
                    self.logs_service.info(
                        "Le dossier existe déjà dans la couche : "
                        "ses informations seront mises à jour."
                    )

        except Exception as exc:
            self.logs_service.error(f"Enregistrement impossible : {exc}")
            return

        try:
            if not receipt_path.is_file():
                raise FileNotFoundError(
                    "Le récépissé est introuvable."
                )

            # Préparation du complément StaR-DT.
            if not self._prepare_stardt():
                return

            # Finalisation du récépissé et des annexes.
            final_path, copied_annexes = (
                self.dossier_save_service.save(
                    receipt_path=receipt_path,
                    output_directory=self.output_directory,
                    annexes_dir=config.annexes_dir,
                    stardt_path=self._stardt_path,
                )
            )

        except Exception as exc:
            self._stardt_path = None
            self._stardt_hash = None

            self.logs_service.error(
                f"La finalisation des fichiers a échoué : {exc}"
            )

            return

        self.logs_service.success("Récépissé finalisé.", file_path=final_path)

        if config.annexes_dir.strip():
            self.logs_service.info(
                f"{len(copied_annexes)} annexe(s) copiée(s)."
            )
        else:
            self.logs_service.info("Aucun dossier d'annexes configuré.")

        if not config.database_enabled:
            self._complete_workflow("save")
            self.logs_service.success("Dossier finalisé sans enregistrement en base de données.")
            return

        try:
            self.dossier_layer_service.save(layer, feature, updating, attributes)

        except Exception as exc:
            self.logs_service.error(
                "Les fichiers sont finalisés, mais l'enregistrement "
                f"dans la couche a échoué : {exc}"
            )
            return

        self._complete_workflow("save")
        self.refresh_statistics()
        action = "mis à jour" if updating else "ajouté"
        self.logs_service.success(
            f"Dossier {action} dans la couche « {layer.name()} »."
        )

    def _on_export_completed(
        self,
        demande,
        folio_path: Path,
        pe_path: Path | None,
        pe_scale: float | None,
        vector_path: Path | None,
    ) -> None:
        if demande is None or self.demande is not demande:
            raise RuntimeError(
                "Les plans ne peuvent pas être associés : la demande d'origine n'est plus active."
            )

        reponse = demande.reponse
        date_edition = date.today()

        plans = [
            PlanJoint(
                reference=folio_path.stem,
                echelle=f"1 / {self._plan_config['scale']}",
                date_edition=date_edition,
                sensible=None,
                prof_regl_mini=None,
                materiau_reseau="",
            )
        ]

        if pe_path is not None and pe_scale is not None:
            plans.append(
                PlanJoint(
                    reference=pe_path.stem,
                    echelle=f"1 / {pe_scale:g}",
                    date_edition=date_edition,
                    sensible=None,
                    prof_regl_mini=None,
                    materiau_reseau="",
                )
            )

        if vector_path is not None:
            plans.append(PlanJoint(reference=vector_path.stem, date_edition=date_edition))

        reponse.plans = plans
        self._complete_workflow("plans")


    def _clear_current_demande(self) -> None:
        """Invalide le dossier courant et retire ses couches générées."""
        self._stop_folio_tool()
        self._receipt_needs_refresh = False

        self.demande = None
        self.emprise_layer = None
        self.folio_layer = None
        self._folios_manually_changed = False
        self.networks = []
        self.networks_config = None
        self.output_directory = None

        self._invalidate_workflow()
        self.dock.informations.clear()
        self.project_variable_service.clear_demande()

        project = QgsProject.instance()

        owned_layer_roles = (
            (
                EmpriseService.LAYER_ROLE_PROPERTY,
                EmpriseService.LAYER_ROLE,
            ),
            (
                FolioService.LAYER_ROLE_PROPERTY,
                FolioService.LAYER_ROLE,
            ),
        )

        layer_ids = [
            layer.id()
            for layer in project.mapLayers().values()
            if any(
                layer.customProperty(property_name, "") == role
                for property_name, role in owned_layer_roles
            )
        ]

        project.removeMapLayers(layer_ids)

    def _on_export_busy_changed(self, busy: bool) -> None:
        self.dock.xml_selector.setEnabled(not busy)
        self.dock.workflow.setEnabled(not busy)
        self._update_workflow()

    def _on_layers_will_be_removed(self, layer_ids) -> None:
        if (
            self.folio_layer is not None
            and self.folio_layer.layer is not None
            and self.folio_layer.layer.id() in layer_ids
        ):
            self.folio_layer = None
            self._invalidate_workflow()

        if self.emprise_layer is not None and self.emprise_layer.id() in layer_ids:
            self.emprise_layer = None

        tool = self._folio_map_tool

        if tool is not None and tool.layer_id in layer_ids:
            self._stop_folio_tool()
        self._plan_export.stop_for_layers(layer_ids)

    def _on_project_about_to_clear(self) -> None:
        self._stop_folio_tool()
        was_exporting = self._plan_export.busy
        self._plan_export.stop()

        self.demande = None
        self.emprise_layer = None
        self.folio_layer = None
        self._folios_manually_changed = False
        self.networks = []
        self.networks_config = None
        self.output_directory = None

        self._invalidate_workflow()
        self.dock.informations.clear()
        self.dock.xml_selector.line_edit.clear()
        self.dock.layout_options.set_layouts([], "", "")

        if was_exporting:
            self.logs_service.warning("Export interrompu : le projet va être fermé.")

    def dispose(self) -> None:
        """Libère les connexions et l'export avant destruction."""
        self._plan_export.stop()
        self._stop_folio_tool()

        project = QgsProject.instance()
        project.aboutToBeCleared.disconnect(self._on_project_about_to_clear)
        project.layersWillBeRemoved.disconnect(self._on_layers_will_be_removed)
        project.layersRemoved.disconnect(self._on_statistics_layers_removed)
        project.layersAdded.disconnect(self._on_statistics_layers_added)
        project.readProject.disconnect(self._schedule_statistics_refresh)
        self._statistics_timer.stop()

    def _on_add_folio(self) -> None:
        self._activate_folio_tool("add")

    def _on_remove_folio(self) -> None:
        self._activate_folio_tool("remove")

    def _activate_folio_tool(self, mode: str) -> None:
        if self._plan_export.busy:
            self.logs_service.warning("Attendez la fin de l'export des plans.")
            return

        if self.demande is None or self.folio_layer is None:
            self.logs_service.warning("Chargez d'abord une demande avec des folios.")
            return

        layer = self.folio_layer.layer

        if layer is None or QgsProject.instance().mapLayer(layer.id()) is None:
            self.logs_service.warning("La couche des folios est introuvable.")
            return

        current = self._folio_map_tool

        # Un deuxième clic sur le même bouton quitte ce mode.
        if current is not None and current.mode == mode and self.canvas.mapTool() is current:
            self._stop_folio_tool()
            return

        self._stop_folio_tool()

        try:
            tool = FolioMapTool(self.canvas, layer, mode)
        except Exception as exc:
            self.logs_service.error(str(exc))
            return

        self._previous_map_tool = self.canvas.mapTool()
        self._folio_map_tool = tool

        tool.changed.connect(self._on_folios_changed)
        tool.failed.connect(self.logs_service.warning)
        tool.finished.connect(self._stop_folio_tool)

        self.canvas.setMapTool(tool)

        action = "ajouter" if mode == "add" else "supprimer"
        self.logs_service.info(
            f"Cliquez sur la carte pour {action} un folio. Échap ou clic droit pour quitter."
        )

    def _stop_folio_tool(self) -> None:
        tool = self._folio_map_tool
        previous = self._previous_map_tool

        self._folio_map_tool = None
        self._previous_map_tool = None

        if tool is None:
            return

        if self.canvas.mapTool() is tool:
            self.canvas.unsetMapTool(tool)

            if previous is not None and not sip.isdeleted(previous):
                self.canvas.setMapTool(previous)

        tool.close()
        tool.deleteLater()

    def _on_folios_changed(self, message: str) -> None:
        self._folios_manually_changed = True
        self._invalidate_plans(message)

    def _invalidate_plans(self, message: str) -> None:
        if self.demande is None:
            return

        self.demande.reponse.plans.clear()
        self.demande.reponse.nb_pieces_jointes = None
        self._receipt_needs_refresh = True
        self._invalidate_workflow()

        self.logs_service.warning(
            f"{message} Réexportez les plans, puis régénérez "
            "le récépissé avant d'enregistrer le dossier."
        )

    @staticmethod
    def _file_hash(path):
        """Calcule l'empreinte SHA-256 d'un fichier."""

        digest = sha256()

        with Path(path).open("rb") as file:
            for chunk in iter(
                    lambda: file.read(65536),
                    b"",
            ):
                digest.update(chunk)

        return digest.hexdigest()
