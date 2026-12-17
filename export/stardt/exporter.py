# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from pathlib import Path

from lxml import etree

from .catalog import Catalog
from .datatypes import (
    is_measure,
    normalize_measure,
    normalize_value,
    property_items,
)


STAR_NS = "http://cnig.gouv.fr/star-dt/core"
GML_NS = "http://www.opengis.net/gml/3.2"
XLINK_NS = "http://www.w3.org/1999/xlink"

NSMAP = {
    "star-dt": STAR_NS,
    "gml": GML_NS,
    "xlink": XLINK_NS,
}


class GmlExporter:
    """Générateur de fichiers GML StaR-DT."""

    def __init__(self):
        self.catalog = Catalog()

        self.root = etree.Element(
            f"{{{STAR_NS}}}StaR-DT",
            nsmap=NSMAP,
        )

        self.root.set(f"{{{GML_NS}}}id", "export_stardt")

    @staticmethod
    def _element(parent, name, value=None, namespace=STAR_NS):
        """Ajoute un élément XML."""

        element = etree.SubElement(
            parent,
            f"{{{namespace}}}{name}",
        )

        if value is not None:
            element.text = str(value)

        return element

    def _reference(self, parent, prop, code):
        """Ajoute une référence vers une valeur normalisée."""

        values = self.catalog.values(prop)

        value = next(
            (item for item in values if item["code"] == code),
            None,
        )

        if value is None:
            raise ValueError(
                f"Valeur invalide pour {prop['name']} : {code}"
            )

        element = self._element(parent, prop["name"])

        element.set(
            f"{{{XLINK_NS}}}href",
            f"{value['code_space'].rstrip('/')}/{code}",
        )

    def _geometry(self, parent, value):
        """Ajoute une géométrie GML en Lambert-93."""

        # Compatibilité avec nos premiers tests.
        if isinstance(value, (list, tuple)):
            value = {
                "type": "LineString",
                "coordinates": value,
            }

        geometry_type = value["type"]
        coordinates = value["coordinates"]

        if geometry_type == "Point":
            if len(coordinates) != 1:
                raise ValueError(
                    "Un point doit contenir une seule coordonnée."
                )

        elif geometry_type == "LineString":
            if len(coordinates) < 2:
                raise ValueError(
                    "Une ligne doit contenir au moins deux points."
                )

        else:
            raise ValueError(
                f"Géométrie GML non prise en charge : {geometry_type}"
            )

        geometry = self._element(parent, "geometrie")

        gml_geometry = self._element(
            geometry,
            geometry_type,
            namespace=GML_NS,
        )

        feature_id = parent.get(f"{{{GML_NS}}}id")

        gml_geometry.set(
            f"{{{GML_NS}}}id",
            f"{feature_id}_geom",
        )

        gml_geometry.set(
            "srsName",
            "urn:ogc:def:crs:EPSG::2154",
        )

        gml_geometry.set("srsDimension", "2")

        if geometry_type == "Point":
            x, y = coordinates[0]

            self._element(
                gml_geometry,
                "pos",
                f"{x} {y}",
                namespace=GML_NS,
            )

        elif geometry_type == "LineString":
            positions = " ".join(
                f"{x} {y}"
                for x, y in coordinates
            )

            self._element(
                gml_geometry,
                "posList",
                positions,
                namespace=GML_NS,
            )

    def _write_property(self, feature, prop, value):
        """Sérialise une occurrence d'une propriété."""

        name = prop["name"]

        if name == "reseau":
            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    "Identifiant du réseau invalide."
                )

            element = self._element(feature, name)

            element.set(
                f"{{{XLINK_NS}}}href",
                f"#{value}",
            )

        elif name == "geometrie":
            self._geometry(feature, value)

        elif prop.get("code_list"):
            self._reference(feature, prop, value)

        elif is_measure(prop):
            self._measure(feature, prop, value)

        elif (
                prop.get("target")
                or prop.get("inline_type")
                or prop.get("geometry_family")
        ):
            raise ValueError(
                f"Propriété complexe non prise en charge : {name}"
            )

        else:
            value = normalize_value(prop, value)

            if isinstance(value, bool):
                value = "true" if value else "false"

            self._element(feature, name, value)

    def add_feature(self, class_name, feature_id, attributes):
        """Ajoute un objet StaR-DT à la collection."""

        definition = self.catalog.get_class(class_name)

        if definition["abstract"]:
            raise ValueError(
                f"La classe {class_name} est abstraite."
            )

        properties = self.catalog.properties(class_name)

        property_names = {
            prop["name"]
            for prop in properties
        }

        unknown = set(attributes) - property_names

        if unknown:
            raise ValueError(
                f"Attributs StaR-DT inconnus : "
                f"{', '.join(sorted(unknown))}"
            )

        member = etree.Element(f"{{{STAR_NS}}}member")

        feature = self._element(member, class_name)

        feature.set(
            f"{{{GML_NS}}}id",
            feature_id,
        )

        for prop in properties:
            name = prop["name"]
            value = attributes.get(name)

            # Une géométrie représente une seule propriété,
            # même si elle contient une liste de coordonnées.
            if name == "geometrie" and value is not None:
                value = [value]

            items = property_items(prop, value)

            for item in items:
                self._write_property(
                    feature,
                    prop,
                    item,
                )

        self.root.append(member)

    def _measure(self, parent, prop, value):
        """Ajoute une mesure accompagnée de son unité."""

        if not isinstance(value, dict):
            raise ValueError(
                f"Une mesure structurée est attendue "
                f"pour {prop['name']}."
            )

        measure = normalize_measure(
            prop,
            value["value"],
            value["unit"],
        )

        element = self._element(
            parent,
            prop["name"],
            measure["value"],
        )

        element.set("uom", measure["unit"])

    def save(self, path):
        """Enregistre le document GML."""

        path = Path(path)

        tree = etree.ElementTree(self.root)

        tree.write(
            str(path),
            encoding="UTF-8",
            xml_declaration=True,
            pretty_print=True,
        )

        return path