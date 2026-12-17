# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

import os
from datetime import datetime
from urllib.parse import urlparse

from qgis.core import QgsApplication, QgsTask
from qgis.PyQt import QtWidgets, uic
from qgis.PyQt.QtWidgets import QMessageBox

from ..services.mail_config_service import MailConfigService
from .mail import send_mail_smtp
from .template_variables import render_mail_body, render_subject

FORM_CLASS, _ = uic.loadUiType(os.path.join(os.path.dirname(__file__), "mail_dialog_ui.ui"))


class MailInfos:
    def __init__(self, destinataire, sujet, fichiers, sizes, contenu="", variables=None):
        self.destinataire = destinataire
        self.sujet = sujet
        self.contenu = contenu
        self.variables = dict(variables or {})
        self.fichiers = fichiers  # liste de chemins de fichiers

        self.__model = 0  # 0: pièces-jointes, 1: lien de téléchargement

        self.sizes = sizes  # liste de tailles de fichiers


class MailDialog(FORM_CLASS, QtWidgets.QDialog):
    def __init__(self, mailInfos, parent=None):
        super().__init__(parent)
        self.setupUi(self)
        self.mailInfos = mailInfos
        self.config = MailConfigService().load()
        self._sending = False
        self._task = None

        self.toLineEdit.setText(mailInfos.destinataire)
        self.subjectLineEdit.setText(
            render_subject(mailInfos.sujet, mailInfos.variables, now=datetime.now())
        )

        self.attachmentsTableWidget.setColumnWidth(0, 550)  # Colonne "Nom du fichier"
        self.attachmentsTableWidget.setColumnWidth(1, 80)  # Colonne "Taille"

        sp = QtWidgets.QStyle.StandardPixmap.SP_DialogApplyButton
        icon_paste = self.style().standardIcon(sp)

        self.pasteButton.setIcon(icon_paste)
        self.pasteButton.clicked.connect(lambda: self.cloudLinkLineEdit.paste())
        self.setup_templates()

        if not mailInfos.fichiers or len(mailInfos.fichiers) == 0:
            self.attachmentsInfoLabel.setText("Aucune pièce jointe")
            self.attachmentsInfoLabel.setStyleSheet("font-weight: bold;")
            self.attachmentsTableWidget.hide()
        else:
            for i, fichier in enumerate(mailInfos.fichiers):
                taille = mailInfos.sizes[i]
                taille = int(taille / 1024)  # en Ko
                nom_fichier = os.path.basename(fichier)
                self.attachmentsInfoLabel.hide()
                self.attachmentsTableWidget.insertRow(i)
                self.attachmentsTableWidget.setItem(i, 0, QtWidgets.QTableWidgetItem(nom_fichier))
                self.attachmentsTableWidget.setItem(
                    i, 1, QtWidgets.QTableWidgetItem(f"{taille} Ko")
                )

        self.cancelButton.clicked.connect(self.reject)
        self.sendButton.clicked.connect(self.send_mail)

    def setup_templates(self):
        # Remplit le QComboBox avec les modèles et connecte le signal
        self.templateComboBox.clear()
        self.templateComboBox.addItem("Modèle avec pièces-jointes", 0)
        self.templateComboBox.addItem("Modèle avec lien de téléchargement", 1)

        modele_pj = self.config["body_attachments"]
        modele_link = self.config["body_link"]

        max_size = 20 * 1024 * 1024  # 20 MB
        sizes_sum = sum(self.mailInfos.sizes)

        templateComboBoxModel = self.templateComboBox.model()
        item_pj = templateComboBoxModel.item(0)

        if sizes_sum > max_size:
            self.bodyTextEdit.setPlainText(modele_link if modele_link else "")
            self.templateComboBox.setCurrentIndex(1)
            self.__model = 1
            item_pj.setEnabled(False)
        else:
            self.bodyTextEdit.setPlainText(modele_pj if modele_pj else "")
            self.templateComboBox.setCurrentIndex(0)
            self.__model = 0

        self.templateComboBox.currentIndexChanged.connect(self.on_template_changed)
        self.on_template_changed(self.templateComboBox.currentIndex())

    def on_template_changed(self, index):
        # Met à jour le corps du mail en fonction du modèle sélectionné
        modele_pj = self.config["body_attachments"]
        modele_link = self.config["body_link"]

        if index == 0:
            self.bodyTextEdit.setPlainText(modele_pj if modele_pj else "")
            self.cloudLinkLabel.hide()
            self.cloudLinkLineEdit.hide()
            self.attachmentsTableWidget.show()
            self.pasteButton.hide()
            self.__model = 0
        elif index == 1:
            self.bodyTextEdit.setPlainText(modele_link if modele_link else "")
            self.cloudLinkLabel.show()
            self.cloudLinkLineEdit.show()
            self.pasteButton.show()
            self.attachmentsTableWidget.hide()
            self.__model = 1

    def send_mail(self):
        if not MailConfigService().load()["enabled"]:
            QMessageBox.warning(
                self, "Email", "L'envoi d'emails est désactivé dans la configuration."
            )
            return
        if self._sending:
            return
        expediteur = self.config["sender"]
        serveur_smtp = self.config["host"]
        port = self.config["port"]

        # Validation des paramètres SMTP
        if not all([expediteur, serveur_smtp]):
            QMessageBox.critical(
                self,
                "Erreur",
                "Les paramètres SMTP sont incomplets. Vérifiez la configuration dans les paramètres.",
            )
            return

        destinataire = self.toLineEdit.text().strip()
        if not destinataire:
            QMessageBox.warning(self, "Destinataire", "Renseignez le destinataire.")
            return
        sujet = self.subjectLineEdit.text()
        contenu = self.bodyTextEdit.toPlainText()

        lien_cloud = self.cloudLinkLineEdit.text().strip()

        fichiers = self.mailInfos.fichiers if self.__model == 0 else []
        sizes = self.mailInfos.sizes
        max_size = 20 * 1024 * 1024  # 20 MB

        if sum(sizes) > max_size and len(fichiers) > 0:
            QtWidgets.QMessageBox.critical(
                self,
                "Erreur",
                "La taille totale des pièces jointes dépasse 20 MB.",
            )
            return

        if self.__model == 1:
            parsed = urlparse(lien_cloud)
            if parsed.scheme != "https" or not parsed.netloc:
                QtWidgets.QMessageBox.critical(
                    self,
                    "Erreur",
                    "Le lien de partage est vide ou n'est pas valide.",
                )
                return

        mdp = self.config["password"]
        if not mdp:
            QMessageBox.warning(
                self, "SMTP", "Renseignez le mot de passe dans la configuration Email."
            )
            return

        contenu_html = render_mail_body(
            contenu,
            self.mailInfos.variables,
            self.config,
            now=datetime.now(),
            share_url=lien_cloud if self.__model == 1 else "",
        )

        def send(task):
            send_mail_smtp(
                expediteur,
                mdp,
                destinataire,
                sujet,
                contenu_html,
                serveur_smtp,
                port,
                fichiers,
                use_html=True,
                security=self.config["security"],
                username=self.config["username"],
            )
            return True

        self._sending = True
        self.sendButton.setEnabled(False)
        self.cancelButton.setEnabled(False)
        self._task = QgsTask.fromFunction(
            "Envoi du courriel DICT",
            send,
            on_finished=self._on_sent,
        )
        QgsApplication.taskManager().addTask(self._task)

    def _on_sent(self, exception, result=None):
        self._sending = False
        self._task = None
        self.sendButton.setEnabled(True)
        self.cancelButton.setEnabled(True)
        if exception is not None or not result:
            QMessageBox.critical(
                self, "Erreur", f"Échec de l'envoi : {exception or 'envoi interrompu'}"
            )
            return
        QMessageBox.information(self, "Succès", "Courriel envoyé !")
        self.accept()

    def reject(self):
        if not self._sending:
            super().reject()

    def closeEvent(self, event):
        if self._sending:
            event.ignore()
        else:
            super().closeEvent(event)
