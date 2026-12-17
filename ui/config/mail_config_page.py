# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

import re
from datetime import datetime
from html import escape

from qgis.core import QgsApplication, QgsTask
from qgis.PyQt import sip
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QGroupBox,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QTextBrowser,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ...mail.mail import send_mail_smtp
from ...mail.template_variables import VARIABLES, render_mail_body, render_subject
from ...services.mail_config_service import MailConfigService


class MailTemplateWidget(QWidget):
    """Bloc repliable pour modifier un modèle de message."""

    def __init__(self, title, parent=None):
        super().__init__(parent)
        self.setObjectName("mailTemplateRow")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        self.expand_button = QToolButton()
        self.expand_button.setText(title)
        self.expand_button.setCheckable(True)
        self.expand_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.expand_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.expand_button.setToolTip("Afficher ou masquer ce modèle de message")
        layout.addWidget(self.expand_button)
        self.details = QWidget()
        self.details_layout = QVBoxLayout(self.details)
        self.details_layout.setContentsMargins(20, 8, 0, 4)
        self.edit = QPlainTextEdit()
        self.edit.setMinimumHeight(140)
        self.edit.setAccessibleName(title)
        self.details_layout.addWidget(self.edit)
        layout.addWidget(self.details)
        self.expand_button.toggled.connect(self.set_expanded)
        self.set_expanded(False)

    def set_expanded(self, expanded):
        self.expand_button.setChecked(expanded)
        self.expand_button.setArrowType(
            Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow
        )
        self.details.setVisible(expanded)


class MailConfigPage(QScrollArea):
    """Édition des paramètres partagés avec la fenêtre de rédaction."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.service = MailConfigService()
        self.widgets = {}
        self._variables_dialog = None
        self._test_buttons = []
        self._test_task = None
        self.setObjectName("mailConfigPage")
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.viewport().setObjectName("mailConfigViewport")
        content = QWidget()
        content.setObjectName("mailConfigContent")
        layout = QVBoxLayout(content)
        self.setWidget(content)

        heading = QLabel("Email")
        heading.setObjectName("mailHeading")
        layout.addWidget(heading)
        description = QLabel(
            "Configurez le serveur d'envoi, les modèles de message et votre signature."
        )
        description.setWordWrap(True)
        layout.addWidget(description)

        self.enabled_check = QCheckBox("Activer l'envoi d'emails")
        self.widgets["enabled"] = self.enabled_check
        layout.addSpacing(12)
        layout.addWidget(self.enabled_check)
        layout.addSpacing(12)

        smtp = QGroupBox("Serveur SMTP")
        form = QFormLayout(smtp)
        layout.addWidget(smtp)
        for field, label in (
            ("sender", "Adresse expéditeur"),
            ("host", "Serveur"),
            ("username", "Nom de connexion SMTP"),
        ):
            self.widgets[field] = QLineEdit()
            form.addRow(label, self.widgets[field])
        self.widgets["username"].setPlaceholderText("Adresse expéditeur utilisée si vide")
        self.widgets["username"].setToolTip(
            "Nom du compte utilisé pour se connecter au serveur SMTP, généralement votre adresse email. "
            "Renseignez ce champ uniquement si votre fournisseur exige un nom de connexion différent de l'adresse expéditeur."
        )
        port = QSpinBox()
        port.setRange(1, 65535)
        self.widgets["port"] = port
        form.addRow("Port", port)
        security = QComboBox()
        for label, value in (
            ("STARTTLS", "starttls"),
            ("SSL/TLS", "ssl"),
            ("Sans chiffrement", "none"),
        ):
            security.addItem(label, value)
        self.widgets["security"] = security
        form.addRow("Sécurité", security)
        password = QLineEdit()
        password.setEchoMode(QLineEdit.EchoMode.Password)
        self.widgets["password"] = password
        form.addRow("Mot de passe", password)

        self.test_button = QPushButton("Envoyer un email de test")
        self.test_button.setToolTip(
            "Envoie un message à l'adresse expéditeur avec les paramètres saisis, sans les enregistrer."
        )
        self.test_button.clicked.connect(lambda: self.send_test_email())
        self._test_buttons.append(self.test_button)
        form.addRow(self.test_button)

        subject_group = QGroupBox("Objet du mail")
        subject_form = QFormLayout(subject_group)
        subject_edit = QLineEdit()
        self.widgets["subject"] = subject_edit
        subject_form.addRow("Objet", subject_edit)
        subject_hint = QLabel(
            "Commun aux deux modèles. Les variables du dossier et %date_envoi% "
            "sont disponibles ; %signature%, %lien% et %expiration% sont réservées au corps du message."
        )
        subject_hint.setWordWrap(True)
        subject_form.addRow(subject_hint)
        subject_variables_button = QPushButton("Variables disponibles…")
        subject_variables_button.setAutoDefault(False)
        subject_variables_button.clicked.connect(self.show_variables)
        subject_form.addRow(subject_variables_button)
        layout.addWidget(subject_group)

        templates = QGroupBox("Modèles de message")
        templates_layout = QVBoxLayout(templates)
        variables_button = QPushButton("Variables disponibles…")
        variables_button.setAutoDefault(False)
        variables_button.setToolTip(
            "Consulter les variables utilisables dans les modèles de message"
        )
        variables_button.clicked.connect(self.show_variables)
        templates_layout.addWidget(variables_button, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(templates)
        for field, label in (
            ("body_attachments", "Avec pièces jointes"),
            ("body_link", "Avec lien"),
        ):
            section = MailTemplateWidget(label, templates)
            self.widgets[field] = section.edit
            templates_layout.addWidget(section)
            test_button = QPushButton("Envoyer un test de ce modèle")
            test_button.setAutoDefault(False)
            test_button.setToolTip(
                "Envoie le texte en cours et votre signature à l’adresse expéditeur, "
                "avec des données fictives, sans pièce jointe et sans enregistrer les modifications."
            )
            test_button.clicked.connect(
                lambda checked=False, template_field=field: self.send_test_email(template_field)
            )
            self._test_buttons.append(test_button)
            section.details_layout.addWidget(test_button)
            if field == "body_link":
                expiration = QSpinBox()
                expiration.setRange(1, 365)
                expiration.setSuffix(" jours")
                self.widgets["expiration"] = expiration
                expiration_form = QFormLayout()
                expiration_form.addRow("Validité du lien", expiration)
                section.details_layout.addLayout(expiration_form)
                help_text = "La durée indiquée ne règle pas l'expiration sur le service de partage."
                help_label = QLabel(help_text)
                help_label.setWordWrap(True)
                section.details_layout.addWidget(help_label)

        signature = QGroupBox("Signature")
        form = QFormLayout(signature)
        layout.addWidget(signature)
        for field, label in (
            ("first_name", "Prénom"),
            ("last_name", "Nom"),
            ("role", "Fonction"),
            ("company", "Entreprise"),
            ("phone", "Téléphone"),
            ("image_url", "URL du logo"),
        ):
            self.widgets[field] = QLineEdit()
            form.addRow(label, self.widgets[field])
        layout.addStretch()
        self._settings_groups = (smtp, subject_group, templates, signature)
        self.enabled_check.toggled.connect(self._update_enabled)
        self.load()

    def show_variables(self):
        if self._variables_dialog is None:
            dialog = QDialog(self)
            dialog.setWindowTitle("Variables des modèles de message")
            dialog.resize(640, 480)
            layout = QVBoxLayout(dialog)
            browser = QTextBrowser()
            browser.setOpenExternalLinks(False)
            parts = [
                "<h3>Variables disponibles</h3>",
                "<p>Pour l’objet : variables du dossier et %date_envoi%. "
                "%signature%, %lien% et %expiration% sont réservées au corps du message.</p>",
                "<p>Écrivez ces variables dans vos modèles : elles seront remplacées "
                "lors de l’envoi. Une information absente du dossier sera laissée vide.</p>",
            ]
            for link_only, heading in (
                (False, "Dans les deux modèles"),
                (True, "Uniquement dans le modèle avec lien"),
            ):
                parts.append(f"<h4>{heading}</h4><table cellpadding='6'>")
                for name, description, restricted in VARIABLES:
                    if restricted == link_only:
                        parts.append(
                            f"<tr><td><code>%{escape(name)}%</code></td>"
                            f"<td>{escape(description)}</td></tr>"
                        )
                parts.append("</table>")
            browser.setHtml("".join(parts))
            layout.addWidget(browser)
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
            buttons.button(QDialogButtonBox.StandardButton.Close).setText("Fermer")
            buttons.rejected.connect(dialog.close)
            layout.addWidget(buttons)
            self._variables_dialog = dialog
        self._variables_dialog.show()
        self._variables_dialog.raise_()
        self._variables_dialog.activateWindow()

    def load(self):
        for field, value in self.service.load().items():
            widget = self.widgets[field]
            if isinstance(widget, QCheckBox):
                widget.setChecked(value)
            elif isinstance(widget, QComboBox):
                widget.setCurrentIndex(widget.findData(value))
            elif isinstance(widget, QSpinBox):
                widget.setValue(value)
            elif isinstance(widget, QPlainTextEdit):
                widget.setPlainText(value)
            else:
                widget.setText(value)

        self._update_enabled()

    def _update_enabled(self):
        enabled = self.enabled_check.isChecked()
        for group in self._settings_groups:
            group.setEnabled(enabled)
        for button in self._test_buttons:
            button.setEnabled(enabled and self._test_task is None)

    def values(self):
        values = {}
        for field, widget in self.widgets.items():
            if isinstance(widget, QCheckBox):
                value = widget.isChecked()
            elif isinstance(widget, QComboBox):
                value = widget.currentData()
            elif isinstance(widget, QSpinBox):
                value = widget.value()
            elif isinstance(widget, QPlainTextEdit):
                value = widget.toPlainText()
            else:
                value = widget.text() if field == "password" else widget.text().strip()
            values[field] = value
        return values

    def save(self):
        self.service.save(self.values())

    def _test_message(self, config, template_field):
        if template_field is None:
            return (
                "DICT — Test de la configuration SMTP",
                "Bonjour,\n\nCet email de test confirme le fonctionnement de votre configuration SMTP dans DICT.",
                False,
            )
        now = datetime.now()
        values = {
            "type_demande": "DICT",
            "no_teleservice": "TEST-2026-001",
            "no_affaire": "AFFAIRE-EXEMPLE",
            "declarant": "Entreprise Exemple",
            "adresse_travaux": "12 rue des Exemples",
            "commune_travaux": "Manosque",
        }
        with_link = template_field == "body_link"
        body = render_mail_body(
            config[template_field],
            values,
            config,
            now=now,
            share_url="https://example.org/documents-test" if with_link else "",
        )
        title = "avec lien" if with_link else "avec pièces jointes"
        subject = render_subject(config["subject"], values, now=now)
        return f"[TEST — {title}] {subject}", body, True

    def send_test_email(self, template_field=None):
        if not self.enabled_check.isChecked() or self._test_task is not None:
            return

        config = self.values()
        sender = config["sender"]
        if not re.fullmatch(r"[^\s@,;<>]+@[^\s@,;<>]+", sender):
            QMessageBox.warning(self, "Email de test", "Renseignez une adresse expéditeur valide.")
            return
        if not config["host"]:
            QMessageBox.warning(self, "Email de test", "Renseignez le serveur SMTP.")
            return

        password = config["password"]
        if not password:
            QMessageBox.warning(
                self, "Email de test", "Renseignez le mot de passe dans la configuration Email."
            )
            return

        subject, body, use_html = self._test_message(config, template_field)

        def send(task):
            send_mail_smtp(
                expediteur=sender,
                mdp=password,
                destinataire=sender,
                sujet=subject,
                contenu=body,
                use_html=use_html,
                host=config["host"],
                port=config["port"],
                security=config["security"],
                username=config["username"],
            )
            return sender

        self._test_task = QgsTask.fromFunction(
            "Envoi de l'email de test DICT",
            send,
            on_finished=self._on_test_finished,
        )
        self._update_enabled()
        QgsApplication.taskManager().addTask(self._test_task)

    def _on_test_finished(self, exception, result=None):
        # La fenêtre de configuration peut avoir été fermée pendant l'envoi.
        if sip.isdeleted(self):
            return
        self._test_task = None
        self._update_enabled()
        if not self.isVisible():
            return
        if exception is not None or not result:
            message = QMessageBox(self)
            message.setIcon(QMessageBox.Icon.Critical)
            message.setWindowTitle("Email de test")
            message.setText("Impossible d’envoyer l’email de test.")
            message.setDetailedText(str(exception or "Envoi interrompu"))
            message.exec()
            return
        QMessageBox.information(self, "Email de test", f"Email de test envoyé à {result}.")

    def reset(self):
        self.service.reset()
        self.load()
