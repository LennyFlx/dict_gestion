# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from ..atu.extractor import ATUExtractor
from ..atu.parser import ATUParser
from ..consultation_parser import ConsultationParser
from ..dc.parser import DCParser
from ..demande.dict.extractor import DICTExtractor
from ..demande.dict.parser import DICTParser
from ..demande.dt.extractor import DTExtractor
from ..demande.dt.parser import DTParser
from ..detection.document_detector import DocumentDetector
from ..emprise.extractor import EmpriseExtractor


class ParserFactory:
    """
    Fabrique les parsers nécessaires
    à l'import des documents XML.
    """

    @staticmethod
    def create() -> ConsultationParser:
        """
        Construit le parser principal avec
        l'ensemble de ses dépendances.
        """

        emprise_extractor = EmpriseExtractor()

        atu_extractor = ATUExtractor(
            emprise_extractor=emprise_extractor,
        )

        dt_extractor = DTExtractor(
            emprise_extractor=emprise_extractor,
        )

        dict_extractor = DICTExtractor(
            emprise_extractor=emprise_extractor,
        )

        atu_parser = ATUParser(
            extractor=atu_extractor,
        )

        dt_parser = DTParser(
            extractor=dt_extractor,
        )

        dict_parser = DICTParser(
            extractor=dict_extractor,
        )

        dc_parser = DCParser(
            dt_parser=dt_parser,
            dict_parser=dict_parser,
        )

        detector = DocumentDetector()

        return ConsultationParser(
            detector=detector,
            atu_parser=atu_parser,
            dt_parser=dt_parser,
            dict_parser=dict_parser,
            dc_parser=dc_parser,
        )
