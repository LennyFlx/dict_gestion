# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from ..common.xml_reader import XmlReader
from .document_type import DocumentType


class DocumentDetector:
    """
    Détecte le type d'un dossier de consultation XML.

    Types pris en charge :

    - DT
    - DICT
    - DC
    - ATU
    """

    def detect(
        self,
        reader: XmlReader,
    ) -> DocumentType:
        """
        Détecte le type du document XML.

        Raises:
            ValueError:
                Si le type du document ne peut pas être déterminé.
        """

        if self._is_declaration_conjointe(reader):
            return DocumentType.DC

        if self._has_element(
            reader,
            "./ts:DT",
        ):
            return DocumentType.DT

        if self._has_element(
            reader,
            "./ts:DICT",
        ):
            return DocumentType.DICT

        if self._has_element(
            reader,
            "./ts:ATU",
        ):
            return DocumentType.ATU

        raise ValueError("Impossible de déterminer le type du document XML.")

    @staticmethod
    def _has_element(
        reader: XmlReader,
        xpath: str,
    ) -> bool:
        """
        Vérifie la présence d'un élément XML.
        """

        return reader.find_one(xpath) is not None

    def _is_declaration_conjointe(
        self,
        reader: XmlReader,
    ) -> bool:
        """
        Vérifie si le document est une
        Déclaration Conjointe.

        Une DC contient :

        dtDictConjointes
            ├── partieDT
            └── partieDICT
        """

        dc_element = reader.find_one("./ts:dtDictConjointes")

        if dc_element is None:
            return False

        has_dt = (
            reader.find_one(
                "./ts:partieDT",
                element=dc_element,
            )
            is not None
        )

        has_dict = (
            reader.find_one(
                "./ts:partieDICT",
                element=dc_element,
            )
            is not None
        )

        return has_dt and has_dict
