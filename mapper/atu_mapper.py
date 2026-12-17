# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from ..declaration_xml.atu.models import DemandeATU
from ..declaration_xml.detection.document_type import DocumentType
from ..mapper.emprise_mapper import EmpriseMapper
from ..mapper.models.demande import Demande


class ATUMapper:
    @staticmethod
    def map(demande_atu: DemandeATU) -> Demande:

        emplacement = demande_atu.emplacement_duree_description
        declarant = demande_atu.executant_travaux
        emprise = EmpriseMapper.map(demande_atu.emprise)

        return Demande(
            type_demande=DocumentType.ATU.value,
            no_teleservice=demande_atu.numero_teleservice,
            date_declaration=demande_atu.date_declaration,
            emprise=emprise,
            tvx_adresse=(emplacement.adresse if emplacement else None),
            tvx_cp=(emplacement.code_postal if emplacement else None),
            tvx_commune=(emplacement.commune if emplacement else None),
            tvx_code_insee=(emplacement.code_insee if emplacement else None),
            tvx_description=(emplacement.description if emplacement else None),
            tvx_date_debut=(emplacement.date_debut if emplacement else None),
            tvx_duree=(emplacement.duree_travaux_demi_journee if emplacement else None),
            dec_denomination=(declarant.denomination if declarant else None),
            dec_voie=(declarant.voie if declarant else None),
            dec_cp=(declarant.code_postal if declarant else None),
            dec_commune=(declarant.commune if declarant else None),
            dec_personne=(declarant.nom_de_la_personne_a_contacter if declarant else None),
            dec_tel=(declarant.tel if declarant else None),
            dec_email=(declarant.courriel if declarant else None),
        )
