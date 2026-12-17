# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from html import escape
from typing import ClassVar

from qgis.PyQt.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QUrl
from qgis.PyQt.QtGui import (
    QColor,
    QDesktopServices,
    QFont,
    QFontMetricsF,
    QPainter,
    QPen,
    QStandardItem,
    QStandardItemModel,
    QTextDocument,
    QTextOption,
)
from qgis.PyQt.QtWidgets import (
    QListView,
    QStyle,
    QStyledItemDelegate,
    QVBoxLayout,
    QWidget,
)

ROLE_TIMESTAMP = Qt.ItemDataRole.UserRole + 1
ROLE_LEVEL = Qt.ItemDataRole.UserRole + 2
ROLE_MESSAGE = Qt.ItemDataRole.UserRole + 3
ROLE_FILE_PATH = Qt.ItemDataRole.UserRole + 4


class LogsDelegate(QStyledItemDelegate):
    COLORS: ClassVar[dict[str, QColor]] = {
        "INFO": QColor("#2563eb"),
        "SUCCESS": QColor("#16a34a"),
        "WARNING": QColor("#d97706"),
        "ERROR": QColor("#dc2626"),
    }
    PADDING = 8
    BADGE_HEIGHT = 16

    def _layout(self, index, width):
        timestamp = index.data(ROLE_TIMESTAMP) or ""
        time_font = QFont("Segoe UI", 8)
        badge_font = QFont("Segoe UI", 7, QFont.Weight.Bold)
        time_width = QFontMetricsF(time_font).horizontalAdvance(timestamp)
        # La colonne des messages reste alignée quel que soit le niveau.
        badge_width = (
            max(QFontMetricsF(badge_font).horizontalAdvance(level) for level in self.COLORS) + 12
        )
        badge_left = 10 + time_width + 10
        message_left = badge_left + badge_width + 10

        document = QTextDocument()
        document.setDocumentMargin(0)
        document.setDefaultFont(QFont("Segoe UI", 9))
        text_option = QTextOption()
        text_option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        document.setDefaultTextOption(text_option)
        message = index.data(ROLE_MESSAGE) or ""
        if index.data(ROLE_FILE_PATH):
            document.setHtml(
                '<a href="open">' + escape(message).replace("\n", "<br>") + '</a>'
            )
        else:
            document.setPlainText(message)
        document.setTextWidth(max(1, width - message_left - 10))
        return document, badge_left, badge_width, message_left

    def sizeHint(self, option, index):
        view = self.parent()
        width = view.viewport().width() if isinstance(view, QListView) else option.rect.width()
        document, _, _, _ = self._layout(index, width)
        height = max(self.BADGE_HEIGHT, document.size().height()) + 2 * self.PADDING
        return QSize(max(1, width), int(height + 0.999))

    def link_at(self, index, rect, position):
        if index.data(ROLE_FILE_PATH):
            document, _, _, message_left = self._layout(index, rect.width())
            origin = QPointF(rect.left() + message_left, rect.top() + self.PADDING)
            return document.documentLayout().anchorAt(position - origin) == "open"
        return False

    def editorEvent(self, event, model, option, index):
        if (
            event.type() == QEvent.Type.MouseButtonRelease
            and event.button() == Qt.MouseButton.LeftButton
            and self.link_at(index, option.rect, event.position())
        ):
            QDesktopServices.openUrl(QUrl.fromLocalFile(index.data(ROLE_FILE_PATH)))
            return True
        return super().editorEvent(event, model, option, index)

    def paint(self, painter, option, index):
        painter.save()
        painter.setClipRect(option.rect)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = option.rect
        timestamp = index.data(ROLE_TIMESTAMP) or ""
        level = index.data(ROLE_LEVEL) or "INFO"
        document, badge_left, badge_width, message_left = self._layout(index, rect.width())

        painter.fillRect(
            rect,
            QColor("#e8eef7")
            if option.state & QStyle.StateFlag.State_Selected
            else QColor("#ffffff"),
        )
        color = self.COLORS.get(level, QColor("#64748b"))
        background = QColor(color)
        background.setAlpha(25)
        painter.fillRect(rect, background)

        first_line_height = max(self.BADGE_HEIGHT, QFontMetricsF(QFont("Segoe UI", 9)).height())
        top = rect.top() + self.PADDING
        painter.setPen(QColor("#777777"))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(
            QRectF(rect.left() + 10, top, badge_left - 20, first_line_height),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            timestamp,
        )

        badge_rect = QRectF(
            rect.left() + badge_left,
            top + (first_line_height - self.BADGE_HEIGHT) / 2,
            badge_width,
            self.BADGE_HEIGHT,
        )
        painter.setBrush(color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(badge_rect, 4, 4)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, level)

        painter.translate(rect.left() + message_left, top)
        painter.setPen(QColor("#222222"))
        document.drawContents(painter)
        painter.restore()

        painter.save()
        pen = QPen(QColor("#c4c4c4"))
        pen.setWidthF(0.25)
        painter.setPen(pen)
        painter.drawLine(rect.left() + 8, rect.bottom(), rect.right() - 8, rect.bottom())
        painter.restore()


class LogsWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)

        self.model = QStandardItemModel(self)

        self.list_view = QListView()
        self.list_view.setModel(self.model)
        self.list_view.setItemDelegate(LogsDelegate(self.list_view))
        self.list_view.viewport().setMouseTracking(True)
        self.list_view.viewport().installEventFilter(self)
        self.list_view.setUniformItemSizes(False)
        self.list_view.setResizeMode(QListView.ResizeMode.Adjust)
        self.list_view.setWordWrap(True)
        self.list_view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list_view.setSelectionMode(QListView.SelectionMode.NoSelection)
        self.list_view.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)
        self.list_view.setStyleSheet("""
            QListView {
                background: #ffffff;
                border: 1px solid #d5d5d5;
                outline: none;
            }
        """)

        layout.addWidget(self.list_view)

    def eventFilter(self, watched, event):
        if watched is self.list_view.viewport():
            if event.type() == QEvent.Type.MouseMove:
                position = event.position()
                index = self.list_view.indexAt(position.toPoint())
                rect = self.list_view.visualRect(index)
                if self.list_view.itemDelegate().link_at(index, rect, position):
                    watched.setCursor(Qt.CursorShape.PointingHandCursor)
                else:
                    watched.unsetCursor()
            elif event.type() == QEvent.Type.Leave:
                watched.unsetCursor()
        return super().eventFilter(watched, event)

    def connect_service(self, logs_service):
        logs_service.entry_added.connect(self._add_entry)
        logs_service.cleared.connect(self.clear)

        for entry in logs_service.entries:
            self._add_entry(
                entry["timestamp"],
                entry["level"],
                entry["message"],
                entry["file_path"],
            )

    def _add_entry(self, timestamp, level, message, file_path):
        item = QStandardItem()
        item.setData(timestamp, ROLE_TIMESTAMP)
        item.setData(level, ROLE_LEVEL)
        item.setData(message, ROLE_MESSAGE)
        item.setData(file_path, ROLE_FILE_PATH)

        self.model.appendRow(item)
        self.list_view.scrollToBottom()

    def clear(self):
        self.model.clear()
