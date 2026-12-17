# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from qgis.core import QgsVariantUtils

from qgis.PyQt.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHeaderView,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class ValuesMappingDialog(QDialog):
    """Configuration des correspondances de nomenclature."""

    MAX_VALUES = 1000

    ROW_HEIGHT = 40
    EDITOR_HEIGHT = 30
    HEADER_HEIGHT = 36

    def __init__(
        self,
        catalog,
        prop,
        layer,
        mode,
        source,
        conversions=None,
        parent=None,
    ):
        super().__init__(parent)

        self.catalog = catalog
        self.prop = prop
        self.layer = layer
        self.mode = mode
        self.source = source

        self.values = self.catalog.values(prop)

        self.allowed_codes = {
            entry["code"]
            for entry in self.values
        }

        self.setWindowTitle(
            f"Correspondance des valeurs — {prop['name']}"
        )

        self.setMinimumSize(650, 450)

        self._setup_ui()
        self._load(conversions or {})

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        description = QLabel(
            f"Couche : {self.layer.name()}\n"
            f"Attribut StaR-DT : {self.prop['name']}\n"
            f"Source : {self.source}"
        )

        description.setWordWrap(True)
        layout.addWidget(description)

        buttons_layout = QHBoxLayout()

        self.load_button = QPushButton(
            "Charger les valeurs distinctes"
        )

        self.add_button = QPushButton(
            "Ajouter manuellement"
        )

        self.remove_button = QPushButton(
            "Supprimer"
        )

        buttons_layout.addWidget(self.load_button)
        buttons_layout.addWidget(self.add_button)
        buttons_layout.addWidget(self.remove_button)
        buttons_layout.addStretch()

        layout.addLayout(buttons_layout)

        self.table = QTableWidget()

        self.table.setObjectName("stardtValuesTable")

        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.setSortingEnabled(False)
        self.table.setMouseTracking(True)

        self.table.setColumnCount(2)

        self.table.setHorizontalHeaderLabels([
            "Valeur métier",
            "Valeur StaR-DT",
        ])

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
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

        header.setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        layout.addWidget(self.table)

        self.info_label = QLabel(
            "Chaque valeur métier doit être associée "
            "à un code StaR-DT valide."
        )

        self.info_label.setWordWrap(True)

        layout.addWidget(self.info_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )

        layout.addWidget(buttons)

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        self.load_button.clicked.connect(
            self._load_distinct_values
        )

        self.add_button.clicked.connect(
            self._add_manual_value
        )

        self.remove_button.clicked.connect(
            self._remove_value
        )

        # Pour une expression, les correspondances
        # sont renseignées manuellement.
        self.load_button.setEnabled(
            self.mode == "field"
        )

        if self.mode == "expression":
            self.info_label.setText(
                "Pour une expression QGIS, renseignez "
                "les valeurs retournées manuellement."
            )

    def _load(self, conversions):
        """Restaure les correspondances enregistrées."""

        for source, target in sorted(
            conversions.items(),
            key=lambda item: item[0].casefold(),
        ):
            self._add_row(source, target)

    def _existing_sources(self):
        """Retourne les valeurs métier déjà présentes."""

        return {
            self.table.item(row, 0).text()
            for row in range(self.table.rowCount())
        }

    def _add_row(self, source, target=None):
        """Ajoute une ligne de correspondance."""

        source = str(source)

        if source in self._existing_sources():
            return

        row = self.table.rowCount()

        self.table.insertRow(row)

        self.table.setItem(
            row,
            0,
            QTableWidgetItem(source),
        )

        combo = QComboBox()

        combo.addItem(
            "Sélectionner une valeur",
            None,
        )

        for entry in self.values:
            code = entry["code"]
            label = entry.get("label") or code

            text = (
                f"{label} ({code})"
                if label != code
                else code
            )

            combo.addItem(text, code)

        # Correspondance automatique lorsque la valeur
        # métier est déjà un code StaR-DT valide.
        if target is None and source in self.allowed_codes:
            target = source

        index = combo.findData(target)

        if target is not None and index < 0:
            combo.addItem(
                f"{target} (valeur inconnue)",
                target,
            )

            index = combo.findData(target)

        combo.setCurrentIndex(
            max(index, 0)
        )

        container = QWidget()

        container.setObjectName(
            "stardtValueCellContainer"
        )

        layout = QHBoxLayout(container)

        layout.setContentsMargins(4, 3, 4, 3)
        layout.setSpacing(0)

        combo.setFixedHeight(
            self.EDITOR_HEIGHT
        )

        layout.addWidget(combo)

        self.table.setCellWidget(
            row,
            1,
            container,
        )
    def _load_distinct_values(self):
        """Récupère les valeurs distinctes du champ source."""

        if self.mode != "field":
            return

        index = self.layer.fields().indexFromName(
            self.source
        )

        if index < 0:
            QMessageBox.warning(
                self,
                "Champ introuvable",
                f"Le champ {self.source} est introuvable.",
            )
            return

        try:
            values = self.layer.uniqueValues(
                index,
                self.MAX_VALUES + 1,
            )

        except Exception as exc:
            QMessageBox.warning(
                self,
                "Chargement impossible",
                str(exc),
            )
            return

        if len(values) > self.MAX_VALUES:
            QMessageBox.warning(
                self,
                "Trop de valeurs distinctes",
                "Le champ contient trop de valeurs "
                "distinctes pour être chargé automatiquement.\n\n"
                "Utilisez une expression QGIS ou ajoutez "
                "les correspondances manuellement.",
            )
            return

        distinct_values = {
            str(value)
            for value in values
            if value is not None
            and not QgsVariantUtils.isNull(value)
        }

        for value in sorted(
            distinct_values,
            key=str.casefold,
        ):
            self._add_row(value)

        self.info_label.setText(
            f"{len(distinct_values)} valeur(s) distincte(s) "
            "non nulles récupérée(s)."
        )

    def _add_manual_value(self):
        """Ajoute manuellement une valeur métier."""

        value, accepted = QInputDialog.getText(
            self,
            "Ajouter une correspondance",
            "Valeur métier exacte :",
        )

        if not accepted:
            return

        if value in self._existing_sources():
            QMessageBox.information(
                self,
                "Valeur existante",
                "Cette valeur est déjà présente.",
            )
            return

        self._add_row(value)

    def _remove_value(self):
        """Supprime la correspondance sélectionnée."""

        row = self.table.currentRow()

        if row >= 0:
            self.table.removeRow(row)

    def get_conversions(self):
        """Retourne le dictionnaire des correspondances."""

        conversions = {}

        for row in range(self.table.rowCount()):
            source = self.table.item(row, 0).text()

            combo = self._get_value_combo(row)

            target = combo.currentData()

            if target is not None:
                conversions[source] = target

        return conversions

    def accept(self):
        """Vérifie les correspondances avant validation."""

        errors = []

        for row in range(self.table.rowCount()):
            source = self.table.item(row, 0).text()

            combo = self._get_value_combo(row)
            target = combo.currentData()

            if target not in self.allowed_codes:
                errors.append(
                    f"« {source} » : correspondance invalide."
                )

        if errors:
            QMessageBox.warning(
                self,
                "Correspondances incomplètes",
                "\n".join(errors[:15]),
            )
            return

        super().accept()

    def _get_value_combo(self, row):
        """Retourne la liste déroulante de la ligne."""

        container = self.table.cellWidget(row, 1)

        return container.findChild(QComboBox)