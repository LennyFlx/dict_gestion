# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from lxml import etree

from ..common.xml_reader import XmlReader
from .extractor import ATUExtractor
from .models import DemandeATU


class ATUParser:
    """
    Parse une Attestation de Travaux Urgents.
    """

    def __init__(
        self,
        extractor: ATUExtractor,
    ) -> None:
        self._extractor = extractor

    def parse(
        self,
        reader: XmlReader,
    ) -> DemandeATU:
        """
        Parse une ATU depuis un document XML.
        """

        atu_element = reader.find_one("./ts:ATU")

        if atu_element is None:
            raise ValueError("Aucune ATU n'a été trouvée dans le document XML.")

        return self.parse_element(
            reader=reader,
            element=atu_element,
        )

    def parse_element(
        self,
        reader: XmlReader,
        element: etree._Element,
    ) -> DemandeATU:
        """
        Parse un élément représentant une ATU.
        """

        return self._extractor.extract(
            reader=reader,
            element=element,
        )
