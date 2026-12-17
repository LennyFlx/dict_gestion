# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from typing import ClassVar

from qgis.core import QgsProject
from qgis.PyQt.QtWidgets import QFileDialog

from ...ui.config.model.dossiers import DossiersConfig
from ...ui.config.model.layer_row_widget import LayerRowWidget
from ...ui.config.model.network import NetworkConfig
from ...ui.config.model.network_row_widget import NetworkRowWidget
from ...ui.config.model.recepisse import RecepisseConfig


class ConfigController:
    """Connecte la fenêtre de configuration au service."""

    FIELD_WIDGETS: ClassVar[dict[str, str]] = {
        "raison_sociale": "raisonSocialeEdit",
        "personne_a_contacter": "personneAContacterEdit",
        "adresse": "adresseEdit",
        "lieu_dit_bp": "lieuDitBpEdit",
        "code_postal": "codePostalEdit",
        "commune": "communeEdit",
        "telephone_exp": "telephoneExpEdit",
        "fax": "faxEdit",
        "tel_endommagement": "telEndommagementEdit",
        "resp_nom": "respNomEdit",
        "resp_designation_service": "respDesignationServiceEdit",
        "resp_tel": "respTelEdit",
        "nom_signataire": "nomSignataireEdit",
    }

    DOSSIERS_FIELD_WIDGETS: ClassVar[dict[str, str]] = {
        "xml_import_dir": "xmlImportDirEdit",
        "export_dir": "exportDirEdit",
        "templates_dir": "templatesDirEdit",
        "annexes_dir": "annexesDirEdit",
    }

    def __init__(
        self,
        dialog,
        config_service,
        dossiers_config_service,
        network_config_service,
    ):
        self.dialog = dialog
        self.config_service = config_service
        self.dossiers_config_service = dossiers_config_service
        self.network_config_service = network_config_service

        self.networks_config = self.network_config_service.load()
        self._selected_network_code = None

        self.connect_network_buttons()

        self.populate_network_types()
        self.refresh_network_rows()
        self.populate_available_layers()

    def load(self):
        config = self.config_service.load()

        for field, widget_name in self.FIELD_WIDGETS.items():
            widget = getattr(self.dialog, widget_name)
            value = getattr(config, field, "")
            widget.setText(str(value or ""))

        self.networks_config = self.network_config_service.load()
        self._selected_network_code = None
        self.hide_network_form()
        self.refresh_network_rows()
        self.populate_available_layers()

    def save(self):
        values = {}

        for field, widget_name in self.FIELD_WIDGETS.items():
            widget = getattr(self.dialog, widget_name)
            values[field] = widget.text().strip()

        config = RecepisseConfig(**values)
        self.config_service.save(config)

        self.network_config_service.save(self.networks_config)

    def reset(self):
        self.config_service.reset()
        self.dossiers_config_service.reset()
        self.load()
        self.load_dossiers()

    def load_dossiers(self):
        config = self.dossiers_config_service.load()

        for field, widget_name in self.DOSSIERS_FIELD_WIDGETS.items():
            widget = getattr(self.dialog, widget_name)
            value = getattr(config, field, "")
            widget.setText(str(value or ""))

        layer = QgsProject.instance().mapLayer(config.dossiers_layer_id)
        self.dialog.dossiersLayerCombo.setLayer(layer)
        self.dialog.databaseEnabledCheck.setChecked(config.database_enabled)

    def save_dossiers(self):
        values = {}

        for field, widget_name in self.DOSSIERS_FIELD_WIDGETS.items():
            widget = getattr(self.dialog, widget_name)
            values[field] = widget.text().strip()

        layer = self.dialog.dossiersLayerCombo.currentLayer()
        values["dossiers_layer_id"] = layer.id() if layer else ""
        values["database_enabled"] = self.dialog.databaseEnabledCheck.isChecked()

        config = DossiersConfig(**values)
        self.dossiers_config_service.save(config)

    def reset_dossiers(self):
        self.dossiers_config_service.reset()
        self.load_dossiers()

    def browse_directory(self, widget_name):
        widget = getattr(self.dialog, widget_name)
        current_dir = widget.text().strip()

        if not current_dir:
            current_dir = ""

        directory = QFileDialog.getExistingDirectory(
            self.dialog,
            "Sélectionner un dossier",
            current_dir,
        )

        if directory:
            widget.setText(directory)

    def connect_dossiers_buttons(self):
        self.dialog.xmlImportBrowseButton.clicked.connect(
            lambda: self.browse_directory("xmlImportDirEdit")
        )

        self.dialog.exportDirBrowseButton.clicked.connect(
            lambda: self.browse_directory("exportDirEdit")
        )

        self.dialog.templatesBrowseButton.clicked.connect(
            lambda: self.browse_directory("templatesDirEdit")
        )

        self.dialog.annexesBrowseButton.clicked.connect(
            lambda: self.browse_directory("annexesDirEdit")
        )

    def connect_network_buttons(self) -> None:
        self._network_rows = {}
        self.dialog.addReseauButton.clicked.connect(self.add_network_type)
        self.dialog.showAddReseauButton.clicked.connect(self.show_network_form)
        self.dialog.cancelAddReseauButton.clicked.connect(self.hide_network_form)
        self.dialog.typeReseauCombo.currentIndexChanged.connect(
            lambda: self.dialog.addReseauButton.setEnabled(
                bool(self.dialog.typeReseauCombo.currentData())
            )
        )
        self.hide_network_form()

    def show_network_form(self) -> None:
        self.populate_network_types()
        self.dialog.networkAddForm.show()
        self.dialog.showAddReseauButton.hide()
        self.dialog.typeReseauCombo.setFocus()

    def hide_network_form(self) -> None:
        self.dialog.networkAddForm.hide()
        self.dialog.showAddReseauButton.show()
        self.dialog.typeReseauCombo.setCurrentIndex(0)

    def populate_network_types(self) -> None:
        combo = self.dialog.typeReseauCombo
        combo.clear()
        combo.addItem("Sélectionner un type...", None)
        for code, name in self.network_config_service.NETWORK_TYPES.items():
            if not self.is_network_configured(code):
                combo.addItem(f"{code} - {name}", code)
        available = combo.count() > 1
        self.dialog.showAddReseauButton.setEnabled(available)
        self.dialog.showAddReseauButton.setToolTip(
            "" if available else "Tous les types de réseaux sont déjà configurés."
        )
        self.dialog.addReseauButton.setEnabled(False)

    def add_network_type(self) -> None:
        code = self.dialog.typeReseauCombo.currentData()
        if not code or self.is_network_configured(code):
            return
        self.networks_config.networks.append(
            NetworkConfig(
                type=code,
                type_name=self.network_config_service.NETWORK_TYPES[code],
                layer_ids=[],
            )
        )
        self._selected_network_code = code
        self.refresh_network_rows()
        self.populate_network_types()
        self.hide_network_form()

    def add_network_layer(self, code: str) -> None:
        network = self.get_network(code)
        row = self._network_rows.get(code)
        if network is None or row is None:
            return
        layer_id = row.layer_combo.currentData()
        if not layer_id or any(
            layer_id in item.layer_ids for item in self.networks_config.networks
        ):
            return
        layer = self.network_config_service.get_layer(layer_id)
        if layer is None or not layer.isValid():
            return
        network.layer_ids.append(layer_id)
        self.refresh_network_layers(code)
        self.populate_available_layers()

    def refresh_network_layers(self, code: str) -> None:
        network = self.get_network(code)
        row = self._network_rows.get(code)
        if network is None or row is None:
            return
        while row.layers_layout.count():
            widget = row.layers_layout.takeAt(0).widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()
        for layer_id in network.layer_ids:
            layer_row = LayerRowWidget(
                self.network_config_service.get_layer_name(layer_id), row.details
            )
            layer_row.remove_button.setText("Retirer")
            layer_row.remove_button.clicked.connect(
                lambda checked=False, c=code, lid=layer_id: self.remove_network_layer(c, lid)
            )
            row.layers_layout.addWidget(layer_row)
        count = len(network.layer_ids)
        row.count_label.setText(f"{count} couche{'s' if count != 1 else ''}")
        row.empty_label.setVisible(not network.layer_ids)

    def populate_available_layers(self) -> None:
        used_ids = {
            layer_id for network in self.networks_config.networks for layer_id in network.layer_ids
        }
        layers = self.network_config_service.get_project_layers()
        for row in self._network_rows.values():
            combo = row.layer_combo
            previous = combo.currentData()
            combo.clear()
            combo.addItem("Sélectionner une couche...", None)
            for layer in layers:
                if layer.id() not in used_ids:
                    combo.addItem(layer.name(), layer.id())
            index = combo.findData(previous) if previous else 0
            combo.setCurrentIndex(max(0, index))
            row.add_layer_button.setEnabled(bool(combo.currentData()))

    def refresh_network_rows(self) -> None:
        layout = self.dialog.reseauxRowsLayout
        while layout.count():
            widget = layout.takeAt(0).widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()
        self._network_rows = {}
        for network in self.networks_config.networks:
            code = network.type
            row = NetworkRowWidget(
                code,
                f"{code} - {network.type_name}",
                len(network.layer_ids),
                self.dialog.reseauxRowsWidget,
            )
            self._network_rows[code] = row
            row.expand_button.clicked.connect(
                lambda checked=False, c=code: self.configure_network(c, checked)
            )
            row.delete_button.clicked.connect(lambda checked=False, c=code: self.remove_network(c))
            row.add_layer_button.clicked.connect(
                lambda checked=False, c=code: self.add_network_layer(c)
            )
            row.layer_combo.currentIndexChanged.connect(
                lambda index, r=row: r.add_layer_button.setEnabled(
                    bool(r.layer_combo.currentData())
                )
            )
            layout.addWidget(row)
            self.refresh_network_layers(code)
            row.set_expanded(code == self._selected_network_code)
        self.dialog.reseauxEmptyLabel.setVisible(not self.networks_config.networks)
        self.dialog.reseauxRowsWidget.setVisible(bool(self.networks_config.networks))
        self.populate_available_layers()
        self.populate_network_types()

    def configure_network(self, code: str, expanded=True) -> None:
        if self.get_network(code) is None:
            return
        self._selected_network_code = code if expanded else None
        for row_code, row in self._network_rows.items():
            row.set_expanded(row_code == self._selected_network_code)

    def remove_network(self, code: str) -> None:
        network = self.get_network(code)
        if network is None:
            return
        self.networks_config.networks.remove(network)
        if self._selected_network_code == code:
            self._selected_network_code = None
        self.refresh_network_rows()

    def remove_network_layer(self, code: str, layer_id: str) -> None:
        network = self.get_network(code)
        if network is None or layer_id not in network.layer_ids:
            return
        network.layer_ids.remove(layer_id)
        self.refresh_network_layers(code)
        self.populate_available_layers()

    def get_network(self, code: str) -> NetworkConfig | None:
        return next(
            (network for network in self.networks_config.networks if network.type == code),
            None,
        )

    def is_network_configured(self, code: str) -> bool:
        return self.get_network(code) is not None
