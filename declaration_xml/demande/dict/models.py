# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from dataclasses import dataclass

from ...emprise.models import Emprise
from ..models import (
    Calendrier,
    Emplacement,
    Signature,
    SouhaitRecepisse,
)


@dataclass
class DemandeDICT:
    executant_travaux: ExecutantTravaux | None = None
    emplacement: Emplacement | None = None
    emprise: Emprise | None = None
    souhait_recepisse: SouhaitRecepisse | None = None
    calendrier: Calendrier | None = None
    signature_executant: Signature | None = None
    numero_affaire: str | None = None
    numero_teleservice: str | None = None
    date_declaration: str | None = None


@dataclass
class ExecutantTravaux:
    denomination: str | None = None
    complement_service: str | None = None
    voie: str | None = None
    lieu_dit_bp: str | None = None
    code_postal: str | None = None
    commune: str | None = None
    pays: str | None = None
    nom_de_la_personne_a_contacter: str | None = None
    tel: str | None = None
    courriel: str | None = None
