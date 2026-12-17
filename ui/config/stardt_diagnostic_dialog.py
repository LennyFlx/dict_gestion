# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from qgis.PyQt.QtCore import Qt

from qgis.PyQt.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QDialog,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ...export.stardt import MappingDiagnostic


class MappingDiagnosticDialog(QDialog):
    """Interface de diagnostic d'un mapping StaR-DT."""

    def __init__(
        self,
        layer,
        mapping,
        network,
        parent=None,
    ):
        super().__init__(parent)

        self.layer = layer
        self.mapping = mapping
        self.network = network

        self.result = None

        self.setWindowTitle(
            "Diagnostic du mapping StaR-DT"
        )

        self.setMinimumSize(800, 550)

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        description = QLabel(
            f"Couche : {self.layer.name()}\n"
            f"Classe StaR-DT : {self.mapping['class']}"
        )

        description.setWordWrap(True)

        layout.addWidget(description)

        # Paramètres du test.

        controls = QHBoxLayout()

        controls.addWidget(
            QLabel("Nombre d'entités à tester :")
        )

        self.limit_spin = QSpinBox()

        self.limit_spin.setRange(1, 1000)
        self.limit_spin.setValue(100)

        controls.addWidget(self.limit_spin)

        self.run_button = QPushButton(
            "Lancer le test"
        )

        controls.addWidget(self.run_button)
        controls.addStretch()

        layout.addLayout(controls)

        # Résumé du diagnostic.

        self.summary_label = QLabel(
            "Aucun test effectué."
        )

        self.summary_label.setWordWrap(True)

        layout.addWidget(self.summary_label)

        self.progress = QProgressBar()

        self.progress.setRange(0, 100)
        self.progress.setValue(0)

        layout.addWidget(self.progress)

        # Erreurs de mapping.

        layout.addWidget(
            QLabel("Erreurs de mapping")
        )

        self.error_table = QTableWidget()

        self.error_table.setColumnCount(2)

        self.error_table.setHorizontalHeaderLabels([
            "Identifiant de l'entité",
            "Erreur",
        ])

        self.error_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.error_table.verticalHeader().setVisible(
            False
        )

        header = self.error_table.horizontalHeader()

        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.Stretch,
        )

        layout.addWidget(self.error_table, 1)

        # Validation du GML.

        layout.addWidget(
            QLabel("Validation du GML")
        )

        self.validation_text = QPlainTextEdit()

        self.validation_text.setReadOnly(True)
        self.validation_text.setMaximumHeight(150)

        layout.addWidget(self.validation_text)

        # Boutons de fermeture.

        buttons = QHBoxLayout()

        buttons.addStretch()

        self.copy_button = QPushButton(
            "Copier le rapport"
        )

        self.copy_button.setEnabled(False)

        self.close_button = QPushButton(
            "Fermer"
        )

        buttons.addWidget(self.copy_button)
        buttons.addWidget(self.close_button)

        layout.addLayout(buttons)

        self.run_button.clicked.connect(
            self._run_test
        )

        self.copy_button.clicked.connect(
            self._copy_report
        )

        self.close_button.clicked.connect(
            self.reject
        )

    def _run_test(self):
        """Lance le diagnostic."""

        self.result = None

        self.run_button.setEnabled(False)
        self.copy_button.setEnabled(False)

        self.summary_label.setText(
            "Diagnostic en cours..."
        )

        self.error_table.setRowCount(0)
        self.validation_text.clear()

        self.progress.setRange(0, 0)

        QApplication.setOverrideCursor(
            Qt.CursorShape.WaitCursor
        )

        try:
            diagnostic = MappingDiagnostic()

            self.result = diagnostic.run(
                layer=self.layer,
                mapping=self.mapping,
                network=self.network,
                limit=self.limit_spin.value(),
            )

            self._display_result()

        except Exception as exc:
            self.summary_label.setText(
                "Impossible d'effectuer le diagnostic."
            )

            QMessageBox.warning(
                self,
                "Diagnostic StaR-DT",
                str(exc),
            )

        finally:
            QApplication.restoreOverrideCursor()

            self.run_button.setEnabled(True)

            self.progress.setRange(0, 100)

            if self.result is None:
                self.progress.setValue(0)

    def _display_result(self):
        """Affiche les résultats du diagnostic."""

        tested = self.result["tested"]
        success = self.result["success"]
        failed = self.result["failed"]

        self.summary_label.setText(
            f"Entités testées : {tested}  |  "
            f"Réussites : {success}  |  "
            f"Erreurs : {failed}"
        )

        percentage = (
            round(success / tested * 100)
            if tested
            else 0
        )

        self.progress.setRange(0, 100)
        self.progress.setValue(percentage)

        self.error_table.setRowCount(0)

        for error in self.result["errors"]:
            row = self.error_table.rowCount()

            self.error_table.insertRow(row)

            self.error_table.setItem(
                row,
                0,
                QTableWidgetItem(
                    str(error["feature_id"])
                ),
            )

            self.error_table.setItem(
                row,
                1,
                QTableWidgetItem(
                    error["message"]
                ),
            )

        self.error_table.resizeRowsToContents()

        self.validation_text.setPlainText(
            self._validation_message()
        )

        self.copy_button.setEnabled(True)

    def _validation_message(self):
        """Retourne le résultat de la validation GML."""

        valid = self.result["gml_valid"]

        if valid is None:
            return (
                "Validation non effectuée : "
                "aucune entité exportée."
            )

        if valid:
            if self.result["failed"]:
                return (
                    "GML valide pour les entités réussies.\n"
                    "Certaines entités ont été exclues "
                    "du test de validation."
                )

            return "GML valide."

        return "\n".join(
            self.result["validation_errors"]
        )

    def _copy_report(self):
        """Copie le rapport dans le presse-papiers."""

        if self.result is None:
            return

        lines = [
            "Diagnostic StaR-DT",
            f"Couche : {self.layer.name()}",
            f"Classe : {self.mapping['class']}",
            "",
            f"Entités testées : {self.result['tested']}",
            f"Réussites : {self.result['success']}",
            f"Erreurs : {self.result['failed']}",
            "",
            "Erreurs de mapping :",
        ]

        for error in self.result["errors"]:
            lines.append(
                f"Entité {error['feature_id']} : "
                f"{error['message']}"
            )

        lines.extend([
            "",
            "Validation GML :",
            self._validation_message(),
        ])

        QApplication.clipboard().setText(
            "\n".join(lines)
        )