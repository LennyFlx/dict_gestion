# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Emplacement:
    adresse: str | None = None
    cp: str | None = None
    commune_principale: str | None = None
    code_insee: str | None = None


@dataclass
class Calendrier:
    nature_des_travaux: list[str] = field(default_factory=list)
    decrivez_le_projet: str | None = None
    techniques_utilisees: list[str] = field(default_factory=list)
    emploi_de_techniques_sans_tranchees: str | None = None
    date_debut: str | None = None
    duree: str | None = None


@dataclass
class ResponsableProjet:
    denomination: str | None = None
    numero_siret: str | None = None
    pays: str | None = None


@dataclass
class RepresentantResponsableProjet:
    denomination: str | None = None
    complement_service: str | None = None
    numero: str | None = None
    voie: str | None = None
    lieu_dit_bp: str | None = None
    code_postal: str | None = None
    commune: str | None = None
    personne_a_contacter: str | None = None
    tel: str | None = None
    fax: str | None = None
    courriel: str | None = None


@dataclass
class SouhaitRecepisse:
    taille_des_plans: str | None = None
    couleur_des_plans: str | None = None
    souhait_de_plans_vectoriels: str | None = None
    format_des_plans_vectoriels: str | None = None


@dataclass
class Signature:
    nom_du_signataire: str | None = None
    nombre_pages_jointes: str | None = None
