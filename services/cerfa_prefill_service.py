# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

import re
from datetime import date, datetime
from pathlib import Path

from ..services.config_service import ConfigService
from ..vendor.pypdf import PdfReader, PdfWriter

TEMPLATE_PATH = Path(__file__).resolve().parent.parent / "cerfa_template" / "cerfa_14435-04.pdf"


class CerfaPrefillService:
    """Préremplit une copie interactive du CERFA 14435*04."""

    def __init__(self):
        self._config_service = ConfigService()
        self.template_path = TEMPLATE_PATH

    def prefill(
        self,
        demande,
        exploitant=None,
        intersections=None,
        export_data=None,
        nb_pj=None,
        output_path=None,
    ):
        demande.reponse.validate_for_receipt()
        self._validate_template()

        exploitant = exploitant or {}
        intersections = intersections or []
        export_data = export_data or {}

        if output_path is None:
            output_path = self._default_output_path(demande)

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        values = self._build_field_values(
            demande=demande,
            exploitant=exploitant,
            intersections=intersections,
            export_data=export_data,
            nb_pj=nb_pj,
        )

        for field in ("Ref1", "Ref2"):
            if field in values:
                values[field] = (values[field], "", 0)

        reader = PdfReader(str(self.template_path))
        writer = PdfWriter()
        writer.clone_document_from_reader(reader)

        for page in writer.pages:
            writer.update_page_form_field_values(
                page,
                values,
                auto_regenerate=False,
            )

        with output_path.open("wb") as output:
            writer.write(output)

        return output_path

    def _build_field_values(
        self,
        demande,
        exploitant,
        intersections,
        export_data,
        nb_pj,
    ):
        """Construit les valeurs correspondant aux champs PDF."""

        today = date.today()
        values = {}

        config = self._config_service.load()

        # -------------------------------------------------
        # Type de demande
        # -------------------------------------------------
        type_demande = demande.type_demande

        for field, expected in (
            ("Recepisse_DT", "DT"),
            ("Recepisse_DICT", "DICT"),
            ("Recepisse_DC", "DC"),
        ):
            values[field] = "/Oui" if type_demande == expected else "/Off"

        # -------------------------------------------------
        # Destinataire
        # -------------------------------------------------
        self._add_text(values, "Denomination", demande.dec_denomination)
        self._add_text(values, "ComplementAdresse", demande.dec_complement_service)
        self._add_text(values, "LieuditBP", demande.dec_lieu_dit_bp)
        self._add_text(values, "CodePostal", demande.dec_cp)
        self._add_text(values, "Commune", demande.dec_commune)
        self._add_text(values, "Pays", demande.dec_pays)
        self._add_text(values, "NoVoie", demande.dec_voie)

        # -------------------------------------------------
        # Déclarant
        # -------------------------------------------------
        self._add_text(values, "NoGU", demande.no_teleservice)
        self._add_text(values, "NoAffaireDeclarant", demande.no_affaire)
        self._add_text(values, "Personne_Contacter", demande.dec_personne)

        self._add_text(values, "CommuneTravaux", demande.tvx_commune)
        self._add_text(values, "AdresseTravaux", demande.tvx_adresse)

        # -------------------------------------------------
        # Date de reception
        # -------------------------------------------------
        declaration_date = self._parse_date(getattr(demande, "date_declaration", None))

        if declaration_date:
            self._add_date(values, declaration_date, "Reception")

        self._add_date(values, today, "Recepisse")

        # -------------------------------------------------
        # Exploitant
        # -------------------------------------------------

        self._add_text(
            values,
            "RaisonSocialeExploitant",
            config.raison_sociale,
        )
        self._add_text(
            values,
            "ContactExploitant",
            config.personne_a_contacter,
        )
        self._add_text(
            values,
            "NoVoieExploitant",
            config.adresse,
        )
        self._add_text(
            values,
            "LieuditBPExploitant",
            config.lieu_dit_bp,
        )
        self._add_text(
            values,
            "CodePostalExploitant",
            config.code_postal,
        )
        self._add_text(
            values,
            "CommuneExploitant",
            config.commune,
        )
        self._add_phone(values, "TelExploitant", config.telephone_exp)
        self._add_phone(values, "FaxExploitant", config.fax)

        # -------------------------------------------------
        # Elements généraux de réponse^et emplacement réseaux
        # -------------------------------------------------
        concerne = demande.reponse.concerne
        values["Concerne"] = "/Oui" if concerne else "/Off"
        values["PasConcerne"] = "/Off" if concerne else "/Oui"

        if not concerne:
            self._add_text(values, "DistanceReseau", "5")  # TODO : A CONFIGURER
            values["PasClasseACase"] = "/Oui"
            values["BranchementsCase"] = "/Oui"
        else:
            values["PlansJoints"] = "/Oui"
            values["PasClasseACase"] = "/Oui"
            values["BranchementsCase"] = "/Oui"

            network_codes = list(dict.fromkeys(demande.reponse.intersections))

            for index, code in enumerate(network_codes[:3], start=1):
                self._add_text(
                    values,
                    f"CategorieReseau{index}",
                    code,
                )

            network_notes = []
            if network_codes[3:]:
                network_notes.append(
                    "Autres réseaux/ouvrages concernés : " + ", ".join(network_codes[3:])
                )
            self._add_text(values, "InfoReseau", "\n".join(network_notes))

            # Plan des folios
            self._add_text(values, "Ref1", demande.reponse.plans[0].reference)
            self._add_text(values, "Echelle1", demande.reponse.plans[0].echelle)

            self._add_date(values, today, "EditionPlan1")

            # Deuxième plan joint
            if len(demande.reponse.plans) > 1:
                self._add_text(values, "Ref2", demande.reponse.plans[1].reference)
                self._add_text(values, "Echelle2", demande.reponse.plans[1].echelle)
                self._add_date(values, today, "EditionPlan2")

        # -------------------------------------------------
        # Numéro dégradation
        # -------------------------------------------------
        self._add_phone(values, "TelEndommagement", config.tel_endommagement)

        # -------------------------------------------------
        # Responsable du dossier
        # -------------------------------------------------
        self._add_text(
            values,
            "NomResponsableDossier",
            config.resp_nom,
        )
        self._add_text(
            values,
            "DésignationService",
            config.resp_designation_service,
        )
        self._add_phone(values, "TelResponsableDossier", config.resp_tel)

        # -------------------------------------------------
        # Responsable du dossier
        # -------------------------------------------------
        self._add_text(values, "NomSignataire", config.nom_signataire)

        if nb_pj is not None:
            self._add_text(values, "NbPJ", str(nb_pj))

        return values

    @staticmethod
    def _add_text(values, field, value):
        value = CerfaPrefillService._clean(value)
        if value:
            values[field] = value

    @staticmethod
    def _add_phone(values, field, value):
        text = CerfaPrefillService._clean(value)
        compact = re.sub(r"[\s.()/-]+", "", text)
        french = re.fullmatch(r"(?:\+33|0033)0?([1-9][0-9]{8})", compact)
        if french:
            text = "0" + french[1]
        elif re.fullmatch(r"[0-9]{1,10}", compact):
            text = compact
        CerfaPrefillService._add_text(values, field, text)

    @staticmethod
    def _add_date(values, value, prefix):
        values[f"Jour{prefix}"] = value.strftime("%d")
        values[f"Mois{prefix}"] = value.strftime("%m")

        year_field = (
            "AnneeEdition1"
            if prefix == "EditionPlan1"
            else "AnneeEdition2"
            if prefix == "EditionPlan2"
            else f"Annee{prefix}"
        )
        values[year_field] = value.strftime("%Y")

    @staticmethod
    def _parse_date(value):
        if not value:
            return None

        if isinstance(value, datetime):
            return value.date()

        if isinstance(value, date):
            return value

        try:
            return datetime.fromisoformat(str(value).replace("Z", "+00:00")).date()
        except ValueError:
            return None

    @staticmethod
    def _clean(value):
        if value is None:
            return ""
        return str(value).strip()

    def _validate_template(self):
        if not self.template_path.is_file():
            raise FileNotFoundError(f"Modèle CERFA introuvable : {self.template_path}")

    def _default_output_path(self, demande):

        no_teleservice = self._clean(demande.no_teleservice)
        type_demande = self._clean(demande.type_demande)
        file_name = f"recepisse_{type_demande}_{no_teleservice}.pdf"

        return self.template_path.parent / file_name
