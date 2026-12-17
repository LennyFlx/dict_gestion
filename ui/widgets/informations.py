# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from qgis.PyQt.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from qgis.PyQt.QtCore import QTimer
from qgis.PyQt.QtGui import QColor


class InformationsWidget(QWidget):
    """Affiche les informations du dossier courant."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self._setup_ui()
        self._setup_style()

        # Animation StaR-DT
        self._stardt_hue = 0

        self._stardt_timer = QTimer(self)
        self._stardt_timer.setInterval(30)
        self._stardt_timer.timeout.connect(
            self._animate_stardt
        )

    def _setup_ui(self) -> None:
        self.group = QGroupBox("Informations")

        layout = QFormLayout(self.group)
        layout.setContentsMargins(8, 12, 8, 8)
        layout.setSpacing(10)

        self.type_demande = QLabel("-")
        self.no_teleservice = QLabel("-")
        self.adresse = QLabel("-")
        self.commune = QLabel("-")
        self.code_insee = QLabel("-")
        self.description = QLabel("-")
        self.description.setWordWrap(True)

        layout.addRow("Type demande :", self.type_demande)
        layout.addRow("N° téléservice :", self.no_teleservice)
        layout.addRow("Adresse :", self.adresse)
        layout.addRow("Commune :", self.commune)
        layout.addRow("Code INSEE :", self.code_insee)
        layout.addRow("Description :", self.description)

        self.type_demande.setObjectName("value")
        self.no_teleservice.setObjectName("value")
        self.adresse.setObjectName("value")
        self.commune.setObjectName("value")
        self.code_insee.setObjectName("value")
        self.description.setObjectName("value")

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 0, 8, 8)
        main_layout.addWidget(self.group)

        preferences = QGroupBox("Souhaits du déclarant")
        preferences_layout = QHBoxLayout(preferences)
        preferences_layout.setContentsMargins(8, 16, 8, 8)
        preferences_layout.setSpacing(6)
        self.format_vectoriel = QLabel("-")
        self.taille_plans = QLabel("-")
        self.format_vectoriel.setObjectName("value")
        self.taille_plans.setObjectName("value")
        preferences_layout.addWidget(QLabel("Taille des plans :"))
        preferences_layout.addWidget(self.taille_plans, 1)
        preferences_layout.addSpacing(6)
        preferences_layout.addWidget(QLabel("Format vectoriel :"))
        preferences_layout.addWidget(self.format_vectoriel, 1)
        main_layout.addSpacing(main_layout.contentsMargins().bottom())
        main_layout.addWidget(preferences)

    def _animate_stardt(self):
        """Anime la couleur du texte StaR-DT."""

        self._stardt_timer.setInterval(15)

        self._stardt_hue = (self._stardt_hue + 7) % 360

        color = QColor.fromHsv(self._stardt_hue, 230, 235)

        self.format_vectoriel.setStyleSheet(
            f"color: {color.name()};"
            "font-weight: bold;"
        )

    def _start_stardt_animation(self):
        """Démarre l'animation arc-en-ciel."""

        self._stardt_hue = 0

        self._animate_stardt()
        self._stardt_timer.start()

    def _stop_stardt_animation(self):
        """Arrête l'animation et restaure le style."""

        self._stardt_timer.stop()
        self.format_vectoriel.setStyleSheet("")

    def set_demande(self, demande):
        self.type_demande.setText(demande.type_demande or "-")
        self.no_teleservice.setText(demande.no_teleservice or "-")
        self.adresse.setText(demande.tvx_adresse or "-")
        self.commune.setText(demande.tvx_commune or "-")
        self.code_insee.setText(demande.tvx_code_insee or "-")
        self.description.setText(demande.tvx_description or "-")

        format_vectoriel = demande.vector_plan_format or (
                    demande.plan_format or "").strip()
        souhait_vectoriel = str(demande.plan_vector).strip().casefold()

        if demande.stardt_demande:
            format_vectoriel = "StaR-DT"
        elif not format_vectoriel:
            if souhait_vectoriel in {"true", "1", "oui"}:
                format_vectoriel = "Oui, format non précisé"

        self.format_vectoriel.setText(format_vectoriel or "-")
        self.taille_plans.setText((demande.plan_taille or "").strip() or "-")
        if demande.stardt_demande:
            self._start_stardt_animation()
        else:
            self._stop_stardt_animation()

    def clear(self) -> None:
        self._stop_stardt_animation()

        for label in (
                self.type_demande,
                self.no_teleservice,
                self.adresse,
                self.commune,
                self.code_insee,
                self.description,
                self.format_vectoriel,
                self.taille_plans,
        ):
            label.setText("-")

    def _setup_style(self) -> None:
        self.setStyleSheet("""
            QGroupBox {
                background-color: #f2f2f2;
                border: 1px solid #c8c8c8;
                border-radius: 8px;
                margin-top: 8px;
            }

            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
            }
            
            QLabel#value {
                font-weight: bold;
            }
        """)
