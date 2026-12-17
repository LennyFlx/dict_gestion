# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from pathlib import Path

from qgis.PyQt.QtCore import QSize
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import (
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...services.style_config_service import StyleConfigService


class StylesConfigPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.service = StyleConfigService()
        self.path_edits = {}

        layout = QVBoxLayout(self)
        heading = QLabel("Styles")
        heading.setStyleSheet("font-size: 14pt; font-weight: 600;")
        layout.addWidget(heading)
        description = QLabel(
            "Choisissez un fichier QML pour chaque couche. Un champ vide utilise le style par défaut. "
            "Les styles s’appliquent à la prochaine génération des couches."
        )
        description.setWordWrap(True)
        layout.addWidget(description)
        layout.addSpacing(12)

        form = QFormLayout()
        folder_icon = QIcon(
            str(Path(__file__).resolve().parents[2] / "resources" / "icons" / "icon_folder.svg")
        )
        for role, label in self.service.LAYERS.items():
            path_edit = QLineEdit()
            self.path_edits[role] = path_edit
            browse_button = QPushButton()
            browse_button.setObjectName("styleBrowseButton")
            browse_button.setIcon(folder_icon)
            browse_button.setIconSize(QSize(22, 22))
            browse_button.setToolTip("Choisir un fichier QML")
            browse_button.setAccessibleName(f"Choisir le style QML — {label}")
            browse_button.clicked.connect(
                lambda checked=False, layer_role=role: self.browse_qml(layer_role)
            )
            row = QHBoxLayout()
            row.addWidget(path_edit)
            row.addWidget(browse_button)
            form.addRow(label, row)
        layout.addLayout(form)
        layout.addStretch()
        self.load()

    def load(self):
        for role, path_edit in self.path_edits.items():
            path_edit.setText(self.service.path(role))

    def browse_qml(self, role):
        path_edit = self.path_edits[role]
        path, _ = QFileDialog.getOpenFileName(
            self,
            f"Choisir le style QML — {self.service.LAYERS[role]}",
            path_edit.text().strip(),
            "Styles QGIS (*.qml)",
        )
        if path:
            path_edit.setText(path)

    def save(self):
        paths = {role: path_edit.text().strip() for role, path_edit in self.path_edits.items()}
        try:
            self.service.save(paths)
        except ValueError as exc:
            QMessageBox.warning(self, "Style QML invalide", str(exc))
            return False
        return True

    def reset(self):
        self.service.reset()
        self.load()
