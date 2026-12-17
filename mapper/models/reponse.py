# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from dataclasses import dataclass, field
from datetime import date


@dataclass
class PlanJoint:
    reference: str
    echelle: str | None = None
    date_edition: date | None = None
    sensible: bool | None = None
    prof_regl_mini: int | None = None
    materiau_reseau: str | None = None


@dataclass
class Reponse:
    # None : analyse non réalisée ou interrompue.
    # False : analyse terminée sans réseau détecté.
    # True : analyse terminée avec au moins un réseau détecté.
    concerne: bool | None = None
    intersections: list[str] = field(default_factory=list)

    # Informations de réponse
    distance_reseau: str | None = None
    pas_classe_a: bool | None = None
    branchements: bool | None = None

    # Documents joints
    plans: list[PlanJoint] = field(default_factory=list)
    nb_pieces_jointes: int | None = None

    # Dates
    date_reponse: date | None = None

    def validate_for_receipt(self) -> None:
        """Vérifie les préconditions de génération du récépissé."""
        if self.concerne is None:
            raise ValueError(
                "L'analyse des réseaux n'est pas terminée. "
                "Rechargez le XML après avoir vérifié la configuration."
            )

        if self.concerne and not self.plans:
            raise ValueError(
                "Des réseaux sont concernés, mais aucun plan "
                "exporté n'est associé à la réponse. "
                "Exportez les plans avant de générer le récépissé."
            )
