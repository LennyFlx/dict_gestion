# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from shapely.geometry import MultiPolygon
from shapely.geometry import Polygon as ShapelyPolygon
from shapely.geometry.base import BaseGeometry

from ..declaration_xml.emprise.models import Emprise as XmlEmprise
from ..mapper.models.emprise import Emprise


class EmpriseMapper:
    @staticmethod
    def map(emprise: XmlEmprise) -> Emprise:
        if not emprise.epsg:
            raise ValueError("L'emprise ne contient pas de code EPSG.")

        if not emprise.polygons:
            raise ValueError("L'emprise ne contient aucun polygone.")

        geometry = EmpriseMapper._build_geometry(emprise)

        return Emprise(
            epsg=f"EPSG:{emprise.epsg}",
            geometry=geometry,
        )

    @staticmethod
    def _build_geometry(
        emprise: XmlEmprise,
    ) -> BaseGeometry:

        polygons = [ShapelyPolygon(polygon.coordinates) for polygon in emprise.polygons]

        geometry = polygons[0] if len(polygons) == 1 else MultiPolygon(polygons)

        if not geometry.is_valid:
            raise ValueError("La géométrie de l'emprise est invalide.")

        return geometry
