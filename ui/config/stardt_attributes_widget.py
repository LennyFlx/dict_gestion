# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from copy import deepcopy

from qgis.gui import QgsExpressionLineEdit

from qgis.PyQt.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QAbstractItemView,
    QVBoxLayout,
    QWidget,
    QPushButton,
    QDialog,
    QMessageBox,
)

from qgis.PyQt.QtGui import QColor
from qgis.PyQt.QtCore import Qt

from ...export.stardt.datatypes import (
    is_measure,
    normalize_measure,
    normalize_value,
)

from .stardt_values_dialog import ValuesMappingDialog


class AttributesMappingWidget(QWidget):
    """Configuration des attributs StaR-DT."""

    MODES = (
        ("Ignorer", "omit"),
        ("Champ source", "field"),
        ("Valeur fixe", "constant"),
        ("Expression QGIS", "expression"),
    )

    AUTOMATIC_PROPERTIES = {
        "reseau",
        "geometrie",
    }

    RECOMMENDED_PROPERTIES = (
        "precisionXY",
        "precisionZ",
        "dimension",
        "materiau",
        "identifiant",
        "sensible",
    )

    ROW_HEIGHT = 40
    EDITOR_HEIGHT = 30
    HEADER_HEIGHT = 36

    def __init__(self, catalog, parent=None):
        super().__init__(parent)

        self.catalog = catalog
        self.layer = None
        self.class_name = None
        self.rows = {}

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        layout.setContentsMargins(0, 0, 0, 0)

        description = QLabel(
            "Associez les propriétés StaR-DT "
            "aux données de votre couche."
        )

        description.setWordWrap(True)

        layout.addWidget(description)

        self.required_check = QCheckBox(
            "Afficher uniquement les attributs obligatoires"
        )

        layout.addWidget(self.required_check)

        self.table = QTableWidget()
        self.table.setObjectName("stardtMappingTable")

        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.setSortingEnabled(False)

        self.table.setMouseTracking(True)
        self.table.setColumnCount(5)

        self.table.setHorizontalHeaderLabels([
            "Attribut StaR-DT",
            "Mode",
            "Valeur / Source",
            "Unité",
            "Correspondances",
        ])

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.NoSelection
        )

        # Configuration des lignes.
        vertical_header = self.table.verticalHeader()

        vertical_header.setVisible(False)

        vertical_header.setSectionResizeMode(
            QHeaderView.ResizeMode.Fixed
        )

        vertical_header.setMinimumSectionSize(
            self.ROW_HEIGHT
        )

        vertical_header.setDefaultSectionSize(
            self.ROW_HEIGHT
        )

        # Configuration des colonnes.
        header = self.table.horizontalHeader()

        header.setFixedHeight(
            self.HEADER_HEIGHT
        )

        header.setHighlightSections(False)
        header.setSectionsClickable(False)
        header.setSectionsMovable(False)
        header.setMinimumSectionSize(60)

        header.setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )

        header.setSectionResizeMode(
            2,
            QHeaderView.ResizeMode.Stretch,
        )

        self.table.setColumnWidth(0, 205)
        self.table.setColumnWidth(1, 160)
        self.table.setColumnWidth(3, 100)
        self.table.setColumnWidth(4, 155)

        layout.addWidget(self.table)

        legend = QLabel(
            "* Attribut obligatoire — "
            "Les attributs en bleu sont recommandés. "
            "Les propriétés non prises en charge "
            "sont désactivées."
        )

        legend.setWordWrap(True)

        layout.addWidget(legend)

        self.required_check.toggled.connect(
            self._filter_rows
        )

    def clear(self):
        """Vide le tableau de mapping."""

        self.table.setRowCount(0)

        self.rows.clear()

        self.layer = None
        self.class_name = None

    def _property_sort_key(self, prop):
        """Définit l'ordre d'affichage des propriétés StaR-DT."""

        name = prop["name"]
        required = prop["min_occurs"] > 0

        if name in self.AUTOMATIC_PROPERTIES:
            return (0, name != "reseau")

        if self._is_unsupported(prop):
            return (4, 0)

        if required:
            return (1, 0)

        if name in self.RECOMMENDED_PROPERTIES:
            return (
                2,
                self.RECOMMENDED_PROPERTIES.index(name),
            )

        return (3, 0)

    def set_mapping(
        self,
        layer,
        class_name,
        attributes=None,
    ):
        """Construit le tableau pour la classe sélectionnée."""

        self.clear()

        if layer is None or not class_name:
            return

        self.layer = layer
        self.class_name = class_name

        attributes = attributes or {}

        properties = sorted(
            self.catalog.properties(class_name),
            key=self._property_sort_key,
        )

        for prop in properties:
            self._add_property(
                prop,
                attributes.get(prop["name"], {}),
            )

        self._filter_rows()

    def _set_cell_widget(self, row, column, widget):
        """Insère un composant avec des marges uniformes."""

        container = QWidget()
        container.setObjectName("stardtCellContainer")

        layout = QHBoxLayout(container)
        layout.setContentsMargins(4, 3, 4, 3)
        layout.setSpacing(0)

        widget.setFixedHeight(self.EDITOR_HEIGHT)

        layout.addWidget(widget)

        self.table.setCellWidget(
            row,
            column,
            container,
        )

    def _add_property(self, prop, rule):
        """Ajoute une ligne correspondant à une propriété."""

        name = prop["name"]
        required = prop["min_occurs"] > 0

        row = self.table.rowCount()
        self.table.insertRow(row)

        title = f"{name} *" if required else name

        item = QTableWidgetItem(title)

        recommended = (
                name in self.RECOMMENDED_PROPERTIES
                and not required
                and not self._is_unsupported(prop)
        )

        font = item.font()
        font.setBold(required or recommended)
        item.setFont(font)

        if recommended:
            item.setForeground(QColor("#2474c6"))

        item.setToolTip(
            f"Attribut : {name}\n"
            f"Type : {prop.get('type') or '-'}\n"
            f"Obligatoire : {'Oui' if required else 'Non'}"
        )

        self.table.setItem(row, 0, item)

        data = {
            "row": row,
            "property": prop,
            "original_rule": deepcopy(rule),
            "mode": None,
            "editor": None,
            "unit": None,
            "values_button": None,
            "conversions": deepcopy(
                rule.get("values", {})
            ),
            "conversion_source": (
                rule.get("mode"),
                rule.get("value"),
            ),
        }

        self.rows[name] = data

        if name in self.AUTOMATIC_PROPERTIES:
            self._set_cell_widget(
                row,
                1,
                QLabel("Automatique"),
            )

            source = (
                "Réseau sélectionné"
                if name == "reseau"
                else "Géométrie de la couche"
            )

            self._set_cell_widget(
                row,
                2,
                QLabel(source),
            )

            return

        if self._is_unsupported(prop):
            item.setForeground(
                QColor("#94a3b8")
            )

            status_label = QLabel("Non pris en charge")

            status_label.setObjectName(
                "stardtUnsupportedLabel"
            )

            status_label.setAlignment(
                Qt.AlignmentFlag.AlignVCenter
            )

            self._set_cell_widget(
                row,
                1,
                status_label,
            )

            placeholder = QLabel("—")

            placeholder.setObjectName(
                "stardtUnsupportedLabel"
            )

            self._set_cell_widget(
                row,
                2,
                placeholder,
            )

            return

        mode_combo = QComboBox()

        for label, mode in self.MODES:
            mode_combo.addItem(label, mode)

        data["mode"] = mode_combo

        self._set_cell_widget(
            row,
            1,
            mode_combo,
        )

        if self.catalog.values(prop):
            button = QPushButton("Configurer")

            data["values_button"] = button

            self._set_cell_widget(
                row,
                4,
                button,
            )

            button.clicked.connect(
                lambda _checked=False, key=name:
                self._configure_values(key)
            )

        index = mode_combo.findData(
            rule.get("mode", "omit")
        )

        mode_combo.setCurrentIndex(
            max(index, 0)
        )

        mode_combo.currentIndexChanged.connect(
            lambda _index, key=name:
                self._update_editor(key)
        )

        if is_measure(prop):
            self._add_unit_editor(data, rule)

        self._update_editor(
            name,
            rule.get("value"),
        )

    def _is_unsupported(self, prop):
        """Identifie les propriétés non gérées par le moteur."""

        if (
            prop.get("target")
            or prop.get("inline_type")
            or prop.get("geometry_family")
        ):
            return True

        if prop.get("code_list"):
            if not self.catalog.values(prop):
                return True

        if is_measure(prop):
            if not self._available_units(prop):
                return True

        return False

    def _available_units(self, prop):
        """Retourne les unités prises en charge."""

        name = prop["name"]

        candidates = [
            "m",
            "cm",
            "mm",
        ]

        candidates.extend(
            prop.get("unit_uris") or []
        )

        units = []

        for unit in dict.fromkeys(candidates):
            try:
                normalize_measure(prop, 1, unit)

            except ValueError:
                continue

            units.append(unit)

        return units

    def _add_unit_editor(self, data, rule):
        """Construit le sélecteur d'unité."""

        combo = QComboBox()

        combo.addItem("—", None)

        for unit in self._available_units(
            data["property"]
        ):
            combo.addItem(unit, unit)

        index = combo.findData(
            rule.get("unit")
        )

        combo.setCurrentIndex(max(index, 0))

        data["unit"] = combo

        self._set_cell_widget(
            data["row"],
            3,
            combo,
        )

    def _update_editor(self, name, value=None):
        """Adapte le composant au mode sélectionné."""

        data = self.rows[name]

        row = data["row"]
        prop = data["property"]

        mode = data["mode"].currentData()

        self.table.removeCellWidget(row, 2)

        editor = None

        if mode == "omit":
            editor = QLabel("—")

        elif mode == "field":
            editor = self._create_field_editor(
                value
            )

        elif mode == "constant":
            editor = self._create_constant_editor(
                prop,
                value,
            )

        elif mode == "expression":
            editor = self._create_expression_editor(
                value
            )

        data["editor"] = editor

        if editor is not None:
            self._set_cell_widget(
                row,
                2,
                editor,
            )

        if data["unit"] is not None:
            data["unit"].setEnabled(
                mode != "omit"
            )

        # Actualisation du bouton lorsque la source change.

        if mode == "field":
            editor.currentIndexChanged.connect(
                lambda _index, key=name:
                self._update_values_button(key)
            )

        elif mode == "expression":
            editor.expressionChanged.connect(
                lambda _expression, key=name:
                self._update_values_button(key)
            )

        self._update_values_button(name)

    def _update_values_button(self, name):
        """Actualise le bouton de correspondance."""

        data = self.rows[name]

        button = data["values_button"]

        if button is None:
            return

        mode, source = self._current_source(data)

        available = (
                mode in {"field", "expression"}
                and source is not None
                and source != ""
        )

        button.setEnabled(available)

        conversions = self._current_conversions(data)

        if conversions:
            button.setText(
                f"Configurer ({len(conversions)})"
            )

        else:
            button.setText("Configurer")

    def _create_field_editor(self, value=None):
        """Crée une liste des champs de la couche."""

        combo = QComboBox()

        combo.addItem(
            "Sélectionner un champ",
            None,
        )

        for field in self.layer.fields():
            combo.addItem(
                field.name(),
                field.name(),
            )

        index = combo.findData(value)

        # Conserve une référence vers un champ supprimé
        # pour permettre à l'utilisateur de le corriger.
        if value is not None and index < 0:
            combo.addItem(
                f"{value} (champ introuvable)",
                value,
            )

            index = combo.findData(value)

        combo.setCurrentIndex(
            max(index, 0)
        )

        return combo

    def _create_constant_editor(self, prop, value=None):
        """Crée un éditeur adapté au type de propriété."""

        values = self.catalog.values(prop)

        if values:
            combo = QComboBox()

            combo.addItem(
                "Sélectionner une valeur",
                None,
            )

            for entry in values:
                code = entry["code"]

                label = entry.get("label") or code

                text = (
                    f"{label} ({code})"
                    if label != code
                    else code
                )

                combo.addItem(text, code)

            index = combo.findData(value)

            if isinstance(value, str) and index < 0:
                combo.addItem(
                    f"{value} (valeur inconnue)",
                    value,
                )

                index = combo.findData(value)

            combo.setCurrentIndex(
                max(index, 0)
            )

            return combo

        if prop.get("type") == (
            "{http://www.w3.org/2001/XMLSchema}boolean"
        ):
            combo = QComboBox()

            combo.addItem("Sélectionner une valeur", None)
            combo.addItem("Oui", True)
            combo.addItem("Non", False)

            if value is not None:
                try:
                    value = normalize_value(
                        prop,
                        value,
                    )
                except ValueError:
                    value = None

            index = combo.findData(value)

            combo.setCurrentIndex(
                max(index, 0)
            )

            return combo

        editor = QLineEdit()

        if value is not None:
            editor.setText(str(value))

        return editor

    def _create_expression_editor(self, value=None):
        """Utilise l'éditeur natif d'expressions QGIS."""

        editor = QgsExpressionLineEdit()

        editor.setLayer(self.layer)

        if value is not None:
            editor.setExpression(str(value))

        return editor

    def _editor_value(self, data):
        """Retourne la valeur actuelle de l'éditeur."""

        editor = data["editor"]

        if isinstance(editor, QComboBox):
            return editor.currentData()

        if isinstance(editor, QgsExpressionLineEdit):
            return editor.expression()

        if isinstance(editor, QLineEdit):
            return editor.text()

        return None

    def _current_source(self, data):
        """Identifie la source de la correspondance."""

        if data["mode"] is None:
            return None, None

        return (
            data["mode"].currentData(),
            self._editor_value(data),
        )

    def _current_conversions(self, data):
        """Retourne les correspondances de la source actuelle."""

        if (
                data["conversion_source"]
                != self._current_source(data)
        ):
            return {}

        return deepcopy(
            data["conversions"]
        )

    def _configure_values(self, name):
        """Configure les correspondances d'un attribut."""

        data = self.rows[name]

        mode, source = self._current_source(data)

        if mode not in {"field", "expression"}:
            return

        if source is None or source == "":
            QMessageBox.warning(
                self,
                "Source manquante",
                "Veuillez sélectionner un champ "
                "ou renseigner une expression.",
            )
            return

        if mode == "field":
            if source not in self.layer.fields().names():
                QMessageBox.warning(
                    self,
                    "Champ introuvable",
                    f"Le champ {source} est introuvable.",
                )
                return

        dialog = ValuesMappingDialog(
            catalog=self.catalog,
            prop=data["property"],
            layer=self.layer,
            mode=mode,
            source=source,
            conversions=self._current_conversions(data),
            parent=self,
        )

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        data["conversions"] = dialog.get_conversions()

        data["conversion_source"] = (
            mode,
            source,
        )

        self._update_values_button(name)

    def _filter_rows(self):
        """Affiche ou masque les propriétés facultatives."""

        required_only = self.required_check.isChecked()

        for data in self.rows.values():
            prop = data["property"]

            hidden = (
                required_only
                and prop["min_occurs"] == 0
            )

            self.table.setRowHidden(
                data["row"],
                hidden,
            )

    def get_attributes(self):
        """Retourne les règles de mapping configurées."""

        attributes = {}

        for name, data in self.rows.items():
            mode_combo = data["mode"]

            if mode_combo is None:
                original = deepcopy(
                    data["original_rule"]
                )

                if original:
                    attributes[name] = original

                continue

            mode = mode_combo.currentData()

            if mode == "omit":
                continue

            value = self._editor_value(data)

            rule = {
                "mode": mode,
                "value": value,
            }

            if mode in {"field", "expression"}:
                conversions = (
                    self._current_conversions(data)
                )

                if conversions:
                    rule["values"] = conversions

            if data["unit"] is not None:
                rule["unit"] = (
                    data["unit"].currentData()
                )

            attributes[name] = rule

        return attributes

    def validate(self):
        """Vérifie la configuration des attributs."""

        errors = []

        attributes = self.get_attributes()

        for name, data in self.rows.items():
            prop = data["property"]

            if name in self.AUTOMATIC_PROPERTIES:
                continue

            required = prop["min_occurs"] > 0

            if data["mode"] is None:
                if required or name in attributes:
                    errors.append(
                        f"{name} : propriété non prise "
                        "en charge."
                    )

                continue

            rule = attributes.get(name)

            if rule is None:
                if required:
                    errors.append(
                        f"{name} : attribut obligatoire."
                    )

                continue

            value = rule.get("value")
            mode = rule["mode"]

            if value is None or value == "":
                errors.append(
                    f"{name} : valeur non renseignée."
                )
                continue

            if mode == "field":
                if value not in self.layer.fields().names():
                    errors.append(
                        f"{name} : champ source introuvable."
                    )

            elif mode == "expression":
                from qgis.core import QgsExpression

                expression = QgsExpression(value)

                if expression.hasParserError():
                    errors.append(
                        f"{name} : expression invalide."
                    )

            elif mode == "constant":
                try:
                    values = self.catalog.values(prop)

                    if values:
                        codes = {
                            entry["code"]
                            for entry in values
                        }

                        if value not in codes:
                            raise ValueError(
                                "Valeur StaR-DT inconnue."
                            )

                    if is_measure(prop):
                        normalize_measure(
                            prop,
                            value,
                            rule.get("unit"),
                        )
                    else:
                        normalize_value(
                            prop,
                            value,
                        )

                except (ValueError, TypeError) as exc:
                    errors.append(
                        f"{name} : {exc}"
                    )

            if is_measure(prop):
                if not rule.get("unit"):
                    errors.append(
                        f"{name} : unité non renseignée."
                    )

        return errors