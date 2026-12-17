# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from pathlib import Path


class OutputDirectoryService:
    def __init__(self, output_root):
        self.output_root = Path(output_root)

    def get_demande_directory(self, no_teleservice, type_demande):
        return self.output_root / self._safe_name(no_teleservice) / self._safe_name(type_demande)

    def create_demande_directory(self, no_teleservice, type_demande):
        directory = self.get_demande_directory(
            no_teleservice,
            type_demande,
        )
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    @staticmethod
    def _safe_name(value):
        return str(value).strip().replace("/", "-").replace("\\", "-")
