# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from qgis.PyQt.QtWidgets import QDockWidget

from .widgets.logs import LogsWidget


class LogsDockWidget(QDockWidget):
    OBJECT_NAME = "dict_gestion_LogsDock"
    WINDOW_TITLE = "Journal des actions"

    def __init__(self, parent=None):
        super().__init__(self.WINDOW_TITLE, parent)
        self.setObjectName(self.OBJECT_NAME)

        self.logs_widget = LogsWidget()
        self.setWidget(self.logs_widget)

    def connect_service(self, logs_service) -> None:
        self.logs_widget.connect_service(logs_service)
