# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from pathlib import Path

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import (
    QDockWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QFrame,
    QWidget,
)

from .widgets.informations import InformationsWidget
from .widgets.layout_options import LayoutOptionsWidget
from .widgets.workflow import WorkflowWidget
from .widgets.xml_selector import XmlSelectorWidget


class DictDockWidget(QDockWidget):
    """Interface principale du plugin DICT Gestion."""

    OBJECT_NAME = "dict_gestion_Dock"
    WINDOW_TITLE = "DICT Gestion"

    ICONS_DIR = (
        Path(__file__).resolve().parents[1]
        / "resources"
        / "icons"
    )

    def __init__(self, parent=None):
        super().__init__(self.WINDOW_TITLE, parent)

        self.setObjectName(self.OBJECT_NAME)

        self.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea
            | Qt.DockWidgetArea.RightDockWidgetArea
        )

        self._setup_ui()

    def _setup_ui(self) -> None:
        content = QWidget()
        self.setWidget(content)

        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 10, 0, 10)

        self.xml_selector = XmlSelectorWidget()
        self.informations = InformationsWidget()
        self.layout_options = LayoutOptionsWidget()
        self.workflow = WorkflowWidget()

        layout.addWidget(self._create_statistics_widget())

        layout.addWidget(self.xml_selector)
        layout.addWidget(self.informations)
        layout.addWidget(self.layout_options)
        layout.addWidget(self.workflow)

        layout.addStretch()

    def _create_statistics_widget(self) -> QWidget:
        """Construit la ligne des statistiques."""

        self.statistics = QWidget()

        layout = QVBoxLayout(self.statistics)
        layout.setContentsMargins(10, 0, 10, 0)
        layout.setSpacing(6)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(5)

        row.addStretch()

        row.addWidget(self._create_statistics_label("DT/DICT traité :"))

        row.addSpacing(12)

        # Aujourd'hui
        row.addWidget(
            self._create_statistics_icon("icon_calendar_day.svg")
        )
        row.addWidget(self._create_statistics_label("Aujourd'hui :"))

        self.day_count_label = self._create_counter_label()
        row.addWidget(self.day_count_label)

        row.addSpacing(8)

        # Séparateur
        separator = QLabel("|")
        separator.setStyleSheet("color: #b0b0b0; font-size: 10px;")
        row.addWidget(separator)

        row.addSpacing(8)

        # Mois
        row.addWidget(
            self._create_statistics_icon("icon_calendar_month.png")
        )
        row.addWidget(self._create_statistics_label("Mois :"))

        self.month_count_label = self._create_counter_label()
        row.addWidget(self.month_count_label)

        row.addStretch()

        layout.addLayout(row)

        # Séparateur horizontal
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFixedHeight(1)
        line.setStyleSheet(
            "background-color: #d4d4d4; border: none;"
        )

        layout.addWidget(line)

        self.set_statistics()

        return self.statistics

    @staticmethod
    def _create_statistics_label(text: str) -> QLabel:
        label = QLabel(text)

        label.setStyleSheet("""
            QLabel {
                color: palette(window-text);
                font-size: 10px;
            }
        """)

        return label

    def _create_statistics_icon(self, filename: str) -> QLabel:
        label = QLabel()
        label.setFixedSize(14, 14)

        icon = QIcon(str(self.ICONS_DIR / filename))
        label.setPixmap(icon.pixmap(14, 14))

        label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        return label

    @staticmethod
    def _create_counter_label() -> QLabel:
        label = QLabel("—")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setMinimumWidth(24)

        label.setStyleSheet("""
            QLabel {
                color: #334155;
                font-size: 10px;
                font-weight: bold;
            }
        """)

        return label

    def set_statistics(
        self,
        today=None,
        month=None,
        tooltip=None,
    ) -> None:
        """Actualise les compteurs affichés."""

        self.day_count_label.setText(
            "—" if today is None else str(today)
        )

        self.month_count_label.setText(
            "—" if month is None else str(month)
        )

        self.statistics.setToolTip(
            tooltip
            or "Nombre de déclarations enregistrées "
               "dans la couche de suivi."
        )