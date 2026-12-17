# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from lxml import etree

from ..common.xml_reader import XmlReader
from ..demande.dict.models import ExecutantTravaux
from ..emprise.extractor import EmpriseExtractor
from .models import DemandeATU, EmplacementDureeDescription


class ATUExtractor:
    """
    Extrait la partie ATU d'un dossier de consultation.
    """

    def __init__(
        self,
        emprise_extractor: EmpriseExtractor,
    ) -> None:
        self._emprise_extractor = emprise_extractor

    def extract(
        self,
        reader: XmlReader,
        element: etree._Element,
    ) -> DemandeATU:
        """
        Extrait l'ensemble des informations
        de la partie ATU.
        """

        return DemandeATU(
            executant_travaux=self._extract_executant_travaux(
                reader,
                element,
            ),
            emprise=self._emprise_extractor.extract(
                reader,
                element,
            ),
            emplacement_duree_description=(
                self._extract_emplacement_duree_description(
                    reader,
                    element,
                )
            ),
            nom_signataire=reader.get_text(
                "./ts:nomDuSignataire",
                element=element,
            ),
            numero_teleservice=reader.get_text(
                "./ts:noConsultationDuTeleservice",
                element=element,
            ),
            date_declaration=reader.get_text(
                "./ts:date",
                element=element,
            ),
        )

    def _extract_executant_travaux(
        self,
        reader: XmlReader,
        atu_element: etree._Element,
    ) -> ExecutantTravaux | None:
        """
        Extrait la personne ordonnant les travaux urgents.
        """

        element = reader.find_one(
            "./ts:personneOrdonnantLesTravauxUrgents",
            element=atu_element,
        )

        if element is None:
            return None

        return ExecutantTravaux(
            denomination=reader.get_text(
                "./ts:nom",
                element=element,
            ),
            complement_service=reader.get_text(
                "./ts:complementDAdresse",
                element=element,
            ),
            voie=reader.get_text(
                "./ts:voie",
                element=element,
            ),
            code_postal=reader.get_text(
                "./ts:codePostal",
                element=element,
            ),
            commune=reader.get_text(
                "./ts:commune",
                element=element,
            ),
            pays=reader.get_text(
                "./ts:pays",
                element=element,
            ),
            nom_de_la_personne_a_contacter=reader.get_text(
                "./ts:nomDeLaPersonneAContacter",
                element=element,
            ),
            tel=reader.get_text(
                "./ts:tel",
                element=element,
            ),
            courriel=reader.get_text(
                "./ts:courriel",
                element=element,
            ),
        )

    def _extract_emplacement_duree_description(
        self,
        reader: XmlReader,
        atu_element: etree._Element,
    ) -> EmplacementDureeDescription | None:
        """
        Extrait l'emplacement, la durée et la description
        des travaux urgents.
        """

        element = reader.find_one(
            "./ts:travauxEmplacementDureeDescription",
            element=atu_element,
        )

        if element is None:
            return None

        return EmplacementDureeDescription(
            adresse=reader.get_text(
                "./ts:adresse",
                element=element,
            ),
            code_postal=reader.get_text(
                "./ts:codePostal",
                element=element,
            ),
            code_insee=reader.get_text(
                "./ts:codeINSEE",
                element=element,
            ),
            commune=reader.get_text(
                "./ts:commune",
                element=element,
            ),
            date_debut=reader.get_text(
                "./ts:dateDebutDesTravaux",
                element=element,
            ),
            duree_travaux_demi_journee=reader.get_text(
                "./ts:dureeTravauxDemiJournees",
                element=element,
            ),
            description=reader.get_text(
                "./ts:travauxEtMoyensMisEnOeuvre",
                element=element,
            ),
        )
