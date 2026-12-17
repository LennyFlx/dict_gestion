# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from pathlib import Path

from .atu.parser import ATUParser
from .common.namespace import NAMESPACES
from .common.xml_reader import XmlReader
from .dc.parser import DCParser
from .demande.dict.parser import DICTParser
from .demande.dt.parser import DTParser
from .detection.document_detector import DocumentDetector
from .detection.document_type import DocumentType
from .models import DossierConsultation


class ConsultationParser:
    """
    Point d'entrée principal du parsing
    des documents XML.
    """

    def __init__(
        self,
        detector: DocumentDetector,
        dt_parser: DTParser,
        dict_parser: DICTParser,
        atu_parser: ATUParser,
        dc_parser: DCParser,
    ) -> None:
        self._detector = detector

        self._dt_parser = dt_parser

        self._dict_parser = dict_parser

        self._atu_parser = atu_parser

        self._dc_parser = dc_parser

    def parse(
        self,
        file_path: str | Path,
    ) -> DossierConsultation:
        """
        Parse un fichier XML.
        """

        reader = XmlReader.from_file(
            file_path=file_path,
            namespaces=NAMESPACES,
        )

        document_type = self._detector.detect(reader)

        match document_type:
            case DocumentType.ATU:
                return self._parse_atu(reader)

            case DocumentType.DT:
                return self._parse_dt(reader)

            case DocumentType.DICT:
                return self._parse_dict(reader)

            case DocumentType.DC:
                return self._parse_dc(reader)

            case DocumentType.ATU:
                raise NotImplementedError("Le parsing des ATU n'est pas encore implémenté.")

            case _:
                raise ValueError(f"Type de document non supporté : {document_type}")

    def _parse_atu(
        self,
        reader: XmlReader,
    ) -> DossierConsultation:
        """
        Parse un document ATU.
        """

        demande_atu = self._atu_parser.parse(reader)

        return DossierConsultation(
            type_document=DocumentType.ATU,
            demande_atu=demande_atu,
        )

    def _parse_dt(
        self,
        reader: XmlReader,
    ) -> DossierConsultation:
        """
        Parse un document DT.
        """

        demande_dt = self._dt_parser.parse(reader)

        return DossierConsultation(
            type_document=DocumentType.DT,
            demande_dt=demande_dt,
        )

    def _parse_dict(
        self,
        reader: XmlReader,
    ) -> DossierConsultation:
        """
        Parse un document DICT.
        """

        demande_dict = self._dict_parser.parse(reader)

        return DossierConsultation(
            type_document=DocumentType.DICT,
            demande_dict=demande_dict,
        )

    def _parse_dc(
        self,
        reader: XmlReader,
    ) -> DossierConsultation:
        """
        Parse une Déclaration Conjointe.
        """

        declaration_conjointe = self._dc_parser.parse(reader)

        return DossierConsultation(
            type_document=DocumentType.DC,
            declaration_conjointe=(declaration_conjointe),
        )
