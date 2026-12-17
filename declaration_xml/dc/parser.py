# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from lxml import etree

from ..common.xml_reader import XmlReader
from ..demande.dict.models import DemandeDICT
from ..demande.dict.parser import DICTParser
from ..demande.dt.models import DemandeDT
from ..demande.dt.parser import DTParser
from .models import DeclarationConjointe


class DCParser:
    """
    Parse une Déclaration Conjointe DT / DICT.
    """

    def __init__(
        self,
        dt_parser: DTParser,
        dict_parser: DICTParser,
    ) -> None:
        self._dt_parser = dt_parser
        self._dict_parser = dict_parser

    def parse(
        self,
        reader: XmlReader,
    ) -> DeclarationConjointe:
        """
        Parse une Déclaration Conjointe depuis
        un document XML.
        """

        dc_element = reader.find_one("./ts:dtDictConjointes")

        if dc_element is None:
            raise ValueError("Aucune Déclaration Conjointe n'a été trouvée dans le document XML.")

        return self._parse_element(
            reader=reader,
            element=dc_element,
        )

    def _parse_element(
        self,
        reader: XmlReader,
        element: etree._Element,
    ) -> DeclarationConjointe:
        """
        Parse l'élément dtDictConjointes.
        """

        partie_dt = reader.find_one(
            "./ts:partieDT",
            element=element,
        )

        partie_dict = reader.find_one(
            "./ts:partieDICT",
            element=element,
        )

        return DeclarationConjointe(
            nom_signataire=reader.get_text(
                "./ts:nomDuSignataire",
                element=element,
            ),
            numero_consultation=reader.get_text(
                "./ts:noConsultationDuTeleservice",
                element=element,
            ),
            date_declaration=reader.get_text(
                "./ts:dateDeLaDeclaration",
                element=element,
            ),
            demande_dt=self._parse_dt(
                reader=reader,
                element=partie_dt,
            ),
            demande_dict=self._parse_dict(
                reader=reader,
                element=partie_dict,
            ),
        )

    def _parse_dt(
        self,
        reader: XmlReader,
        element: etree._Element | None,
    ) -> DemandeDT | None:
        """
        Parse la partie DT de la déclaration conjointe.
        """

        if element is None:
            return None

        return self._dt_parser.parse_element(
            reader=reader,
            element=element,
        )

    def _parse_dict(
        self,
        reader: XmlReader,
        element: etree._Element | None,
    ) -> DemandeDICT | None:
        """
        Parse la partie DICT de la déclaration conjointe.
        """

        if element is None:
            return None

        return self._dict_parser.parse_element(
            reader=reader,
            element=element,
        )
