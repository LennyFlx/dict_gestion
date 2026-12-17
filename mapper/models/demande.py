# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from dataclasses import dataclass, field

from ...mapper.models.emprise import Emprise
from ...mapper.models.reponse import Reponse


@dataclass
class Demande:
    type_demande: str | None = None
    no_teleservice: str | None = None
    no_affaire: str | None = None
    date_declaration: str | None = None

    tvx_adresse: str | None = None
    tvx_cp: str | None = None
    tvx_commune: str | None = None
    tvx_code_insee: str | None = None
    tvx_nature_travaux: list[str] = field(default_factory=list)
    tvx_tech_utilisees: list[str] = field(default_factory=list)
    tvx_description: str | None = None
    tvx_date_debut: str | None = None
    tvx_duree: str | None = None

    plan_taille: str | None = None
    plan_vector: bool | None = None
    plan_format: str | None = None

    dec_denomination: str | None = None
    dec_complement_service: str | None = None
    dec_voie: str | None = None
    dec_lieu_dit_bp: str | None = None
    dec_cp: str | None = None
    dec_commune: str | None = None
    dec_pays: str | None = None
    dec_personne: str | None = None
    dec_tel: str | None = None
    dec_email: str | None = None

    emprise: Emprise | None = None

    reponse: Reponse = field(default_factory=Reponse)

    @property
    def vector_plan_format(self) -> str | None:
        value = (self.plan_format or "").strip().upper()
        if value in {"SHP", "SHAPE", "SHAPEFILE", "ESRI SHAPEFILE"}:
            return "SHP"
        return "DXF" if value == "DXF" else None

    @property
    def stardt_demande(self) -> bool:
        return (self.plan_format or "").strip().upper() == "STAR_DT"