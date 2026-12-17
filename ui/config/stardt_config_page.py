# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from copy import deepcopy
from uuid import uuid4

from qgis.core import QgsProject
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
    QAbstractItemView,
)

from .stardt_mapping_dialog import MappingDialog

from ...export.stardt import Catalog, StarDTConfig


class NetworkDialog(QDialog):
    """Configuration d'un réseau de rattachement StaR-DT."""

    def __init__(self, parent=None, network=None):
        super().__init__(parent)

        self.network = network or {}
        self.catalog = Catalog()

        self.setWindowTitle("Réseau StaR-DT")
        self.setMinimumWidth(450)

        self._setup_ui()
        self._load()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        form = QFormLayout()

        self.name_edit = QLineEdit()
        self.theme_combo = QComboBox()
        self.responsible_edit = QLineEdit()
        self.mention_edit = QTextEdit()

        self.mention_edit.setMaximumHeight(100)

        self._populate_themes()

        form.addRow("Nom du réseau *", self.name_edit)
        form.addRow("Thème *", self.theme_combo)
        form.addRow("Exploitant *", self.responsible_edit)
        form.addRow("Mention *", self.mention_edit)

        layout.addLayout(form)

        description = QLabel(
            "* Champs obligatoires du standard StaR-DT."
        )
        description.setWordWrap(True)

        layout.addWidget(description)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

    def _populate_themes(self):
        """Récupère les thèmes depuis le référentiel."""

        self.theme_combo.addItem(
            "Sélectionner un thème",
            None,
        )

        properties = self.catalog.properties(
            "ReseauUtilite"
        )

        theme_property = next(
            prop
            for prop in properties
            if prop["name"] == "theme"
        )

        labels = {
            "AEP": "Eau potable",
            "ASS": "Assainissement et pluvial",
            "ASSEU": "Eaux usées",
            "ASSEP": "Eaux pluviales",
            "AUTREAU": "Autres réseaux d'eau",
            "ELEC": "Électricité",
        }

        for value in self.catalog.values(theme_property):
            code = value["code"]

            label = labels.get(
                code,
                value.get("label") or code,
            )

            text = (
                f"{label} ({code})"
                if label != code
                else code
            )

            self.theme_combo.addItem(text, code)

    def _load(self):
        self.name_edit.setText(
            self.network.get("nom", "")
        )

        self.responsible_edit.setText(
            self.network.get("responsable", "")
        )

        self.mention_edit.setPlainText(
            self.network.get("mention", "")
        )

        index = self.theme_combo.findData(
            self.network.get("theme")
        )

        self.theme_combo.setCurrentIndex(
            max(index, 0)
        )

    def get_network(self):
        """Retourne les informations du réseau."""

        network = dict(self.network)

        network.update({
            "nom": self.name_edit.text().strip(),
            "theme": self.theme_combo.currentData(),
            "responsable": (
                self.responsible_edit.text().strip()
            ),
            "mention": (
                self.mention_edit.toPlainText().strip()
            ),
        })

        return network

    def accept(self):
        network = self.get_network()

        if not all(
            network.get(key)
            for key in (
                "nom",
                "theme",
                "responsable",
                "mention",
            )
        ):
            QMessageBox.warning(
                self,
                "Réseau incomplet",
                "Veuillez renseigner tous les champs "
                "obligatoires.",
            )
            return

        super().accept()


class StarDTConfigPage(QWidget):
    """Page de configuration StaR-DT."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.service = StarDTConfig()
        self.config = self.service.default_config()
        self._load_error = False

        self._setup_ui()
        self.load()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        heading = QLabel("StaR-DT (Beta)")
        heading.setStyleSheet(
            "font-size: 14pt; font-weight: 600;"
        )

        layout.addWidget(heading)

        description = QLabel(
            "Configurez la génération des données "
            "vectorielles au format StaR-DT v1.0."
        )

        description.setWordWrap(True)
        layout.addWidget(description)

        layout.addSpacing(12)

        self.enabled_check = QCheckBox(
            "Activer la prise en charge du StaR-DT"
        )

        layout.addWidget(self.enabled_check)

        self.error_label = QLabel()
        self.error_label.setWordWrap(True)
        self.error_label.setStyleSheet("color: #b42318;")
        self.error_label.hide()
        layout.addWidget(self.error_label)

        # Réseaux de rattachement

        self.network_group = QGroupBox(
            "Réseaux de rattachement"
        )

        network_layout = QVBoxLayout(
            self.network_group
        )

        network_description = QLabel(
            "Définissez les réseaux auxquels seront "
            "associés les ouvrages exportés."
        )

        network_description.setWordWrap(True)
        network_layout.addWidget(network_description)

        self.network_list = QListWidget()
        self.network_list.setMaximumHeight(90)

        network_layout.addWidget(self.network_list)

        buttons_layout = QHBoxLayout()

        self.add_button = QPushButton("Ajouter")
        self.edit_button = QPushButton("Modifier")
        self.remove_button = QPushButton("Supprimer")

        buttons_layout.addWidget(self.add_button)
        buttons_layout.addWidget(self.edit_button)
        buttons_layout.addWidget(self.remove_button)
        buttons_layout.addStretch()

        network_layout.addLayout(buttons_layout)

        layout.addWidget(self.network_group)

        self.mapping_group = QGroupBox(
            "Mapping des couches"
        )

        mapping_layout = QVBoxLayout(
            self.mapping_group
        )

        mapping_description = QLabel(
            "Associez vos couches métier aux classes "
            "du standard StaR-DT."
        )

        mapping_description.setWordWrap(True)
        mapping_layout.addWidget(mapping_description)

        self.mapping_table = QTableWidget()

        self.mapping_table.setColumnCount(3)

        self.mapping_table.setHorizontalHeaderLabels([
            "Couche QGIS",
            "Classe StaR-DT",
            "Réseau",
        ])

        self.mapping_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.mapping_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.mapping_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.mapping_table.verticalHeader().setVisible(False)

        header = self.mapping_table.horizontalHeader()

        header.setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        mapping_layout.addWidget(self.mapping_table)

        mapping_buttons = QHBoxLayout()

        self.add_mapping_button = QPushButton("Ajouter")
        self.edit_mapping_button = QPushButton("Modifier")
        self.remove_mapping_button = QPushButton("Supprimer")

        mapping_buttons.addWidget(self.add_mapping_button)
        mapping_buttons.addWidget(self.edit_mapping_button)
        mapping_buttons.addWidget(self.remove_mapping_button)
        mapping_buttons.addStretch()

        mapping_layout.addLayout(mapping_buttons)

        layout.addWidget(self.network_group)

        self.mapping_group = QGroupBox(
            "Mapping des couches"
        )

        mapping_layout = QVBoxLayout(
            self.mapping_group
        )

        mapping_description = QLabel(
            "Associez vos couches métier aux classes "
            "du standard StaR-DT."
        )

        mapping_description.setWordWrap(True)
        mapping_layout.addWidget(mapping_description)

        self.mapping_table = QTableWidget()

        self.mapping_table.setColumnCount(3)

        self.mapping_table.setHorizontalHeaderLabels([
            "Couche QGIS",
            "Classe StaR-DT",
            "Réseau",
        ])

        self.mapping_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.mapping_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.mapping_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.mapping_table.verticalHeader().setVisible(False)

        header = self.mapping_table.horizontalHeader()

        header.setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        mapping_layout.addWidget(self.mapping_table)

        mapping_buttons = QHBoxLayout()

        self.add_mapping_button = QPushButton("Ajouter")
        self.edit_mapping_button = QPushButton("Modifier")
        self.remove_mapping_button = QPushButton("Supprimer")

        mapping_buttons.addWidget(self.add_mapping_button)
        mapping_buttons.addWidget(self.edit_mapping_button)
        mapping_buttons.addWidget(self.remove_mapping_button)
        mapping_buttons.addStretch()

        mapping_layout.addLayout(mapping_buttons)

        layout.addWidget(self.mapping_group)

        layout.addStretch()

        self.enabled_check.toggled.connect(
            self.network_group.setEnabled
        )

        self.add_button.clicked.connect(
            self._add_network
        )

        self.edit_button.clicked.connect(
            self._edit_network
        )

        self.remove_button.clicked.connect(
            self._remove_network
        )

        self.network_list.itemSelectionChanged.connect(
            self._update_buttons
        )

        self.network_list.itemDoubleClicked.connect(
            self._edit_network
        )

        self.enabled_check.toggled.connect(
            self.mapping_group.setEnabled
        )

        self.add_mapping_button.clicked.connect(
            self._add_mapping
        )

        self.edit_mapping_button.clicked.connect(
            self._edit_mapping
        )

        self.remove_mapping_button.clicked.connect(
            self._remove_mapping
        )

        self.mapping_table.itemSelectionChanged.connect(
            self._update_mapping_buttons
        )

        self.mapping_table.itemDoubleClicked.connect(
            self._edit_mapping
        )

    def _selected_network_id(self):
        item = self.network_list.currentItem()

        if item is None:
            return None

        return item.data(Qt.ItemDataRole.UserRole)

    def _selected_mapping_id(self):
        """Retourne l'identifiant de la couche sélectionnée."""

        row = self.mapping_table.currentRow()

        if row < 0:
            return None

        item = self.mapping_table.item(row, 0)

        if item is None:
            return None

        return item.data(Qt.ItemDataRole.UserRole)

    def _refresh_networks(self):
        selected_id = self._selected_network_id()

        self.network_list.clear()

        for network_id, network in sorted(
            self.config["networks"].items(),
            key=lambda item: item[1]["nom"].casefold(),
        ):
            name = network["nom"]
            theme = network["theme"]

            item = QListWidgetItem(
                f"{name} — {theme}"
            )

            item.setData(
                Qt.ItemDataRole.UserRole,
                network_id,
            )

            item.setToolTip(
                network.get("responsable", "")
            )

            self.network_list.addItem(item)

            if network_id == selected_id:
                self.network_list.setCurrentItem(item)

        self._update_buttons()
        self._refresh_mappings()

    def _refresh_mappings(self):
        """Actualise la liste des mappings configurés."""

        selected_id = self._selected_mapping_id()

        self.mapping_table.setRowCount(0)

        project = QgsProject.instance()

        for layer_id, mapping in self.config["mappings"].items():

            layer = project.mapLayer(layer_id)

            network = self.config["networks"].get(
                mapping.get("network"),
                {},
            )

            layer_name = (
                layer.name()
                if layer is not None
                else "Couche introuvable"
            )

            class_name = mapping.get("class", "-")

            network_name = network.get(
                "nom",
                "Réseau introuvable",
            )

            row = self.mapping_table.rowCount()

            self.mapping_table.insertRow(row)

            layer_item = QTableWidgetItem(layer_name)

            layer_item.setData(
                Qt.ItemDataRole.UserRole,
                layer_id,
            )

            layer_item.setToolTip(layer_id)

            self.mapping_table.setItem(
                row,
                0,
                layer_item,
            )

            self.mapping_table.setItem(
                row,
                1,
                QTableWidgetItem(class_name),
            )

            self.mapping_table.setItem(
                row,
                2,
                QTableWidgetItem(network_name),
            )

            if layer_id == selected_id:
                self.mapping_table.selectRow(row)

        self._update_mapping_buttons()

    def _update_buttons(self):
        selected = self._selected_network_id() is not None

        self.edit_button.setEnabled(selected)
        self.remove_button.setEnabled(selected)

    def _update_mapping_buttons(self):
        """Actualise les boutons de gestion des mappings."""

        layer_id = self._selected_mapping_id()

        selected = layer_id is not None

        layer_exists = (
                selected
                and QgsProject.instance().mapLayer(layer_id)
                is not None
        )

        self.add_mapping_button.setEnabled(
            bool(self.config["networks"])
        )

        self.edit_mapping_button.setEnabled(
            bool(layer_exists)
        )

        self.remove_mapping_button.setEnabled(
            selected
        )

    def _open_network_dialog(self, network=None):
        try:
            dialog = NetworkDialog(self, network)
        except (OSError, ValueError, KeyError) as exc:
            QMessageBox.warning(
                self,
                "Référentiel StaR-DT indisponible",
                str(exc),
            )
            return None

        if dialog.exec() == QDialog.DialogCode.Accepted:
            return dialog.get_network()

        return None

    def _open_mapping_dialog(self, layer_id=None):
        """Ouvre le dialogue de configuration d'un mapping."""

        try:
            dialog = MappingDialog(
                config=self.config,
                parent=self,
                layer_id=layer_id,
            )

        except (OSError, ValueError, KeyError) as exc:
            QMessageBox.warning(
                self,
                "Configuration StaR-DT",
                str(exc),
            )
            return

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        selected_layer_id = dialog.get_layer_id()

        self.config["mappings"][selected_layer_id] = (
            dialog.get_mapping()
        )

        self._refresh_mappings()

    def _add_mapping(self):
        """Ajoute un nouveau mapping."""

        self._open_mapping_dialog()

    def _edit_mapping(self):
        """Modifie le mapping sélectionné."""

        layer_id = self._selected_mapping_id()

        if layer_id is None:
            return

        if QgsProject.instance().mapLayer(layer_id) is None:
            return

        self._open_mapping_dialog(layer_id)

    def _remove_mapping(self):
        """Supprime le mapping sélectionné."""

        layer_id = self._selected_mapping_id()

        if layer_id is None:
            return

        answer = QMessageBox.question(
            self,
            "Supprimer le mapping",
            "Souhaitez-vous supprimer cette "
            "configuration de mapping ?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        del self.config["mappings"][layer_id]

        self._refresh_mappings()

    def _add_network(self):
        network = self._open_network_dialog()

        if network is None:
            return

        network_id = f"reseau_{uuid4().hex}"

        self.config["networks"][network_id] = network

        self._refresh_networks()

    def _edit_network(self):
        network_id = self._selected_network_id()

        if network_id is None:
            return

        network = self._open_network_dialog(
            self.config["networks"][network_id]
        )

        if network is None:
            return

        self.config["networks"][network_id] = network

        self._refresh_networks()

    def _remove_network(self):
        network_id = self._selected_network_id()

        if network_id is None:
            return

        # Empêche de supprimer un réseau utilisé
        # par un mapping existant.

        if any(
            mapping.get("network") == network_id
            for mapping in self.config["mappings"].values()
        ):
            QMessageBox.warning(
                self,
                "Réseau utilisé",
                "Ce réseau est associé à un mapping. "
                "Supprimez ou modifiez ce mapping avant "
                "de supprimer le réseau.",
            )
            return

        network = self.config["networks"][network_id]

        answer = QMessageBox.question(
            self,
            "Supprimer le réseau",
            f"Supprimer le réseau « {network['nom']} » ?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        del self.config["networks"][network_id]

        self._refresh_networks()

    def load(self):
        """Charge les paramètres enregistrés."""

        try:
            self.config = self.service.load()

        except (ValueError, RuntimeError) as exc:
            self._load_error = True

            self.error_label.setText(
                f"Configuration StaR-DT invalide : {exc}"
            )

            self.error_label.show()

            self.enabled_check.setEnabled(False)
            self.network_group.setEnabled(False)
            self.mapping_group.setEnabled(False)

            return

        self._load_error = False
        self.error_label.hide()

        self.enabled_check.setEnabled(True)

        self.enabled_check.setChecked(
            self.config["enabled"]
        )

        self.network_group.setEnabled(
            self.config["enabled"]
        )

        self.mapping_group.setEnabled(
            self.config["enabled"]
        )

        self._refresh_networks()

    def save(self):
        """Enregistre les paramètres dans le projet."""

        # Ne pas écraser une configuration illisible.
        # Les autres paramètres du plugin restent utilisables.
        if self._load_error:
            return True

        config = deepcopy(self.config)

        config["enabled"] = (
            self.enabled_check.isChecked()
        )

        try:
            self.service.save(config)

        except (ValueError, RuntimeError) as exc:
            QMessageBox.warning(
                self,
                "Configuration StaR-DT",
                str(exc),
            )
            return False

        self.config = config

        return True

    def reset(self):
        """Réinitialise les paramètres affichés."""

        self.config = self.service.default_config()

        self._load_error = False

        self.error_label.hide()

        self.enabled_check.setEnabled(True)
        self.enabled_check.setChecked(False)

        self.network_group.setEnabled(False)
        self.mapping_group.setEnabled(False)

        self._refresh_networks()