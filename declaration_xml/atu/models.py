# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from dataclasses import dataclass

from ..demande.dict.models import ExecutantTravaux
from ..emprise.models import Emprise


@dataclass
class DemandeATU:
    executant_travaux: ExecutantTravaux | None = None
    emprise: Emprise | None = None
    emplacement_duree_description: EmplacementDureeDescription | None = None
    nom_signataire: str | None = None
    numero_teleservice: str | None = None
    date_declaration: str | None = None


@dataclass
class EmplacementDureeDescription:
    adresse: str | None
    code_postal: str | None
    code_insee: str | None
    commune: str | None
    date_debut: str | None
    duree_travaux_demi_journee: str | None
    description: str | None = None
