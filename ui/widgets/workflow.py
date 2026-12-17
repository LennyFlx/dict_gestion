# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from pathlib import Path

from qgis.PyQt.QtCore import QSize, Qt
from qgis.PyQt.QtGui import QColor, QIcon, QPalette
from qgis.PyQt.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QGridLayout,
    QLabel,
    QMenu,
    QPushButton,
    QWidget,
)


class WorkflowWidget(QWidget):
    """Affiche les actions du workflow."""

    BUTTON_WIDTH = 40
    BUTTON_HEIGHT = 40
    BUTTON_ICON_SIZE = QSize(28, 28)

    ADD_FOLIO_PATH = (
        Path(__file__).resolve().parent.parent.parent / "resources" / "icons" / "icon_add_folio.svg"
    )

    REMOVE_FOLIO_PATH = (
        Path(__file__).resolve().parent.parent.parent
        / "resources"
        / "icons"
        / "icon_remove_folio.svg"
    )

    EXPORT_PATH = (
        Path(__file__).resolve().parent.parent.parent / "resources" / "icons" / "icon_export.png"
    )

    RECEPISSE_PATH = (
        Path(__file__).resolve().parent.parent.parent / "resources" / "icons" / "icon_recepisse.png"
    )

    SAVE_PATH = (
        Path(__file__).resolve().parent.parent.parent / "resources" / "icons" / "icon_save.svg"
    )

    SEND_PATH = (
        Path(__file__).resolve().parent.parent.parent
        / "resources"
        / "icons"
        / "icon_send_email.svg"
    )

    def __init__(self, parent=None):
        super().__init__(parent)

        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QGridLayout(self)
        layout.setContentsMargins(8, 0, 8, 0)
        layout.setSpacing(6)

        self.add_folio_button = QPushButton()
        self.add_folio_button.setIcon(QIcon(str(self.ADD_FOLIO_PATH)))
        self.add_folio_button.setIconSize(self.BUTTON_ICON_SIZE)
        self.add_folio_button.setFixedSize(
            self.BUTTON_WIDTH,
            self.BUTTON_HEIGHT,
        )

        self.remove_folio_button = QPushButton()
        self.remove_folio_button.setIcon(QIcon(str(self.REMOVE_FOLIO_PATH)))
        self.remove_folio_button.setIconSize(self.BUTTON_ICON_SIZE)
        self.remove_folio_button.setFixedSize(
            self.BUTTON_WIDTH,
            self.BUTTON_HEIGHT,
        )

        self.export_button = QPushButton()
        self.export_button.setIcon(QIcon(str(self.EXPORT_PATH)))
        self.export_button.setIconSize(self.BUTTON_ICON_SIZE)
        self.export_button.setFixedSize(
            self.BUTTON_WIDTH,
            self.BUTTON_HEIGHT,
        )

        self.receipt_button = QPushButton()
        self.receipt_button.setIcon(QIcon(str(self.RECEPISSE_PATH)))
        self.receipt_button.setIconSize(QSize(30, 30))
        self.receipt_button.setFixedSize(
            self.BUTTON_WIDTH,
            self.BUTTON_HEIGHT,
        )

        self.receipt_button.setToolTip(
            "Ouvrir le Cerfa existant ou le générer. Clic droit pour régénérer."
        )
        receipt_menu = QMenu(self.receipt_button)
        self.regenerate_receipt_action = receipt_menu.addAction("Régénérer le récépissé…")
        self.receipt_button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.receipt_button.customContextMenuRequested.connect(
            lambda pos: receipt_menu.exec(self.receipt_button.mapToGlobal(pos))
        )

        self.save_button = QPushButton()
        self.save_button.setIcon(QIcon(str(self.SAVE_PATH)))
        self.save_button.setIconSize(self.BUTTON_ICON_SIZE)
        self.save_button.setFixedSize(
            self.BUTTON_WIDTH,
            self.BUTTON_HEIGHT,
        )

        self.send_button = QPushButton()
        self.send_button.setToolTip("Préparer et envoyer le dossier par SMTP")
        self.send_button.setIcon(QIcon(str(self.SEND_PATH)))
        self.send_button.setIconSize(self.BUTTON_ICON_SIZE)
        self.send_button.setFixedSize(
            self.BUTTON_WIDTH,
            self.BUTTON_HEIGHT,
        )

        self._buttons = {
            "add": self.add_folio_button,
            "remove": self.remove_folio_button,
            "plans": self.export_button,
            "receipt": self.receipt_button,
            "save": self.save_button,
            "mail": self.send_button,
        }
        self._checks = {}
        for column, (key, button) in enumerate(self._buttons.items()):
            if column >= 2:
                column += 1
            button.setGraphicsEffect(QGraphicsOpacityEffect(button))
            layout.addWidget(button, 0, column)
            if key in ("plans", "receipt", "save", "mail"):
                check = QLabel("")
                check.setAlignment(Qt.AlignmentFlag.AlignCenter)
                check.setFixedHeight(18)
                check.setStyleSheet("color: #218739; font-size: 14px; font-weight: bold;")
                layout.addWidget(check, 1, column)
                self._checks[key] = check
        separator = QFrame(self)
        separator.setFrameShape(QFrame.Shape.VLine)
        separator.setFixedHeight(28)
        separator_palette = separator.palette()
        separator_palette.setColor(QPalette.ColorRole.WindowText, QColor("#aeb4bc"))
        separator.setPalette(separator_palette)
        layout.addWidget(separator, 0, 2)
        layout.setColumnMinimumWidth(2, 12)
        self.set_progress(False, False, {})

    def set_progress(self, loaded, busy, completed, mail_enabled=False, *, sans_reseau=False):
        """Affiche les prérequis et les opérations terminées de la session."""
        available = {
            "add": loaded,
            "remove": loaded,
            "plans": loaded,
            "receipt": sans_reseau or (loaded and completed.get("plans", False)),
            "save": (loaded or sans_reseau) and completed.get("receipt", False),
            "mail": mail_enabled and (loaded or sans_reseau) and completed.get("save", False),
        }
        for key, button in self._buttons.items():
            enabled = bool(available[key] and not busy)
            button.setEnabled(enabled)
            button.graphicsEffect().setOpacity(1.0 if enabled else 0.3)
        for key, check in self._checks.items():
            done = completed.get(key, False)
            check.setText("✓" if done else "")
            check.setToolTip("Étape terminée" if done else "")
