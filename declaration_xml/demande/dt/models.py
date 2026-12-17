# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from dataclasses import dataclass

from ...emprise.models import Emprise
from ..models import (
    Calendrier,
    Emplacement,
    RepresentantResponsableProjet,
    ResponsableProjet,
    Signature,
    SouhaitRecepisse,
)


@dataclass
class DemandeDT:
    responsable_projet: ResponsableProjet | None = None
    representant_responsable_projet: RepresentantResponsableProjet | None = None
    emplacement: Emplacement | None = None
    emprise: Emprise | None = None
    souhait_recepisse: SouhaitRecepisse | None = None
    calendrier: Calendrier | None = None
    signature_resp_projet: Signature | None = None
    numero_affaire: str | None = None
    numero_teleservice: str | None = None
    date_declaration: str | None = None
