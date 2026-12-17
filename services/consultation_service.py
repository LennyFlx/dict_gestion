# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from pathlib import Path

from ..declaration_xml.factory.parser_factory import ParserFactory
from ..mapper.factory.mapper_factory import MapperFactory


class ConsultationService:
    """Charge et mappe un dossier de consultation XML."""

    def __init__(self):
        self._parser = ParserFactory.create()
        self._mapper = MapperFactory.create()

    def load(self, file_path: str | Path):
        path = Path(file_path)

        if not path.is_file():
            raise FileNotFoundError(f"Fichier XML introuvable : {path}")

        dossier = self._parser.parse(str(path))
        demande = self._mapper.map(dossier)

        return dossier, demande
