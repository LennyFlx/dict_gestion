# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from pathlib import Path

from qgis.PyQt.QtCore import QSize, Qt, pyqtSignal
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import (
    QFileDialog,
    QGraphicsOpacityEffect,
    QGroupBox,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...services.dossier_config_service import DossiersConfigService


class XmlSelectorWidget(QWidget):
    """Widget permettant de sélectionner un fichier XML."""

    xml_selected = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)

        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self) -> None:
        group = QGroupBox("Fichier XML")

        layout = QHBoxLayout(group)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        self.line_edit = QLineEdit()
        self.line_edit.setPlaceholderText("Sélectionner un fichier XML...")

        self.button = QPushButton()
        self.button.setToolTip("Charger un fichier XML")
        self.button.setFixedSize(28, 28)
        self.button.setIconSize(QSize(22, 22))
        # TODO : a revoir
        icon_path = (
            Path(__file__).resolve().parent.parent.parent
            / "resources"
            / "icons"
            / "icon_folder.svg"
        )

        self.button.setIcon(QIcon(str(icon_path)))

        layout.addWidget(self.line_edit)
        layout.addWidget(self.button)

        self.reset_button = QPushButton(self)
        self.reset_button.setToolTip("Réinitialiser le dossier et décharger le XML")
        self.reset_button.setAccessibleName("Réinitialiser le dossier")
        self.reset_button.setFixedSize(32, 32)
        self.reset_button.setIconSize(QSize(22, 22))
        self.reset_button.setIcon(QIcon(str(icon_path.with_name("icon_clear.png"))))

        self.reset_button.setGraphicsEffect(QGraphicsOpacityEffect(self.reset_button))
        self.set_reset_available(False)

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(8)
        main_layout.addWidget(group, 1)
        reset_layout = QVBoxLayout()
        reset_layout.setContentsMargins(0, 8, 4, 0)
        reset_layout.addWidget(self.reset_button, 0, Qt.AlignmentFlag.AlignVCenter)
        main_layout.addLayout(reset_layout)

        self._setup_style()

    def set_reset_available(self, available):
        self.reset_button.setEnabled(available)
        self.reset_button.graphicsEffect().setOpacity(1.0 if available else 0.3)

    def _connect_signals(self) -> None:
        self.button.clicked.connect(self._select_file)

    def _select_file(self) -> None:
        config = DossiersConfigService().load()
        initial_dir = config.xml_import_dir or ""

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Sélectionner un fichier XML",
            initial_dir,
            "Fichiers XML (*.xml);;Tous les fichiers (*)",
        )

        if not file_path:
            return

        self.line_edit.setText(file_path)
        self.xml_selected.emit(file_path)

    def _setup_style(group) -> None:
        group.setStyleSheet("""
            QGroupBox {
                border: 1px solid #c8c8c8;
                border-radius: 8px;
                margin-top: 8px;
            }

            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
            }
        """)
