# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from ..declaration_xml.dc.models import DeclarationConjointe
from ..declaration_xml.detection.document_type import DocumentType
from ..mapper.emprise_mapper import EmpriseMapper
from ..mapper.models.demande import Demande


class DCMapper:
    @staticmethod
    def map(demande: DeclarationConjointe) -> Demande:

        # Les information présentes dans la PartieDICT du xml
        # servent de réference pour les DéclarationConjointe

        demande_dict = demande.demande_dict

        if demande.demande_dict is None:
            raise ValueError("La déclaration conjointe ne contient pas de partie DICT.")

        emplacement = demande_dict.emplacement
        calendrier = demande_dict.calendrier
        souhait_recepisse = demande_dict.souhait_recepisse
        declarant = demande_dict.executant_travaux
        emprise = EmpriseMapper.map(demande_dict.emprise)

        return Demande(
            type_demande=DocumentType.DC.value,
            no_teleservice=demande.numero_consultation,
            no_affaire=demande_dict.numero_affaire,
            date_declaration=demande.date_declaration,
            emprise=emprise,
            tvx_adresse=(emplacement.adresse if emplacement else None),
            tvx_cp=(emplacement.cp if emplacement else None),
            tvx_commune=(emplacement.commune_principale if emplacement else None),
            tvx_code_insee=(emplacement.code_insee if emplacement else None),
            tvx_nature_travaux=(calendrier.nature_des_travaux if calendrier else []),
            tvx_tech_utilisees=(calendrier.techniques_utilisees if calendrier else []),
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
            dec_pays=(declarant.pays if declarant else None),
            dec_personne=(declarant.nom_de_la_personne_a_contacter if declarant else None),
            dec_tel=(declarant.tel if declarant else None),
            dec_email=(declarant.courriel if declarant else None),
        )
