# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

import configparser
import platform
from html import escape
from pathlib import Path

from qgis.core import Qgis
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QPixmap
from qgis.PyQt.QtWidgets import (
    QApplication,
    QFrame,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class AboutPage(QWidget):
    """Page de présentation de DICT Gestion."""

    PLUGIN_DIR = Path(__file__).resolve().parents[2]

    LOGO_PATH = (
        PLUGIN_DIR / "resources" / "images" / "logo.svg"
    )

    REGIE_LOGO_PATH = (
            PLUGIN_DIR / "resources" / "images" / "logo_regie_dlva.png"
    )

    def __init__(self, parent=None):
        super().__init__(parent)

        self.metadata = self._load_metadata()

        self._setup_ui()
        self._setup_style()

    def _load_metadata(self):
        """Récupère les métadonnées du plugin."""

        config = configparser.ConfigParser(
            interpolation=None
        )

        config.read(
            self.PLUGIN_DIR / "metadata.txt",
            encoding="utf-8-sig",
        )

        return (
            config["general"]
            if config.has_section("general")
            else {}
        )

    def _setup_ui(self):
        self.setObjectName("aboutPage")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self._add_header(layout)

        layout.addWidget(self._separator())

        self._add_development(layout)

        layout.addWidget(self._separator())

        self._add_resources(layout)

        layout.addStretch()

    def _add_header(self, layout):
        """Présentation générale du plugin."""

        header = QHBoxLayout()
        header.setSpacing(18)

        logo = QLabel()
        logo.setFixedSize(72, 72)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)

        pixmap = QPixmap(str(self.LOGO_PATH))

        if not pixmap.isNull():
            logo.setPixmap(
                pixmap.scaled(
                    72,
                    72,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )

        header.addWidget(logo)

        identity = QVBoxLayout()
        identity.setSpacing(3)

        name = QLabel("DICT Gestion")
        name.setObjectName("aboutPluginName")

        version = QLabel(
            f"Version {self.metadata.get('version', 'Inconnue')}"
        )
        version.setObjectName("aboutVersion")

        subtitle = QLabel("Extension QGIS")
        subtitle.setObjectName("aboutMuted")

        identity.addWidget(name)
        identity.addWidget(version)
        identity.addWidget(subtitle)

        header.addLayout(identity, 1)

        layout.addLayout(header)

        description = QLabel(
            "Extension dédiée au traitement des déclarations "
            "DT/DICT et à la préparation des dossiers de "
            "réponse des exploitants de réseaux."
        )
        description.setWordWrap(True)

        layout.addWidget(description)

    def _add_development(self, layout):
        """Informations relatives au développement."""

        layout.addWidget(
            self._section_title("Développement")
        )

        development_layout = QHBoxLayout()
        development_layout.setSpacing(16)

        # Logo de la Régie
        logo = QLabel()
        logo.setFixedSize(100, 80)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)

        pixmap = QPixmap(str(self.REGIE_LOGO_PATH))

        if not pixmap.isNull():
            logo.setPixmap(
                pixmap.scaled(
                    100,
                    80,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )

        development_layout.addWidget(
            logo,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        # Informations
        information_layout = QVBoxLayout()
        information_layout.setSpacing(4)

        organisation = QLabel("Régie des Eaux DLVAgglo")
        organisation.setObjectName("aboutOrganisation")

        credits = QLabel(
            "Développé par la Régie des Eaux de DLVAgglo"
        )
        credits.setWordWrap(True)

        licence = QLabel(
            "Licence : GNU GPL v2 ou ultérieure"
        )
        licence.setObjectName("aboutMuted")

        information_layout.addWidget(organisation)
        information_layout.addWidget(credits)
        information_layout.addWidget(licence)

        development_layout.addLayout(information_layout, 1)

        layout.addLayout(development_layout)

    def _add_resources(self, layout):
        """Liens vers les ressources du plugin."""

        layout.addWidget(
            self._section_title("Ressources et assistance")
        )

        resources = (
            (
                "Documentation utilisateur",
                self.metadata.get("homepage", ""),
            ),
            (
                "Code source",
                self.metadata.get("repository", ""),
            ),
            (
                "Signaler un problème",
                self.metadata.get("tracker", ""),
            ),
            (
                "Notes de version",
                self.metadata.get("releases_url", ""),
            ),
        )

        for title, url in resources:
            layout.addWidget(
                self._create_link(title, url)
            )

    def _copy_system_information(self):
        """Copie les informations système."""

        text = "\n".join(
            f"{name} : {value}"
            for name, value
            in self.system_information.items()
        )

        QApplication.clipboard().setText(text)

        self.copy_button.setText(
            "Informations copiées !"
        )

    @staticmethod
    def _section_title(text):
        label = QLabel(text)
        label.setObjectName("aboutSectionTitle")

        return label

    @staticmethod
    def _separator():
        line = QFrame()
        line.setObjectName("aboutSeparator")
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFixedHeight(1)

        return line

    @staticmethod
    def _create_link(title, url):
        label = QLabel()

        if url.startswith(("https://", "http://")):
            label.setObjectName("aboutLink")

            label.setText(
                f'<a href="{escape(url, quote=True)}" '
                f'style="color: #2474c6; '
                f'text-decoration: none;">'
                f'{escape(title)} ↗</a>'
            )

            label.setOpenExternalLinks(True)
            label.setToolTip(url)

        else:
            label.setObjectName("aboutLinkUnavailable")
            label.setText(f"{title} — bientôt disponible")

        label.setWordWrap(True)

        return label

    def _setup_style(self):
        self.setStyleSheet("""
            QWidget#aboutPage {
                background-color: transparent;
                border: none;
            }
    
            QLabel {
                background-color: transparent;
                border: none;
                color: #475569;
                font-size: 10pt;
            }
    
            QLabel#aboutPluginName {
                color: #1e3a5f;
                font-size: 20pt;
                font-weight: 700;
            }
    
            QLabel#aboutVersion {
                color: #2474c6;
                font-size: 11pt;
                font-weight: 600;
            }
    
            QLabel#aboutMuted {
                color: #64748b;
                font-size: 9pt;
            }
    
            QLabel#aboutDescription {
                color: #475569;
                font-size: 10pt;
            }
    
            QLabel#aboutSectionTitle {
                color: #1e3a5f;
                font-weight: 600;
            }
    
            QFrame#aboutSeparator {
                background-color: #dce2e9;
                border: none;
                min-height: 1px;
                max-height: 1px;
            }
    
            QLabel#aboutLink {
                color: #2474c6;
                font-size: 10pt;
                padding: 3px 0;
            }
    
            QLabel#aboutLinkUnavailable {
                color: #94a3b8;
                font-size: 10pt;
                padding: 3px 0;
            }
        """)