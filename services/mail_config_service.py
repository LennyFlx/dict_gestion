# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from typing import ClassVar

from qgis.PyQt.QtCore import QSettings


class MailConfigService:
    """Configuration des emails"""

    GROUP = "dict_gestion/mail"
    FIELDS: ClassVar[dict[str, tuple[str, str | int | bool]]] = {
        "enabled": ("mailEnabled", False),
        "sender": ("smtpMailExpediteur", ""),
        "host": ("smtpHost", ""),
        "port": ("smtpPort", 587),
        "username": ("smtpUsername", ""),
        "security": ("smtpSecurity", "starttls"),
        "password": ("smtpMotDePasse", ""),
        "subject": ("mailSubject", "Réponse %type_demande% — %no_teleservice%"),
        "body_attachments": (
            "mailBodyPJ",
            "Bonjour,\n\n"
            "Veuillez trouver en pièces jointes notre réponse à votre déclaration, "
            "accompagnée des documents associés.\n\n"
            "Nous restons à votre disposition pour tout complément d’information.\n\n"
            "Cordialement,\n\n"
            "%signature%",
        ),
        "body_link": (
            "mailBodyLink",
            "Bonjour,\n\n"
            "Notre réponse à votre déclaration et les documents associés sont "
            "disponibles au téléchargement à l’adresse suivante :\n\n"
            "%lien%\n\n"
            "%expiration%\n\n"
            "Nous vous invitons à télécharger et à conserver ces documents "
            "avant l’expiration du lien.\n\n"
            "Nous restons à votre disposition pour tout complément d’information.\n\n"
            "Cordialement,\n\n"
            "%signature%",
        ),
        "expiration": ("expirationLink", 7),
        "first_name": ("signaturePrenom", ""),
        "last_name": ("signatureNom", ""),
        "role": ("signatureFonction", ""),
        "company": ("signatureEntreprise", ""),
        "phone": ("signatureTel", ""),
        "image_url": ("signatureImgUrl", ""),
    }

    def __init__(self, settings=None):
        self.settings = settings if settings is not None else QSettings()

    def load(self):
        values = {}
        for field, (legacy, default) in self.FIELDS.items():
            value = self.settings.value(
                f"{self.GROUP}/{field}",
                self.settings.value(f"/DICT/{legacy}", default),
            )
            if field == "enabled":
                value = self.settings.value(f"{self.GROUP}/enabled", False, type=bool)
            elif field in ("port", "expiration"):
                try:
                    value = int(value)
                except (TypeError, ValueError):
                    value = default
                value = max(1, min(value, 65535 if field == "port" else 365))
            else:
                value = str(value or "")
            values[field] = value
        if values["security"] not in ("starttls", "ssl", "none"):
            values["security"] = "starttls"
        return values

    def save(self, values):
        for field in self.FIELDS:
            self.settings.setValue(f"{self.GROUP}/{field}", values[field])
        self.settings.sync()

    def reset(self):
        # Écrire les valeurs par défaut évite de réactiver les anciens réglages.
        self.save({field: default for field, (_, default) in self.FIELDS.items()})
