# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from pathlib import Path

from qgis.PyQt import uic
from qgis.PyQt.QtCore import QSize, pyqtSignal, Qt
from qgis.PyQt.QtGui import QIcon, QPixmap
from qgis.PyQt.QtWidgets import QComboBox, QDialog, QFormLayout, QGroupBox

from ...layout.layout_manager import LayoutManager
from ...services.config_service import ConfigService
from ...services.dossier_config_service import DossiersConfigService
from ...services.network_config_service import NetworkConfigService
from ...services.plan_config_service import PlanConfigService
from ...ui.config.config_controller import ConfigController
from .database_config_page import DatabaseConfigPage
from .mail_config_page import MailConfigPage
from .styles_config_page import StylesConfigPage
from .stardt_config_page import StarDTConfigPage
from .about_page import AboutPage


class ConfigDialog(QDialog):
    """Fenêtre de configuration du plugin DICT."""

    mail_config_changed = pyqtSignal()
    dossiers_config_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self._setup_ui()

        logo_path = (
                Path(__file__).resolve().parents[2]
                / "resources"
                / "images"
                / "logo.svg"
        )

        logo_size = 72

        self.logoLabel.setFixedSize(logo_size, logo_size)

        self.logoLabel.setPixmap(
            QPixmap(str(logo_path)).scaled(
                logo_size,
                logo_size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

        self.logoLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._load_stylesheet()
        self._setup_plan_config()
        self.mail_page = MailConfigPage(self)
        self.navigationList.addItem("Email")
        self.pages.addWidget(self.mail_page)
        self.styles_page = StylesConfigPage(self)
        self.navigationList.addItem("Styles")
        self.pages.addWidget(self.styles_page)
        self.rejected.connect(self.styles_page.load)
        self.stardt_page = StarDTConfigPage(self)

        self.navigationList.addItem("StaR-DT (Beta)")
        self.pages.addWidget(self.stardt_page)

        self.rejected.connect(self.stardt_page.load)

        self.config_service = ConfigService()
        self.dossiers_config_service = DossiersConfigService()
        self.network_config_service = NetworkConfigService()

        self.config_controller = ConfigController(
            self,
            self.config_service,
            self.dossiers_config_service,
            self.network_config_service,
        )

        self.config_controller.load()
        self.config_controller.load_dossiers()
        self.config_controller.connect_dossiers_buttons()
        self.config_controller.populate_network_types()

        self._connect_signals()

        self.saveButton.clicked.connect(self.on_save)

        self.applyButton.clicked.connect(self.on_apply)

        self.resetButton.clicked.connect(self.on_reset)

        self.typeReseauAddLayout.setStretch(0, 3)
        self.typeReseauAddLayout.setStretch(1, 1)

    def on_save(self):
        if self.on_apply():
            self.accept()

    def on_apply(self):
        if not self.styles_page.save():
            self.navigationList.setCurrentRow(
                self.pages.indexOf(self.styles_page)
            )
            return False

        if not self.stardt_page.save():
            self.navigationList.setCurrentRow(
                self.pages.indexOf(self.stardt_page)
            )
            return False

        self.config_controller.save()
        self.config_controller.save_dossiers()
        self.dossiers_config_changed.emit()
        self.mail_page.save()
        self.mail_config_changed.emit()
        self._save_plan_config()

        return True

    def on_reset(self):
        self.stardt_page.reset()
        self.styles_page.reset()
        self.config_controller.reset()
        self.dossiers_config_changed.emit()
        self.mail_page.reset()
        self.mail_config_changed.emit()
        self.plan_config_service.reset()
        values = self.plan_config_service.load()
        for key, combo in self.plan_combos.items():
            combo.setCurrentText(values[key])
        self.folio_scale_combo.setCurrentIndex(self.folio_scale_combo.findData(values["scale"]))

    def _save_plan_config(self):
        values = {key: combo.currentText() for key, combo in self.plan_combos.items()}
        values["scale"] = self.folio_scale_combo.currentData()
        self.plan_config_service.save(values)

    def _setup_plan_config(self):
        self.plan_config_service = PlanConfigService()
        values = self.plan_config_service.load()
        names = LayoutManager().names()
        group = QGroupBox("Gabarits par défaut")
        form = QFormLayout(group)
        self.plan_combos = {}
        for key, label in (("layout", "Plans des folios"), ("overview", "Plan d’ensemble")):
            combo = QComboBox()
            combo.setEditable(True)
            combo.addItems(
                sorted(set(names + [values[key], self.plan_config_service.DEFAULTS[key]]))
            )
            combo.setCurrentText(values[key])
            combo.setToolTip(
                "Nom de la mise en page QGIS. La carte principale doit avoir pour ID : Carte."
            )
            self.plan_combos[key] = combo
            form.addRow(label, combo)
        self.folio_scale_combo = QComboBox()
        for scale in self.plan_config_service.SCALES:
            self.folio_scale_combo.addItem(f"1 / {scale}", str(scale))
        self.folio_scale_combo.setCurrentIndex(self.folio_scale_combo.findData(values["scale"]))
        scale_group = QGroupBox("Échelle des folios")
        scale_form = QFormLayout(scale_group)
        scale_form.addRow("Échelle", self.folio_scale_combo)
        self.plansLayout.insertWidget(2, group)
        self.plansLayout.insertWidget(3, scale_group)
        self.plansPlaceholder.setText(
            "Ces gabarits et cette échelle sont appliqués au chargement d'une demande."
        )

    def _load_stylesheet(self) -> None:
        """Charge le style de la fenêtre."""

        qss_path = Path(__file__).resolve().parent / "config_dialog.qss"

        if not qss_path.is_file():
            raise FileNotFoundError(f"Fichier QSS introuvable : {qss_path}")

        icons_dir = Path(__file__).resolve().parents[2] / "resources" / "icons"
        stylesheet = qss_path.read_text(encoding="utf-8").replace(
            "@ICONS_DIR@", icons_dir.as_posix()
        )
        self.setStyleSheet(stylesheet)

    def _setup_ui(self) -> None:
        """Charge et initialise l'interface graphique."""

        ui_path = Path(__file__).resolve().parent / "config_dialog.ui"

        if not ui_path.is_file():
            raise FileNotFoundError(f"Fichier UI introuvable : {ui_path}")

        uic.loadUi(str(ui_path), self)
        # Page À propos
        self.about_page = AboutPage(self)
        self.generalLayout.addWidget(self.about_page)

        self.database_page = DatabaseConfigPage(self)
        database_index = self.pages.indexOf(self.pageDossiers) + 1
        self.pages.insertWidget(database_index, self.database_page)
        self.navigationList.insertItem(database_index, "Base de données")
        self.dossiersLayerCombo = self.database_page.layer_combo
        self.databaseEnabledCheck = self.database_page.enabled_check
        folder_icon = QIcon(
            str(Path(__file__).resolve().parents[2] / "resources" / "icons" / "icon_folder.svg")
        )
        for button in (
            self.xmlImportBrowseButton,
            self.exportDirBrowseButton,
            self.templatesBrowseButton,
            self.annexesBrowseButton,
        ):
            button.setText("")
            button.setIcon(folder_icon)
            button.setIconSize(QSize(22, 22))
            button.setToolTip("Choisir un dossier")
            button.setAccessibleName("Parcourir les dossiers")

        self.resize(860, 600)
        self.setWindowTitle("Configuration de DICT Gestion")
        self.setMinimumSize(760, 520)

        self.navigationList.setCurrentRow(0)
        self.pages.setCurrentIndex(0)

    def _connect_signals(self) -> None:
        """Connecte les signaux des widgets."""

        self.navigationList.currentRowChanged.connect(self.pages.setCurrentIndex)

        self.cancelButton.clicked.connect(self.reject)
