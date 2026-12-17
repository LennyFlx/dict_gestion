# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

import re

from lxml import etree

from ..common.xml_reader import XmlReader
from .models import Emprise, Polygon


class EmpriseExtractor:
    """
    Extrait une emprise géographique depuis un élément XML.
    """

    def extract(
        self,
        reader: XmlReader,
        element: etree._Element,
    ) -> Emprise | None:
        """
        Extrait une emprise depuis un élément parent.

        Exemple :

        partieDT
            └── emprise

        ou :

        partieDICT
            └── emprise
        """

        emprise_element = reader.find_one(
            "./ts:emprise",
            element=element,
        )

        if emprise_element is None:
            return None

        return self._extract_emprise(reader, emprise_element)

    def _extract_emprise(
        self,
        reader: XmlReader,
        emprise_element: etree._Element,
    ) -> Emprise:
        """
        Extrait les données complètes d'une emprise.
        """

        geometry_element = reader.find_one(
            "./ts:geometrie",
            element=emprise_element,
        )

        if geometry_element is None:
            return Emprise(surface=self._get_surface(reader, emprise_element))

        srs_name = reader.get_attribute(
            "srsName",
            geometry_element,
        )

        dimension = self._get_dimension(reader, geometry_element)

        return Emprise(
            srs_name=srs_name,
            epsg=self._extract_epsg(srs_name),
            dimension=dimension,
            surface=self._get_surface(reader, emprise_element),
            polygons=self._extract_polygons(reader, geometry_element),
        )

    def _get_surface(
        self,
        reader: XmlReader,
        emprise_element: etree._Element,
    ) -> float | None:
        """
        Récupère la surface déclarée dans l'emprise.
        """

        surface = reader.get_text(
            "./ts:surface",
            element=emprise_element,
        )

        if surface is None:
            return None

        try:
            return float(surface)

        except ValueError:
            return None

    def _get_dimension(
        self,
        reader: XmlReader,
        geometry_element: etree._Element,
    ) -> int | None:
        """
        Récupère la dimension spatiale.
        """

        value = reader.get_attribute(
            "srsDimension",
            geometry_element,
        )

        if value is None:
            return None

        try:
            return int(value)

        except ValueError:
            return None

    def _extract_epsg(
        self,
        srs_name: str | None,
    ) -> int | None:
        """
        Extrait le code EPSG depuis le srsName.

        Exemples :

        EPSG:4326
        urn:ogc:def:crs:EPSG::4326
        http://www.opengis.net/def/crs/EPSG/0/4326
        """

        if not srs_name:
            return None

        match = re.search(
            r"(\d+)$",
            srs_name,
        )

        if match is None:
            return None

        return int(match.group(1))

    def _extract_polygons(
        self,
        reader: XmlReader,
        geometry_element: etree._Element,
    ) -> list[Polygon]:
        """
        Extrait tous les polygones présents dans la géométrie.
        """

        polygon_elements = reader.find_all(
            ".//gml:Polygon",
            element=geometry_element,
        )

        return [
            self._extract_polygon(
                reader,
                polygon_element,
            )
            for polygon_element in polygon_elements
        ]

    def _extract_polygon(
        self,
        reader: XmlReader,
        polygon_element: etree._Element,
    ) -> Polygon:
        """
        Extrait les coordonnées d'un polygone.
        """

        coordinates = self._extract_coordinates(
            reader,
            polygon_element,
        )

        return Polygon(
            coordinates=coordinates,
        )

    def _extract_coordinates(
        self,
        reader: XmlReader,
        polygon_element: etree._Element,
    ) -> list[list[float]]:
        """
        Extrait les coordonnées du LinearRing extérieur.

        Supporte :
        - gml:posList
        - gml:coordinates
        """

        pos_list = reader.get_text(
            ("./gml:exterior/gml:LinearRing/gml:posList"),
            element=polygon_element,
        )

        if pos_list is not None:
            return self._parse_pos_list(
                reader,
                polygon_element,
                pos_list,
            )

        coordinates = reader.get_text(
            ("./gml:exterior/gml:LinearRing/gml:coordinates"),
            element=polygon_element,
        )

        if coordinates is not None:
            return self._parse_coordinates(
                coordinates,
            )

        return []

    def _get_coordinates_dimension(
        self,
        reader: XmlReader,
        polygon_element: etree._Element,
    ) -> int:
        """
        Détermine la dimension des coordonnées.

        La dimension peut être définie directement
        sur le posList.
        """

        pos_list_element = reader.find_one(
            ("./gml:exterior/gml:LinearRing/gml:posList"),
            element=polygon_element,
        )

        if pos_list_element is None:
            return 2

        dimension = reader.get_attribute(
            "srsDimension",
            pos_list_element,
        )

        if dimension is None:
            return 2

        try:
            return int(dimension)

        except ValueError:
            return 2

    def _parse_pos_list(
        self,
        reader: XmlReader,
        polygon_element: etree._Element,
        value: str,
    ) -> list[list[float]]:
        """
        Parse une géométrie utilisant gml:posList.
        """

        dimension = self._get_coordinates_dimension(
            reader,
            polygon_element,
        )

        values = self._parse_values(
            value,
        )

        if not values:
            return []

        if len(values) % dimension != 0:
            return []

        return [
            values[index : index + dimension]
            for index in range(
                0,
                len(values),
                dimension,
            )
        ]

    @staticmethod
    def _parse_coordinates(
        value: str,
    ) -> list[list[float]]:
        """
        Parse une géométrie utilisant gml:coordinates.

        Exemple :

        5.87,43.75 5.88,43.76

        Devient :

        [
            [5.87, 43.75],
            [5.88, 43.76],
        ]
        """

        coordinates: list[list[float]] = []

        try:
            for point in value.split():
                values = point.split(",")

                coordinates.append([float(item) for item in values])

        except ValueError:
            return []

        return coordinates

    @staticmethod
    def _parse_values(
        value: str,
    ) -> list[float]:
        """
        Transforme une chaîne de coordonnées
        en valeurs numériques.
        """

        try:
            return [float(item) for item in value.split()]

        except ValueError:
            return []
