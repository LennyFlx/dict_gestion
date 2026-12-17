# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from lxml import etree

from ...common.xml_reader import XmlReader
from .extractor import DTExtractor
from .models import DemandeDT


class DTParser:
    """
    Parse une Déclaration de Travaux.
    """

    def __init__(
        self,
        extractor: DTExtractor,
    ) -> None:
        self._extractor = extractor

    def parse(
        self,
        reader: XmlReader,
    ) -> DemandeDT:
        """
        Parse une DT depuis un document XML.
        """

        dt_element = reader.find_one("./ts:DT")

        if dt_element is None:
            raise ValueError("Aucune déclaration DT n'a été trouvée dans le document XML.")

        return self.parse_element(
            reader=reader,
            element=dt_element,
        )

    def parse_element(
        self,
        reader: XmlReader,
        element: etree._Element,
    ) -> DemandeDT:
        """
        Parse un élément représentant une DT.

        Cette méthode permet notamment
        de parser une partieDT provenant
        d'une Déclaration Conjointe.
        """

        return self._extractor.extract(
            reader=reader,
            element=element,
        )
