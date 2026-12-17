# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from datetime import datetime
from pathlib import Path

from qgis.PyQt.QtCore import QObject, pyqtSignal


class LogsService(QObject):
    entry_added = pyqtSignal(str, str, str, str)
    cleared = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.entries = []

    def log(self, level: str, message: str, *, file_path: Path | None = None) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        target = str(file_path.absolute()) if file_path is not None else ""

        entry = {
            "timestamp": timestamp,
            "level": level.upper(),
            "message": message,
            "file_path": target,
        }

        self.entries.append(entry)

        self.entry_added.emit(
            timestamp,
            level.upper(),
            message,
            target,
        )

    def info(self, message: str) -> None:
        self.log("INFO", message)

    def success(self, message: str, *, file_path: Path | None = None) -> None:
        self.log("SUCCESS", message, file_path=file_path)

    def warning(self, message: str) -> None:
        self.log("WARNING", message)

    def error(self, message: str) -> None:
        self.log("ERROR", message)

    def clear(self) -> None:
        self.entries.clear()
        self.cleared.emit()
