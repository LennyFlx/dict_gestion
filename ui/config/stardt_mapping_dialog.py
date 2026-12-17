# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from copy import deepcopy

from qgis.core import (
    QgsProject,
    QgsVectorLayer,
    QgsWkbTypes,
)

from qgis.PyQt.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QMessageBox,
    QVBoxLayout,
    QPushButton,
)

from ...export.stardt import Catalog
from .stardt_attributes_widget import (
    AttributesMappingWidget,
)

from .stardt_diagnostic_dialog import (
    MappingDiagnosticDialog,
)


class MappingDialog(QDialog):
    """Configuration du mapping d'une couche QGIS."""

    def __init__(
        self,
        config,
        parent=None,
        layer_id=None,
    ):
        super().__init__(parent)

        self.config = config
        self.layer_id = layer_id
        self.catalog = Catalog()

        self.mapping = deepcopy(
            config["mappings"].get(layer_id, {})
        )

        self.setWindowTitle("Configuration du mapping StaR-DT")

        self.setMinimumSize(850, 600)
        self.resize(1000, 750)

        self._setup_ui()
        self._populate_layers()
        self._populate_networks()
        self._load()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        description = QLabel(
            "Associez une couche QGIS à une classe "
            "StaR-DT et à un réseau de rattachement."
        )

        description.setWordWrap(True)
        layout.addWidget(description)

        form = QFormLayout()

        self.layer_combo = QComboBox()
        self.class_combo = QComboBox()
        self.network_combo = QComboBox()

        form.addRow("Couche QGIS *", self.layer_combo)
        form.addRow("Classe StaR-DT *", self.class_combo)
        form.addRow("Réseau *", self.network_combo)

        layout.addLayout(form)

        self.geometry_label = QLabel()
        self.geometry_label.setWordWrap(True)

        layout.addWidget(self.geometry_label)

        layout.addSpacing(15)

        self.attributes_widget = AttributesMappingWidget(
            self.catalog,
            self,
        )

        layout.addWidget(
            self.attributes_widget,
            1,
        )

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )

        self.test_button = QPushButton(
            "Tester le mapping"
        )

        buttons.addButton(
            self.test_button,
            QDialogButtonBox.ButtonRole.ActionRole,
        )

        self.test_button.clicked.connect(
            self._test_mapping
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

        self.layer_combo.currentIndexChanged.connect(
            self._update_classes
        )

        self.class_combo.currentIndexChanged.connect(
            self._update_attributes
        )

    def _populate_layers(self):
        """Récupère les couches vectorielles disponibles."""

        self.layer_combo.blockSignals(True)
        self.layer_combo.clear()

        self.layer_combo.addItem(
            "Sélectionner une couche",
            None,
        )

        layers = QgsProject.instance().mapLayers().values()

        for layer in sorted(
            layers,
            key=lambda layer: layer.name().casefold(),
        ):
            if not isinstance(layer, QgsVectorLayer):
                continue

            if not layer.isValid() or not layer.isSpatial():
                continue

            if self._geometry_family(layer) is None:
                continue

            # Une seule configuration par couche.
            if (
                layer.id() in self.config["mappings"]
                and layer.id() != self.layer_id
            ):
                continue

            self.layer_combo.addItem(
                layer.name(),
                layer.id(),
            )

        self.layer_combo.blockSignals(False)

    def _populate_networks(self):
        """Récupère les réseaux configurés."""

        self.network_combo.clear()

        self.network_combo.addItem(
            "Sélectionner un réseau",
            None,
        )

        for network_id, network in sorted(
            self.config["networks"].items(),
            key=lambda item: item[1]["nom"].casefold(),
        ):
            self.network_combo.addItem(
                f"{network['nom']} — {network['theme']}",
                network_id,
            )

    @staticmethod
    def _geometry_family(layer):
        """Retourne la famille géométrique StaR-DT."""

        wkb_type = layer.wkbType()

        if QgsWkbTypes.hasZ(wkb_type):
            return None

        if QgsWkbTypes.hasM(wkb_type):
            return None

        flat_type = QgsWkbTypes.flatType(wkb_type)

        if flat_type in {
            QgsWkbTypes.Type.Point,
            QgsWkbTypes.Type.MultiPoint,
        }:
            return "point"

        if flat_type in {
            QgsWkbTypes.Type.LineString,
            QgsWkbTypes.Type.MultiLineString,
            QgsWkbTypes.Type.CircularString,
            QgsWkbTypes.Type.CompoundCurve,
            QgsWkbTypes.Type.MultiCurve,
        }:
            return "curve"

        return None

    def _test_mapping(self):
        """Teste le mapping actuellement configuré."""

        layer_id = self.get_layer_id()

        mapping = self.get_mapping()

        if not all([
            layer_id,
            mapping["class"],
            mapping["network"],
        ]):
            QMessageBox.warning(
                self,
                "Mapping incomplet",
                "Veuillez sélectionner une couche, "
                "une classe StaR-DT et un réseau.",
            )

            return

        errors = self.attributes_widget.validate()

        if errors:
            QMessageBox.warning(
                self,
                "Mapping incomplet",
                "\n".join(errors),
            )

            return

        layer = QgsProject.instance().mapLayer(
            layer_id
        )

        if layer is None or not layer.isValid():
            QMessageBox.warning(
                self,
                "Couche indisponible",
                "La couche source est introuvable "
                "ou invalide.",
            )

            return

        network = self.config["networks"].get(
            mapping["network"]
        )

        if network is None:
            QMessageBox.warning(
                self,
                "Réseau introuvable",
                "Le réseau de rattachement "
                "n'est pas configuré.",
            )

            return

        dialog = MappingDiagnosticDialog(
            layer=layer,
            mapping=mapping,
            network=network,
            parent=self,
        )

        dialog.exec()

    def _update_classes(self):
        """Actualise les classes compatibles avec la couche."""

        previous_class = self.class_combo.currentData()

        self.class_combo.clear()

        self.class_combo.addItem(
            "Sélectionner une classe",
            None,
        )

        layer_id = self.layer_combo.currentData()

        layer = QgsProject.instance().mapLayer(layer_id)

        if layer is None:
            self.geometry_label.clear()
            return

        family = self._geometry_family(layer)

        if family is None:
            self.geometry_label.setText(
                "Géométrie non prise en charge."
            )
            return

        geometry_name = QgsWkbTypes.displayString(
            layer.wkbType()
        )

        self.geometry_label.setText(
            f"Géométrie de la couche : {geometry_name}"
        )

        classes = self.catalog.geometry_classes(family)

        for class_name in sorted(classes):
            self.class_combo.addItem(
                class_name,
                class_name,
            )

        index = self.class_combo.findData(previous_class)

        self.class_combo.setCurrentIndex(
            max(index, 0)
        )

    def _update_attributes(self):
        """Actualise les attributs de la classe sélectionnée."""

        layer_id = self.layer_combo.currentData()
        class_name = self.class_combo.currentData()

        if not layer_id or not class_name:
            self.attributes_widget.clear()
            return

        layer = QgsProject.instance().mapLayer(
            layer_id
        )

        if layer is None:
            self.attributes_widget.clear()
            return

        if (
                self.attributes_widget.layer is not None
                and self.attributes_widget.layer.id() == layer_id
                and self.attributes_widget.class_name == class_name
        ):
            return

        attributes = {}

        if (
                self.layer_id == layer_id
                and self.mapping.get("class") == class_name
        ):
            attributes = self.mapping.get(
                "attributes",
                {},
            )

        self.attributes_widget.set_mapping(
            layer,
            class_name,
            attributes,
        )

    def _load(self):
        """Charge un mapping existant."""

        if self.layer_id is not None:
            index = self.layer_combo.findData(
                self.layer_id
            )

            self.layer_combo.setCurrentIndex(
                max(index, 0)
            )

            # Empêche de changer la couche lors
            # de la modification d'un mapping.
            self.layer_combo.setEnabled(False)

        self._update_classes()

        class_index = self.class_combo.findData(
            self.mapping.get("class")
        )

        self.class_combo.setCurrentIndex(
            max(class_index, 0)
        )

        network_index = self.network_combo.findData(
            self.mapping.get("network")
        )

        self.network_combo.setCurrentIndex(
            max(network_index, 0)
        )

        self._update_attributes()

    def get_layer_id(self):
        """Retourne l'identifiant de la couche source."""

        return self.layer_combo.currentData()

    def get_mapping(self):
        """Retourne la configuration complète du mapping."""

        return {
            "class": self.class_combo.currentData(),
            "network": self.network_combo.currentData(),
            "attributes": (
                self.attributes_widget.get_attributes()
            ),
        }

    def accept(self):
        """Valide la configuration du mapping."""

        layer_id = self.get_layer_id()

        mapping = self.get_mapping()

        if not all([
            layer_id,
            mapping["class"],
            mapping["network"],
        ]):
            QMessageBox.warning(
                self,
                "Mapping incomplet",
                "Veuillez sélectionner une couche, "
                "une classe StaR-DT et un réseau.",
            )
            return

        errors = self.attributes_widget.validate()

        if errors:
            QMessageBox.warning(
                self,
                "Mapping incomplet",
                "\n".join(errors),
            )
            return

        old_class = self.mapping.get("class")

        if (
                old_class
                and old_class != mapping["class"]
                and self.mapping.get("attributes")
        ):
            answer = QMessageBox.question(
                self,
                "Changement de classe",
                "Le changement de classe StaR-DT "
                "remplacera les anciennes correspondances.\n\n"
                "Souhaitez-vous continuer ?",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )

            if answer != QMessageBox.StandardButton.Yes:
                return

        super().accept()