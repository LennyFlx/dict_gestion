# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from qgis.PyQt.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget,
)


class LayerRowWidget(QWidget):
    def __init__(self, layer_name, parent=None):
        super().__init__(parent)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.name_label = QLabel(layer_name)
        self.remove_button = QPushButton("Supprimer")

        layout.addWidget(self.name_label, 1)
        layout.addWidget(self.remove_button)
