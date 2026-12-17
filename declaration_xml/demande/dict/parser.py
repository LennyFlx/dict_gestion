# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from lxml import etree

from ...common.xml_reader import XmlReader
from .extractor import DICTExtractor
from .models import DemandeDICT


class DICTParser:
    """
    Parse une Déclaration d'Intention
    de Commencement de Travaux.
    """

    def __init__(
        self,
        extractor: DICTExtractor,
    ) -> None:
        self._extractor = extractor

    def parse(
        self,
        reader: XmlReader,
    ) -> DemandeDICT:
        """
        Parse une DICT depuis un document XML.
        """

        dict_element = reader.find_one("./ts:DICT")

        if dict_element is None:
            raise ValueError("Aucune DICT n'a été trouvée dans le document XML.")

        return self.parse_element(
            reader=reader,
            element=dict_element,
        )

    def parse_element(
        self,
        reader: XmlReader,
        element: etree._Element,
    ) -> DemandeDICT:
        """
        Parse un élément représentant une DICT.

        Cette méthode permet notamment
        de parser une partieDICT provenant
        d'une Déclaration Conjointe.
        """

        return self._extractor.extract(
            reader=reader,
            element=element,
        )
