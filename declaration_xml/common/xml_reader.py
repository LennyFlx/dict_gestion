# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from pathlib import Path
from typing import Any, ClassVar

from lxml import etree


class XmlReader:
    SUPPORTED_TELESERVICE_NAMESPACES: ClassVar[set[str]] = {
        "http://www.reseaux-et-canalisations.gouv.fr/schema-teleservice/3.2",
        "http://www.reseaux-et-canalisations.gouv.fr/schema-teleservice/3.3",
    }

    def __init__(
        self,
        root: etree._Element,
        namespaces: dict[str, str],
    ) -> None:
        self._root = root
        self._namespaces = namespaces

    @classmethod
    def from_file(
        cls,
        file_path: str | Path,
        namespaces: dict[str, str],
    ) -> XmlReader:
        """
        Charge un fichier XML et retourne un XmlReader.
        """

        path = Path(file_path)

        if not path.is_file():
            raise FileNotFoundError(f"Le fichier XML est introuvable : {path}")

        try:
            parser = etree.XMLParser(
                resolve_entities=False,
                no_network=True,
                remove_blank_text=True,
            )

            tree = etree.parse(
                str(path),
                parser,
            )

        except etree.XMLSyntaxError as error:
            raise ValueError(f"Le fichier XML est invalide : {path}") from error

        root = tree.getroot()
        namespace = etree.QName(root).namespace

        if namespace not in cls.SUPPORTED_TELESERVICE_NAMESPACES:
            raise ValueError(
                f"Namespace du document XML non pris en charge : {namespace or '(absent)'}"
            )

        # Chaque document possède son propre mapping :
        # ne pas modifier le dictionnaire NAMESPACES partagé.
        document_namespaces = dict(namespaces)
        document_namespaces["ts"] = namespace

        return cls(
            root=root,
            namespaces=document_namespaces,
        )

    @property
    def root(self) -> etree._Element:
        """
        Retourne la racine du document XML.
        """

        return self._root

    def find_all(
        self,
        xpath: str,
        element: etree._Element | None = None,
    ) -> list[Any]:
        """
        Retourne tous les éléments correspondant à un XPath.
        """

        context = element if element is not None else self._root

        return context.xpath(
            xpath,
            namespaces=self._namespaces,
        )

    def find_one(
        self,
        xpath: str,
        element: etree._Element | None = None,
    ) -> Any | None:
        """
        Retourne le premier élément correspondant à un XPath.
        """

        results = self.find_all(
            xpath=xpath,
            element=element,
        )

        return results[0] if results else None

    def get_text(
        self,
        xpath: str,
        element: etree._Element | None = None,
        default: str | None = None,
    ) -> str | None:
        """
        Retourne le texte du premier élément correspondant à un XPath.
        """

        result = self.find_one(
            xpath=xpath,
            element=element,
        )

        if result is None:
            return default

        value = result.text if isinstance(result, etree._Element) else str(result)

        if value is None:
            return default

        value = value.strip()

        return value if value else default

    def get_texts(
        self,
        xpath: str,
        element: etree._Element | None = None,
    ) -> list[str]:
        """
        Retourne le texte de tous les éléments correspondant à un XPath.
        """

        results = self.find_all(
            xpath=xpath,
            element=element,
        )

        values: list[str] = []

        for result in results:
            value = result.text if isinstance(result, etree._Element) else str(result)

            if value is None:
                continue

            value = value.strip()

            if value:
                values.append(value)

        return values

    def get_bool(
        self,
        xpath: str,
        element: etree._Element | None = None,
        default: bool | None = None,
    ) -> bool | None:
        """
        Convertit une valeur XML en booléen.

        Valeurs acceptées :
        - true / 1
        - false / 0
        """

        value = self.get_text(
            xpath=xpath,
            element=element,
        )

        if value is None:
            return default

        normalized_value = value.lower()

        if normalized_value in {"true", "1"}:
            return True

        if normalized_value in {"false", "0"}:
            return False

        return default

    def get_attribute(
        self,
        attribute: str,
        element: etree._Element,
        default: str | None = None,
    ) -> str | None:
        """
        Retourne la valeur d'un attribut XML.
        """

        value = element.get(attribute)

        if value is None:
            return default

        value = value.strip()

        return value if value else default
