# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from qgis.PyQt.QtWidgets import (
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)


class LayoutOptionsWidget(QWidget):
    """Paramètres de mise en page."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self._setup_ui()
        self._setup_style()

    def _setup_ui(self) -> None:
        self.group = QGroupBox("Mise en page")

        layout = QHBoxLayout(self.group)
        layout.setContentsMargins(8, 16, 8, 8)
        layout.setSpacing(6)

        self.folios_combo = QComboBox()
        self.overview_combo = QComboBox()
        for label, combo in (
            ("Folios :", self.folios_combo),
            ("Plan d'ensemble :", self.overview_combo),
        ):
            combo.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
            )
            combo.setMinimumContentsLength(8)
            caption = QLabel(label)
            caption.setBuddy(combo)
            layout.addWidget(caption)
            layout.addWidget(combo, 1)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 0, 8, 8)
        main_layout.addWidget(self.group)

    def set_layouts(self, names, folios, overview):
        for combo, selected in ((self.folios_combo, folios), (self.overview_combo, overview)):
            combo.clear()
            combo.addItems(names)
            combo.setCurrentText(selected)

    def _setup_style(self) -> None:
        self.group.setStyleSheet("""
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
        """)
