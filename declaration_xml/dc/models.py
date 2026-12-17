# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from dataclasses import dataclass

from ..demande.dict.models import DemandeDICT
from ..demande.dt.models import DemandeDT


@dataclass(frozen=True)
class DeclarationConjointe:
    """
    Représente une Déclaration Conjointe DT / DICT.
    """

    nom_signataire: str | None
    numero_consultation: str | None
    date_declaration: str | None
    demande_dt: DemandeDT | None
    demande_dict: DemandeDICT | None
