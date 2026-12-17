# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from dataclasses import dataclass


@dataclass
class RecepisseConfig:
    """Informations utilisées pour préremplir le récépissé."""

    # Coordonnées de l'exploitant
    raison_sociale: str = ""
    personne_a_contacter: str = ""
    adresse: str = ""
    lieu_dit_bp: str = ""
    code_postal: str = ""
    commune: str = ""
    telephone_exp: str = ""
    fax: str = ""

    # Dommages aux ouvrages
    tel_endommagement: str = ""

    # Responsable du dossier
    resp_nom: str = ""
    resp_designation_service: str = ""
    resp_tel: str = ""

    # Signature
    nom_signataire: str = ""
