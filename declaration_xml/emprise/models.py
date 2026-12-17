# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Polygon:
    """
    Représente un polygone extrait d'une emprise GML.

    Les coordonnées sont stockées dans l'ordre
    défini par le document XML.
    """

    coordinates: list[list[float]] = field(default_factory=list)


@dataclass
class Emprise:
    """
    Représente l'emprise géographique d'une demande.

    Une emprise peut contenir plusieurs polygones.
    """

    srs_name: str | None = None
    epsg: str | None = None
    dimension: int | None = None
    surface: float | None = None
    polygons: list[Polygon] = field(default_factory=list)
