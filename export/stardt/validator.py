# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname

from lxml import etree


SCHEMAS_PATH = (
    Path(__file__).resolve().parents[2]
    / "resources"
    / "stardt"
    / "schemas"
)

GML_NS = "http://www.opengis.net/gml/3.2"
XLINK_NS = "http://www.w3.org/1999/xlink"
STAR_NS = "http://cnig.gouv.fr/star-dt/core"


class LocalSchemaResolver(etree.Resolver):
    """Résout localement les dépendances des schémas XSD."""

    def resolve(self, url, public_id, context):
        parsed = urlsplit(url)

        if parsed.scheme in {"http", "https"}:
            path = (
                SCHEMAS_PATH
                / parsed.netloc
                / parsed.path.lstrip("/")
            )
        elif parsed.scheme == "file":
            path = Path(url2pathname(parsed.path))
        else:
            path = Path(url)

        path = path.resolve()

        if not path.is_relative_to(SCHEMAS_PATH.resolve()):
            raise OSError(
                f"Ressource externe non autorisée : {url}"
            )

        if not path.is_file():
            raise FileNotFoundError(
                f"Schéma XSD introuvable : {path}"
            )

        return self.resolve_filename(str(path), context)


class GmlValidator:
    """Validation des fichiers GML StaR-DT."""

    def __init__(self):
        schemas = list(SCHEMAS_PATH.rglob("StaRDT.xsd"))

        if len(schemas) != 1:
            raise RuntimeError(
                "Le schéma principal StaRDT.xsd "
                "est absent ou présent plusieurs fois."
            )

        parser = etree.XMLParser(
            no_network=True,
            resolve_entities=False,
            load_dtd=False,
        )

        parser.resolvers.add(LocalSchemaResolver())

        document = etree.parse(str(schemas[0]), parser)

        self.schema = etree.XMLSchema(document)

    def validate(self, path: str | Path) -> list[str]:
        """Retourne les erreurs détectées dans le GML."""

        parser = etree.XMLParser(
            no_network=True,
            resolve_entities=False,
            load_dtd=False,
        )

        try:
            document = etree.parse(str(path), parser)
        except (etree.XMLSyntaxError, OSError) as exc:
            return [str(exc)]

        if not self.schema.validate(document):
            return [
                f"Ligne {error.line} : {error.message}"
                for error in self.schema.error_log
            ]

        return self._validate_references(document)

    @staticmethod
    def _validate_references(document) -> list[str]:
        """Vérifie les identifiants et références internes."""

        errors = []
        identifiers = {}

        for element in document.iter():
            identifier = element.get(f"{{{GML_NS}}}id")

            if identifier is None:
                continue

            if identifier in identifiers:
                errors.append(
                    f"Identifiant dupliqué : {identifier}"
                )

            identifiers[identifier] = element

        for element in document.iter():
            href = element.get(f"{{{XLINK_NS}}}href")

            if not href or not href.startswith("#"):
                continue

            target = href[1:]

            if target not in identifiers:
                errors.append(
                    f"Référence interne introuvable : {href}"
                )
                continue

            if element.tag == f"{{{STAR_NS}}}reseau":
                target_element = identifiers[target]

                if target_element.tag != (
                    f"{{{STAR_NS}}}ReseauUtilite"
                ):
                    errors.append(
                        f"Réseau de rattachement invalide : {href}"
                    )

        return errors