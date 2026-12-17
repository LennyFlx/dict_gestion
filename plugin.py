# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

import logging
import os
from pathlib import Path

from qgis.PyQt.QtCore import Qt, QSize
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import (
    QAction,
    QMessageBox,
    QToolButton,
    QMenu,
)

from .context.project_variables import ProjectVariableService
from .controllers.dock_controller import DockController
from .folios.service import FolioService
from .layout.layout_manager import LayoutManager
from .services.cerfa_prefill_service import CerfaPrefillService
from .services.consultation_service import ConsultationService
from .services.dossier_config_service import DossiersConfigService
from .services.dossier_layer_service import DossierLayerService
from .services.dossier_save_service import DossierSaveService
from .services.emprise_service import EmpriseService
from .services.logs_service import LogsService
from .services.network_config_service import NetworkConfigService
from .services.output_dir_service import OutputDirectoryService
from .ui.config.config_dialog import ConfigDialog
from .ui.dock import DictDockWidget
from .ui.logs_dock import LogsDockWidget

logger = logging.getLogger(__name__)


class DictGestionPlugin:
    """Point d’entrée du plugin DICT Gestion."""

    def __init__(self, iface):
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)

        self.actions = []

        self.toolbar = self.iface.addToolBar("DICT Gestion")
        self.toolbar.setObjectName("DICT")

        self.res_intersections = []
        self.dock_widget = None
        self.dock_controller = None
        self.logs_dock = None
        self._config_dialog = None

        # Services
        self.consultation_service = None
        self.project_variable_service = None
        self.emprise_service = None
        self.folio_service = None
        self.network_config_service = None
        self.logs_service = LogsService()
        self._services_created = False
        self.cerfa_service = None
        self.dossier_save_service = None
        self.dossier_layer_service = None
        self.layout_manager = None

    def add_action(
        self,
        icon_path,
        text,
        callback,
        enabled_flag=True,
        add_to_menu=True,
        add_to_toolbar=True,
        status_tip=None,
        whats_this=None,
        parent=None,
    ):
        icon = QIcon(icon_path)
        action = QAction(icon, text, parent)
        action.triggered.connect(callback)
        action.setEnabled(enabled_flag)

        if status_tip is not None:
            action.setStatusTip(status_tip)

        if whats_this is not None:
            action.setWhatsThis(whats_this)

        if add_to_toolbar:
            self.toolbar.addAction(action)

        self.actions.append(action)

        return action

    def initGui(self):
        icon_dir = (
                Path(__file__).resolve().parent
                / "resources"
                / "icons"
        )

        action_main = self.add_action(
            str(icon_dir / "icon.svg"),
            text="DICT Gestion",
            callback=self.run,
            add_to_toolbar=False,
            parent=self.iface.mainWindow(),
        )

        action_logs = self.add_action(
            str(icon_dir / "icon_logs.png"),
            text="Journal des actions",
            callback=self._show_logs,
            add_to_toolbar=False,
            parent=self.iface.mainWindow(),
        )

        action_config = self.add_action(
            str(icon_dir / "icon_config.png"),
            text="Configuration",
            callback=self.run_config,
            add_to_toolbar=False,
            parent=self.iface.mainWindow(),
        )

        # Bouton principal
        button = QToolButton(self.toolbar)
        button.setDefaultAction(action_main)

        button.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonIconOnly
        )

        button.setPopupMode(
            QToolButton.ToolButtonPopupMode.MenuButtonPopup
        )

        button.setAutoRaise(True)

        # Dimensions du logo et du bouton
        button.setIconSize(QSize(72, 26))
        button.setMinimumWidth(100)

        # Menu déroulant
        menu = QMenu(button)

        menu.addAction(action_main)
        menu.addAction(action_logs)
        menu.addSeparator()
        menu.addAction(action_config)

        button.setMenu(menu)

        self.toolbar.addWidget(button)

        self.toolbar.setIconSize(QSize(72, 26))

        button.setIconSize(QSize(72, 26))
        button.setMinimumWidth(100)

    def unload(self):
        """Arrête les traitements et libère les objets du plugin."""
        if self.dock_controller is not None:
            try:
                self.dock_controller.dispose()
            except Exception:
                logger.exception("Erreur pendant l'arrêt du contrôleur DICT.")
            finally:
                self.dock_controller.deleteLater()
                self.dock_controller = None

        if self.dock_widget is not None:
            self.dock_widget.hide()
            self.iface.removeDockWidget(self.dock_widget)
            self.dock_widget.deleteLater()
            self.dock_widget = None

        if self.logs_dock is not None:
            self.logs_dock.hide()
            self.iface.removeDockWidget(self.logs_dock)
            self.logs_dock.deleteLater()
            self.logs_dock = None

        if self._config_dialog is not None:
            self._config_dialog.reject()
            self._config_dialog.deleteLater()
            self._config_dialog = None

        for action in self.actions:
            self.iface.removePluginMenu("&DICT", action)
            self.iface.removeToolBarIcon(action)
            action.deleteLater()

        self.actions.clear()

        if self.toolbar is not None:
            toolbar = self.toolbar
            self.toolbar = None

            toolbar.hide()
            self.iface.mainWindow().removeToolBar(toolbar)
            toolbar.setParent(None)
            toolbar.deleteLater()

        if self.logs_service is not None:
            self.logs_service.deleteLater()
            self.logs_service = None

        self.consultation_service = None
        self.project_variable_service = None
        self.emprise_service = None
        self.folio_service = None
        self.network_config_service = None
        self.layout_manager = None
        self.cerfa_service = None
        self.dossier_layer_service = None

        self.dossier_save_service = None
        self._services_created = False

    def _create_services(self) -> None:
        """Construit les services applicatifs une seule fois."""
        if self._services_created:
            return

        self.network_config_service = NetworkConfigService()
        self.consultation_service = ConsultationService()
        self.project_variable_service = ProjectVariableService()
        self.emprise_service = EmpriseService(self.iface)
        self.folio_service = FolioService(self.network_config_service)
        self.layout_manager = LayoutManager()
        self.cerfa_service = CerfaPrefillService()
        self.dossier_layer_service = DossierLayerService()
        self.dossier_save_service = DossierSaveService()

        self._services_created = True

    def _create_dock(self) -> None:
        """Construit le dock et son contrôleur avant de les publier."""
        dossiers_config = DossiersConfigService().load()
        output_dir = dossiers_config.export_dir.strip()

        if not output_dir:
            raise ValueError(
                "Le répertoire d'exportation n'est pas configuré. "
                "Renseignez-le dans la configuration DICT."
            )

        output_dir_service = OutputDirectoryService(output_dir)

        dock = DictDockWidget(self.iface.mainWindow())
        controller = None

        try:
            controller = DockController(
                dock=dock,
                canvas=self.iface.mapCanvas(),
                output_dir_service=output_dir_service,
                consultation_service=self.consultation_service,
                project_variable_service=self.project_variable_service,
                emprise_service=self.emprise_service,
                layout_manager=self.layout_manager,
                folio_service=self.folio_service,
                network_config_service=self.network_config_service,
                logs_service=self.logs_service,
                cerfa_service=self.cerfa_service,
                dossier_save_service=self.dossier_save_service,
                dossier_layer_service=self.dossier_layer_service,
                parent=dock,
            )

            self.iface.addDockWidget(
                Qt.DockWidgetArea.RightDockWidgetArea,
                dock,
            )

        except Exception:
            try:
                if controller is not None:
                    controller.dispose()
            finally:
                self.iface.removeDockWidget(dock)
                dock.deleteLater()

            raise

        self.dock_widget = dock
        self.dock_controller = controller

    def _create_journal_dock(self) -> None:
        dock = LogsDockWidget(self.iface.mainWindow())

        try:
            dock.connect_service(self.logs_service)

            self.iface.addDockWidget(
                Qt.DockWidgetArea.RightDockWidgetArea,
                dock,
            )
        except Exception:
            self.iface.removeDockWidget(dock)
            dock.deleteLater()
            raise

        self.logs_dock = dock

    def _show_logs(self):
        if self.logs_dock is None:
            self._create_journal_dock()

        self.logs_dock.show()
        self.logs_dock.raise_()

    def run_config(self):
        if not hasattr(self, "_config_dialog") or self._config_dialog is None:
            self._config_dialog = ConfigDialog(parent=self.iface.mainWindow())

            self._config_dialog.mail_config_changed.connect(
                lambda: (
                    self.dock_controller._update_workflow()
                    if self.dock_controller is not None
                    else None
                )
            )

            self._config_dialog.dossiers_config_changed.connect(
                lambda: self.dock_controller.refresh_statistics()
                if self.dock_controller is not None else None
            )

        self._config_dialog.show()
        self._config_dialog.raise_()
        self._config_dialog.activateWindow()

    def run(self):
        if self.dock_widget is None:
            try:
                self._create_services()
                self._create_dock()
            except Exception as exc:
                QMessageBox.warning(
                    self.iface.mainWindow(),
                    "Ouverture de DICT Gestion impossible",
                    str(exc),
                )
                return

        self.dock_controller.refresh_statistics()
        self.dock_widget.show()
        self.dock_widget.raise_()

        try:
            self._show_logs()
            window = self.iface.mainWindow()
            area = window.dockWidgetArea(self.dock_widget)
            if area == Qt.DockWidgetArea.NoDockWidgetArea:
                area = Qt.DockWidgetArea.RightDockWidgetArea
                window.addDockWidget(area, self.dock_widget)
            self.dock_widget.setFloating(False)
            self.logs_dock.setFloating(False)
            window.addDockWidget(area, self.logs_dock)
            window.splitDockWidget(
                self.dock_widget,
                self.logs_dock,
                Qt.Orientation.Vertical,
            )
            self.logs_dock.show()
            self.dock_widget.show()
        except Exception as exc:
            QMessageBox.warning(
                self.iface.mainWindow(),
                "Ouverture du journal impossible",
                str(exc),
            )
