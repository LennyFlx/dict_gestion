# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from qgis.core import Qgis, QgsProject, QgsProviderRegistry
from qgis.gui import QgsMapLayerComboBox
from qgis.PyQt.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...services.database_table_service import DatabaseTableService


class DatabaseConfigPage(QWidget):
    """Configuration facultative du stockage des dossiers."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        heading = QLabel("Base de données")
        heading.setStyleSheet("font-size: 14pt; font-weight: 600;")
        layout.addWidget(heading)
        description = QLabel(
            "Sans enregistrement en base, le dossier et ses fichiers sont finalisés normalement."
        )
        description.setWordWrap(True)
        layout.addWidget(description)
        layout.addSpacing(12)
        self.enabled_check = QCheckBox("Enregistrer les dossiers en base de données")
        layout.addWidget(self.enabled_check)
        self.destination_group = QGroupBox("Destination des dossiers")
        destination = QVBoxLayout(self.destination_group)
        destination.addWidget(QLabel("Couche des dossiers"))
        self.layer_combo = QgsMapLayerComboBox(self)
        self.layer_combo.setFilters(Qgis.LayerFilter.PolygonLayer)
        self.layer_combo.setAllowEmptyLayer(True, "Sélectionner une couche...")
        self.layer_combo.setLayer(None)
        destination.addWidget(self.layer_combo)
        self.enabled_check.toggled.connect(self.destination_group.setEnabled)
        self.destination_group.setEnabled(False)
        layout.addWidget(self.destination_group)

        self.creation_group = QGroupBox("Création de table")
        creation = QVBoxLayout(self.creation_group)
        create_button = QPushButton("Créer une table…")
        create_button.clicked.connect(self._create_table)
        creation.addWidget(create_button)
        self.enabled_check.toggled.connect(self.creation_group.setEnabled)
        self.creation_group.setEnabled(False)
        layout.addWidget(self.creation_group)
        layout.addStretch()

    def _create_table(self):
        dialog = CreateDossierTableDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.layer_combo.setLayer(dialog.created_layer)


class CreateDossierTableDialog(QDialog):
    """Crée une table PostGIS compatible à partir d'une connexion QGIS."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Créer une table de dossiers")
        self.setMinimumWidth(450)
        self.created_layer = None
        self.metadata = QgsProviderRegistry.instance().providerMetadata("postgres")
        layout = QVBoxLayout(self)
        description = QLabel(
            "Choisissez une connexion PostgreSQL enregistrée dans QGIS et un schéma existant. "
            "La table sera créée en MultiPolygon, EPSG:2154, puis ajoutée au projet. "
            "La création est immédiate, même si la configuration est ensuite annulée."
        )
        description.setWordWrap(True)
        layout.addWidget(description)
        layout.addSpacing(16)
        form = QFormLayout()
        self.connection_combo = QComboBox()
        self.schema_combo = QComboBox()
        self.table_edit = QLineEdit("dossiers_dict")
        form.addRow("Connexion PostgreSQL", self.connection_combo)
        form.addRow("Schéma", self.schema_combo)
        form.addRow("Nom de la table", self.table_edit)
        layout.addLayout(form)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Créer la table")
        self.buttons.accepted.connect(self._create)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.connection_combo.currentTextChanged.connect(self._load_schemas)
        try:
            self.connection_combo.addItems(sorted(self.metadata.connections()))
        except Exception as exc:
            self.status.setText(f"Impossible de charger les connexions : {exc}")
        if not self.connection_combo.count():
            self.status.setText("Ajoutez une connexion PostgreSQL dans l’explorateur QGIS.")
        self._load_schemas()

    def _load_schemas(self):
        self.schema_combo.clear()
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(False)
        name = self.connection_combo.currentText()
        if not name:
            return
        try:
            connection = self.metadata.createConnection(name)
            self.schema_combo.addItems(sorted(connection.schemas()))
            self.schema_combo.setCurrentText("public")
            self.status.clear()
            self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(
                self.schema_combo.count() > 0
            )
        except Exception as exc:
            self.status.setText(f"Impossible de lire les schémas : {exc}")

    def _create(self):
        try:
            connection = self.metadata.createConnection(self.connection_combo.currentText())
            layer = DatabaseTableService.create(
                connection, self.schema_combo.currentText(), self.table_edit.text().strip()
            )
        except Exception as exc:
            QMessageBox.warning(self, "Création impossible", str(exc))
            return
        QgsProject.instance().addMapLayer(layer)
        self.created_layer = layer
        self.accept()
