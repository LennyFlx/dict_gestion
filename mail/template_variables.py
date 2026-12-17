# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

"""Variables des modèles : aide commune et rendu HTML."""

import re
from datetime import timedelta
from html import escape

# Identifiant, description, réservé au modèle avec lien.
VARIABLES = (
    ("signature", "Signature configurée dans l’onglet Email", False),
    ("type_demande", "Type de déclaration : DT, DICT, DC ou ATU", False),
    ("no_teleservice", "Numéro de téléservice de la déclaration", False),
    ("no_affaire", "Référence de l’affaire indiquée par le déclarant", False),
    ("declarant", "Nom ou raison sociale du déclarant", False),
    ("adresse_travaux", "Adresse des travaux", False),
    ("commune_travaux", "Commune des travaux", False),
    ("date_envoi", "Date de l’envoi au format JJ/MM/AAAA", False),
    ("lien", "Lien de téléchargement saisi dans la fenêtre d’envoi", True),
    ("expiration", "Phrase indiquant la date et l’heure d’expiration calculées", True),
)


def dossier_variables(demande):
    return {
        "type_demande": demande.type_demande or "",
        "no_teleservice": demande.no_teleservice or "",
        "no_affaire": demande.no_affaire or "",
        "declarant": demande.dec_denomination or "",
        "adresse_travaux": demande.tvx_adresse or "",
        "commune_travaux": demande.tvx_commune or "",
    }


def _render_body(text, values, *, signature, link, expiration):
    """Échappe le texte et les valeurs ; seuls les fragments prévus sont du HTML."""
    replacements = {
        f"%{name}%": escape(str(values.get(name) or "")).replace("\n", "<br>")
        for name, _, _ in VARIABLES
    }
    replacements.update(
        {
            "%signature%": signature,
            "%lien%": link,
            "%expiration%": expiration,
        }
    )
    pattern = "|".join(re.escape(token) for token in replacements)
    return re.sub(
        pattern,
        lambda match: replacements[match.group()],
        escape(text).replace("\n", "<br>"),
    )


def _with_send_date(values, now):
    return {**values, "date_envoi": now.strftime("%d/%m/%Y")}


def render_mail_body(text, values, config, *, now, share_url=""):
    """Prépare le corps HTML du message réel ou de test."""
    signature = _get_signature_html(
        config["first_name"],
        config["last_name"],
        config["role"],
        config["company"],
        config["phone"],
        _transform_share_link(config["image_url"]),
    )
    link = expiration = ""
    if share_url:
        safe_url = escape(share_url, quote=True)
        link = f'<a href="{safe_url}" style="color: #0066cc;">{safe_url}</a>'
        expiry = (now + timedelta(days=config["expiration"])).strftime("%d/%m/%Y à %H:%M")
        expiration = f"Ce lien expirera le <b>{expiry}</b>"

    return _render_body(
        text,
        _with_send_date(values, now),
        signature=signature,
        link=link,
        expiration=expiration,
    )


def render_subject(text, values, *, now):
    """Remplace les variables du dossier dans un objet en texte brut."""
    values = _with_send_date(values, now)
    names = [name for name, _, link_only in VARIABLES if not link_only and name != "signature"]
    pattern = "|".join(re.escape(f"%{name}%") for name in names)
    rendered = re.sub(pattern, lambda match: str(values.get(match.group()[1:-1]) or ""), text)
    return rendered.replace("\r", " ").replace("\n", " ").strip()


def _get_signature_html(prenom="", nom="", fonction="", entreprise="", tel="", img_src=""):
    prenom, nom, fonction, entreprise, tel, img_src = (
        escape(str(value or ""), quote=True)
        for value in (prenom, nom, fonction, entreprise, tel, img_src)
    )
    return f"""
     <br><br>
     <div style="font-family: Arial, sans-serif; font-size: 14px; color: #333;">
         <table cellpadding="0" cellspacing="0" border="0">
             <tr>
                 <td style="padding-right: 15px; vertical-align: top;">
                     <img src="{img_src}" alt="Logo" style="width: 80px; height: auto;"/>
                 </td>
                 <td style="vertical-align: top;">
                     <strong style="font-size: 16px; display: block; margin-bottom: 8px;">{prenom} {nom}</strong>
                     <span style="color: #666; display: block; margin-bottom: 4px;">{fonction}</span>
                     <span style="color: #666; display: block; margin-bottom: 4px;">{entreprise}</span>
                     <span style="color: #666; display: block;">Téléphone : {tel}</span>
                 </td>
             </tr>
         </table>
     </div>
     """


def _transform_share_link(share_link):
    if not share_link:
        return None

    # Google Drive
    google_pattern = r"/file/d/([a-zA-Z0-9-_]+)/"
    google_match = re.search(google_pattern, share_link)
    if google_match:
        file_id = google_match.group(1)
        return f"https://drive.google.com/uc?export=view&id={file_id}"

    # Dropbox
    if "dropbox.com" in share_link:
        if "?dl=0" in share_link:
            # Ancien format Dropbox
            return share_link.replace("?dl=0", "?raw=1")
        elif "/scl/fi/" in share_link:
            # Nouveau format Dropbox avec rlkey
            if "dl=0" in share_link:
                direct_link = share_link.replace("dl=0", "dl=1")
            else:
                direct_link = share_link + ("&dl=1" if "?" in share_link else "?dl=1")

            if "raw=" not in direct_link:
                direct_link = direct_link.replace("dl=1", "raw=1")

            return direct_link
