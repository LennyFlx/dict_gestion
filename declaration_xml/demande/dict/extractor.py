# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from lxml import etree

from ...common.xml_reader import XmlReader
from ...emprise.extractor import EmpriseExtractor
from ..models import (
    Calendrier,
    Emplacement,
    Signature,
    SouhaitRecepisse,
)
from .models import DemandeDICT, ExecutantTravaux


class DICTExtractor:
    """
    Extrait la partie DICT d'un dossier de consultation.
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
    ) -> DemandeDICT:
        """
        Extrait l'ensemble des informations
        de la partie DICT.
        """

        return DemandeDICT(
            executant_travaux=self._extract_executant_travaux(reader, element),
            emplacement=self._extract_emplacement(reader, element),
            emprise=self._emprise_extractor.extract(reader, element),
            souhait_recepisse=self._extract_souhait_recepisse(reader, element),
            calendrier=self._extract_calendrier(reader, element),
            signature_executant=self._extract_signature_executant(reader, element),
            numero_affaire=reader.get_text(
                "./ts:noAffaireDeLexecutantDesTravaux",
                element=element,
            ),
            numero_teleservice=reader.get_text(
                "./ts:noConsultationDuTeleservice",
                element=element,
            ),
            date_declaration=reader.get_text(
                "./ts:dateDeLaDeclaration",
                element=element,
            ),
        )

    def _extract_executant_travaux(
        self,
        reader: XmlReader,
        dict_element: etree._Element,
    ) -> ExecutantTravaux | None:
        """
        Extrait l'exécutant des travaux.
        """

        element = reader.find_one(
            "./ts:executantDesTravaux",
            element=dict_element,
        )

        if element is None:
            return None

        return ExecutantTravaux(
            denomination=reader.get_text(
                "./ts:denomination",
                element=element,
            ),
            complement_service=reader.get_text(
                "./ts:complementService",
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

    def _extract_emplacement(
        self,
        reader: XmlReader,
        dict_element: etree._Element,
    ) -> Emplacement | None:
        """
        Extrait l'emplacement des travaux.
        """

        element = reader.find_one(
            "./ts:emplacementDesTravaux",
            element=dict_element,
        )

        if element is None:
            return None

        return Emplacement(
            adresse=reader.get_text(
                "./ts:adresse",
                element=element,
            ),
            cp=reader.get_text(
                "./ts:CP",
                element=element,
            ),
            commune_principale=reader.get_text(
                "./ts:communePrincipale",
                element=element,
            ),
            code_insee=reader.get_text(
                "./ts:codeINSEE",
                element=element,
            ),
        )

    def _extract_souhait_recepisse(
        self,
        reader: XmlReader,
        dict_element: etree._Element,
    ) -> SouhaitRecepisse | None:
        """
        Extrait le souhait de récepissé.
        """

        element = reader.find_one(
            "./ts:souhaitsPourLeRecepisse",
            element=dict_element,
        )

        if element is None:
            return None

        recep = reader.find_one(
            "./ts:modeReceptionElectronique",
            element=element,
        )

        if recep is None:
            return None

        return SouhaitRecepisse(
            taille_des_plans=reader.get_text(
                "./ts:tailleDesPlans",
                element=recep,
            ),
            couleur_des_plans=reader.get_text(
                "./ts:couleurDesPlans",
                element=recep,
            ),
            souhait_de_plans_vectoriels=reader.get_text(
                "./ts:souhaitDePlansVectoriels",
                element=recep,
            ),
            format_des_plans_vectoriels=reader.get_text(
                "./ts:formatDesPlansVectoriels",
                element=recep,
            ),
        )

    def _extract_calendrier(
        self,
        reader: XmlReader,
        dict_element: etree._Element,
    ) -> Calendrier | None:
        """
        Extrait les informations du calendrier
        des travaux.
        """

        element = reader.find_one(
            "./ts:travauxEtLeurCalendrier",
            element=dict_element,
        )

        if element is None:
            return None

        return Calendrier(
            nature_des_travaux=reader.get_texts(
                "./ts:natureDesTravaux",
                element=element,
            ),
            decrivez_le_projet=reader.get_text(
                "./ts:decrivezLesTravaux",
                element=element,
            ),
            techniques_utilisees=reader.get_texts(
                "./ts:techniquesUtilisees",
                element=element,
            ),
            emploi_de_techniques_sans_tranchees=reader.get_text(
                "./ts:emploiDeTechniquesSansTranchees",
                element=element,
            ),
            date_debut=reader.get_text(
                "./ts:datePrevuePourLeCommencementDesTravaux",
                element=element,
            ),
            duree=reader.get_text(
                "./ts:dureeDuChantierEnJours",
                element=element,
            ),
        )

    def _extract_signature_executant(
        self,
        reader: XmlReader,
        dict_element: etree._Element,
    ) -> Signature | None:
        """
        Extrait la signature de l'exécutant des travaux.
        """

        element = reader.find_one(
            "./ts:signatureDeLExecutantDesTravauxOuDeSonRepresentant",
            element=dict_element,
        )

        if element is None:
            return None

        return Signature(
            nom_du_signataire=reader.get_text(
                "./ts:nomDuSignataire",
                element=element,
            ),
            nombre_pages_jointes=reader.get_text(
                "./ts:nombrePagesJointes",
                element=element,
            ),
        )
