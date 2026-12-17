# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from qgis.core import QgsApplication
from qgis.PyQt.QtCore import QSize, Qt
from qgis.PyQt.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)


class NetworkRowWidget(QWidget):
    """Ligne dépliable contenant les couches d'un type de réseau."""

    def __init__(self, code, name, layer_count, parent=None):
        super().__init__(parent)
        self.code = code
        self.setObjectName("networkRow")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        header = QHBoxLayout()
        self.expand_button = QToolButton()
        self.expand_button.setText(name)
        self.expand_button.setCheckable(True)
        self.expand_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.expand_button.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.expand_button.setToolTip("Afficher ou masquer les couches de ce réseau")
        self.count_label = QLabel(f"{layer_count} couche{'s' if layer_count != 1 else ''}")
        self.delete_button = QPushButton()
        self.delete_button.setObjectName("deleteNetworkButton")
        self.delete_button.setIcon(QgsApplication.getThemeIcon("/mActionDeleteSelected.svg"))
        self.delete_button.setIconSize(QSize(18, 18))
        self.delete_button.setToolTip("Supprimer ce réseau")
        self.delete_button.setAccessibleName("Supprimer ce réseau")
        header.addWidget(self.expand_button, 1)
        header.addWidget(self.count_label)
        header.addWidget(self.delete_button)
        layout.addLayout(header)

        self.details = QWidget()
        details_layout = QVBoxLayout(self.details)
        details_layout.setContentsMargins(20, 8, 0, 4)
        self.layers_layout = QVBoxLayout()
        details_layout.addLayout(self.layers_layout)
        self.empty_label = QLabel("Aucune couche associée à ce réseau.")
        details_layout.addWidget(self.empty_label)
        separator = QFrame()
        separator.setObjectName("networkLayerSeparator")
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFixedHeight(1)
        details_layout.addSpacing(6)
        details_layout.addWidget(separator)
        details_layout.addSpacing(6)
        details_layout.addWidget(QLabel("Ajouter une couche du projet"))
        add_layout = QHBoxLayout()
        self.layer_combo = QComboBox()
        self.layer_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.layer_combo.setMinimumContentsLength(16)
        self.add_layer_button = QPushButton("Ajouter")
        add_layout.addWidget(self.layer_combo, 1)
        add_layout.addWidget(self.add_layer_button)
        details_layout.addLayout(add_layout)
        info = QLabel("Une couche ne peut être associée qu’à un seul type de réseau.")
        info.setObjectName("networkLayerInfo")
        info.setWordWrap(True)
        details_layout.addWidget(info)
        layout.addWidget(self.details)
        self.expand_button.toggled.connect(self.set_expanded)
        self.set_expanded(False)

    def set_expanded(self, expanded):
        self.expand_button.setChecked(expanded)
        self.expand_button.setArrowType(
            Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow
        )
        self.details.setVisible(expanded)
