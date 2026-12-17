# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from ..declaration_xml.demande.dt.models import DemandeDT
from ..declaration_xml.detection.document_type import DocumentType
from ..mapper.emprise_mapper import EmpriseMapper
from ..mapper.models.demande import Demande


class DTMapper:
    @staticmethod
    def map(demande_dt: DemandeDT) -> Demande:

        emplacement = demande_dt.emplacement
        calendrier = demande_dt.calendrier
        souhait_recepisse = demande_dt.souhait_recepisse
        resp_projet = demande_dt.responsable_projet
        declarant = demande_dt.representant_responsable_projet
        emprise = EmpriseMapper.map(demande_dt.emprise)

        return Demande(
            type_demande=DocumentType.DT.value,
            no_affaire=demande_dt.numero_affaire,
            no_teleservice=demande_dt.numero_teleservice,
            date_declaration=demande_dt.date_declaration,
            emprise=emprise,
            tvx_adresse=(emplacement.adresse if emplacement else None),
            tvx_cp=(emplacement.cp if emplacement else None),
            tvx_commune=(emplacement.commune_principale if emplacement else None),
            tvx_code_insee=(emplacement.code_insee if emplacement else None),
            tvx_nature_travaux=(calendrier.nature_des_travaux if calendrier else []),
            tvx_description=(calendrier.decrivez_le_projet if calendrier else None),
            tvx_date_debut=(calendrier.date_debut if calendrier else None),
            tvx_duree=(calendrier.duree if calendrier else None),
            plan_taille=(souhait_recepisse.taille_des_plans if souhait_recepisse else None),
            plan_vector=(
                souhait_recepisse.souhait_de_plans_vectoriels if souhait_recepisse else None
            ),
            plan_format=(
                souhait_recepisse.format_des_plans_vectoriels if souhait_recepisse else None
            ),
            dec_denomination=(declarant.denomination if declarant else None),
            dec_complement_service=(declarant.complement_service if declarant else None),
            dec_voie=(declarant.voie if declarant else None),
            dec_lieu_dit_bp=(declarant.lieu_dit_bp if declarant else None),
            dec_cp=(declarant.code_postal if declarant else None),
            dec_commune=(declarant.commune if declarant else None),
            dec_pays=(resp_projet.pays if resp_projet else None),
            dec_personne=(declarant.personne_a_contacter if declarant else None),
            dec_tel=(declarant.tel if declarant else None),
            dec_email=(declarant.courriel if declarant else None),
        )
