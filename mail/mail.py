# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

import mimetypes
import re
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import getaddresses
from html import unescape
from pathlib import Path


def send_mail_smtp(
    expediteur,
    mdp,
    destinataire,
    sujet,
    contenu,
    host,
    port,
    fichiers=None,
    use_html=False,
    security="starttls",
    username=None,
    authenticate=True,
):
    """Envoie un message ; les erreurs remontent à la fenêtre de rédaction."""
    if security not in ("starttls", "ssl", "none"):
        raise ValueError("Mode de sécurité SMTP inconnu.")
    recipients = [address for _, address in getaddresses([destinataire.replace(";", ",")])]
    if not recipients or any("@" not in address for address in recipients):
        raise ValueError("Renseignez une adresse de destinataire valide.")
    msg = EmailMessage()
    msg["From"] = expediteur
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = sujet
    if use_html:
        plain = re.sub(r"<br\s*/?>", "\n", contenu, flags=re.I)
        msg.set_content(unescape(re.sub(r"<[^>]+>", "", plain)))
        msg.add_alternative(contenu, subtype="html")
    else:
        msg.set_content(contenu)

    for fichier in fichiers or []:
        path = Path(fichier)
        mime, encoding = mimetypes.guess_type(path.name)
        maintype, subtype = (mime if mime and not encoding else "application/octet-stream").split(
            "/", 1
        )
        msg.add_attachment(
            path.read_bytes(), maintype=maintype, subtype=subtype, filename=path.name
        )

    context = ssl.create_default_context()
    connection = (
        smtplib.SMTP_SSL(host, port, timeout=30, context=context)
        if security == "ssl"
        else smtplib.SMTP(host, port, timeout=30)
    )
    with connection as smtp:
        if security == "starttls":
            smtp.starttls(context=context)
        if authenticate:
            smtp.login(username or expediteur, mdp)
        refused = smtp.send_message(msg, to_addrs=recipients)
        if refused:
            raise RuntimeError(
                "Certains destinataires ont été refusés. Vérifiez avant de renvoyer le message."
            )
