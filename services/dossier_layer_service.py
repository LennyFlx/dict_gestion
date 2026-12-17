# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from qgis.core import (
    Qgis,
    QgsApplication,
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsExpression,
    QgsFeatureRequest,
    QgsGeometry,
    QgsProject,
    QgsVectorLayer,
    QgsVectorLayerUtils,
    QgsWkbTypes,
)
from qgis.PyQt.QtCore import QDate

from ..mapper.models.demande import Demande


class DossierLayerService:
    """Prépare et enregistre un dossier dans une couche du projet."""

    DIRECT_FIELDS = (
        "type_demande",
        "no_teleservice",
        "no_affaire",
        "dec_denomination",
        "dec_complement_service",
        "dec_voie",
        "dec_lieu_dit_bp",
        "dec_cp",
        "dec_commune",
        "dec_pays",
        "dec_personne",
        "dec_tel",
        "dec_email",
        "tvx_adresse",
        "tvx_cp",
        "tvx_commune",
        "tvx_code_insee",
        "tvx_description",
    )

    def prepare(
        self,
        layer_id: str,
        demande: Demande,
    ):
        """Vérifie la destination et prépare l'entité sans écrire."""
        layer = QgsProject.instance().mapLayer(layer_id)
        self._validate_layer(layer)

        if not demande.no_teleservice or not demande.no_teleservice.strip():
            raise ValueError("Le numéro de téléservice est absent.")

        if demande.type_demande not in {"DT", "DICT", "DC", "ATU"}:
            raise ValueError("Le type de demande est invalide.")

        demande.reponse.validate_for_receipt()

        login = QgsApplication.userLoginName().strip()
        if not login:
            raise ValueError("QGIS n'a pas pu déterminer l'utilisateur courant.")

        values = {name: getattr(demande, name) for name in self.DIRECT_FIELDS}

        duration = self._duration(demande.tvx_duree, half_days=demande.type_demande == "ATU")

        values.update(
            declaration_at=self._date(demande.date_declaration, "date de déclaration"),
            tvx_date_debut=self._date(demande.tvx_date_debut, "date de début des travaux"),
            tvx_duree=duration,
            tvx_nature=list(dict.fromkeys(demande.tvx_nature_travaux)),
            rep_concerne=demande.reponse.concerne,
            rep_reseaux=list(dict.fromkeys(demande.reponse.intersections)),
            traite_par=login,
        )

        fields = layer.fields()
        required = {"id", "created_at", "updated_at"} | set(values)
        missing = sorted(required - set(fields.names()))

        if missing:
            raise ValueError("Champs absents de la couche : " + ", ".join(missing))

        existing = self._find_existing(
            layer,
            demande.no_teleservice,
            demande.type_demande,
        )

        geometry = self._geometry(demande, layer)

        attributes = {fields.indexFromName(name): value for name, value in values.items()}

        if existing is None:
            # QGIS applique les valeurs par défaut de la couche/source,
            # notamment pour id et created_at.
            feature = QgsVectorLayerUtils.createFeature(layer, geometry, attributes)
        else:
            feature = existing
            feature.setGeometry(geometry)

            for index, value in attributes.items():
                feature.setAttribute(index, value)

        return layer, feature, existing is not None, attributes

    def save(self, layer, feature, updating, attributes) -> None:
        """Écrit puis demande à QGIS de valider les modifications."""
        self._validate_layer(layer)

        # Rechercher à nouveau avant l'écriture.
        existing = self._find_existing(
            layer,
            feature["no_teleservice"],
            feature["type_demande"],
        )

        if updating:
            if existing is None or existing.id() != feature.id():
                raise RuntimeError(
                    "Le dossier a changé depuis sa préparation. Relancez l'enregistrement."
                )
        elif existing is not None:
            raise RuntimeError(
                "Le dossier vient d'être ajouté à la couche. "
                "Relancez l'enregistrement pour le mettre à jour."
            )

        if not layer.startEditing():
            raise RuntimeError("Impossible de démarrer l'édition de la couche.")

        try:
            if updating:
                if not layer.changeAttributeValues(
                    feature.id(),
                    attributes,
                    skipDefaultValues=True,
                ):
                    raise RuntimeError("Impossible de modifier les attributs du dossier.")

                if not layer.changeGeometry(
                    feature.id(),
                    feature.geometry(),
                    skipDefaultValue=True,
                ):
                    raise RuntimeError("Impossible de modifier l'emprise du dossier.")
            elif not layer.addFeature(feature):
                raise RuntimeError("Impossible d'ajouter le dossier dans la couche.")
        except Exception as exc:
            # Aucune validation n'a encore été demandée.
            if not layer.rollBack():
                raise RuntimeError(
                    "L'écriture a échoué et QGIS n'a pas pu annuler "
                    "les modifications. Vérifiez la couche."
                ) from exc
            raise

        if not layer.commitChanges():
            errors = "\n".join(layer.commitErrors())
            raise RuntimeError(
                "QGIS n'a pas pu valider l'enregistrement.\n"
                f"{errors}\n"
                "Vérifiez la couche et résolvez les modifications "
                "en attente avant de réessayer."
            )

        layer.updateExtents()
        layer.triggerRepaint()

    @staticmethod
    def _validate_layer(layer) -> None:
        if not isinstance(layer, QgsVectorLayer) or not layer.isValid():
            raise ValueError("Sélectionnez une couche de dossiers valide dans la configuration.")

        if layer.isEditable():
            raise ValueError(
                "La couche des dossiers est déjà en mode édition. "
                "Enregistrez ou annulez ses modifications, puis "
                "quittez le mode édition avant de réessayer."
            )

        if layer.readOnly():
            raise ValueError("La couche des dossiers est en lecture seule.")

        if layer.subsetString().strip():
            raise ValueError(
                "Retirez le filtre de la couche des dossiers avant "
                "l'enregistrement : il pourrait masquer un dossier existant."
            )

        if QgsProject.instance().transactionMode() != Qgis.TransactionMode.Disabled:
            raise ValueError(
                "Cette première intégration nécessite le mode "
                "de transaction « Désactivé » dans les propriétés "
                "du projet, pour valider uniquement cette couche."
            )

        if layer.wkbType() != QgsWkbTypes.MultiPolygon:
            raise ValueError("La couche des dossiers doit être de type MultiPolygon 2D.")

        if layer.crs() != QgsCoordinateReferenceSystem("EPSG:2154"):
            raise ValueError("La couche des dossiers doit utiliser EPSG:2154.")

        capabilities = layer.dataProvider().capabilities()
        required = (
            Qgis.VectorProviderCapability.AddFeatures
            | Qgis.VectorProviderCapability.ChangeAttributeValues
            | Qgis.VectorProviderCapability.ChangeGeometries
        )

        if capabilities & required != required:
            raise ValueError(
                "La couche ne permet pas l'ajout et la modification "
                "des attributs et des géométries."
            )

    @staticmethod
    def _find_existing(layer, no_teleservice, type_demande):
        expression = (
            QgsExpression.createFieldEqualityExpression("no_teleservice", no_teleservice)
            + " AND "
            + QgsExpression.createFieldEqualityExpression("type_demande", type_demande)
        )

        request = QgsFeatureRequest().setFilterExpression(expression)
        request.setLimit(2)
        matches = list(layer.getFeatures(request))

        if len(matches) > 1:
            raise ValueError(
                "Plusieurs dossiers possèdent le même numéro "
                "de téléservice et le même type de demande. "
                "Corrigez les doublons avant de continuer."
            )

        return matches[0] if matches else None

    @staticmethod
    def _geometry(demande, layer):
        if demande.emprise is None:
            raise ValueError("L'emprise de la demande est absente.")

        source_crs = QgsCoordinateReferenceSystem(demande.emprise.epsg)
        if not source_crs.isValid():
            raise ValueError("Le SCR de l'emprise est invalide.")

        geometry = QgsGeometry.fromWkt(demande.emprise.geometry.wkt)

        if geometry.isNull() or geometry.isEmpty():
            raise ValueError("L'emprise est vide.")

        if source_crs != layer.crs():
            transform = QgsCoordinateTransform(
                source_crs,
                layer.crs(),
                QgsProject.instance().transformContext(),
            )
            result = geometry.transform(transform)

            if result != Qgis.GeometryOperationResult.Success:
                raise ValueError("Impossible de transformer l'emprise en EPSG:2154.")

        if not geometry.convertToMultiType():
            raise ValueError("Impossible de convertir l'emprise en MultiPolygon.")

        if geometry.wkbType() != QgsWkbTypes.MultiPolygon or not geometry.isGeosValid():
            raise ValueError("L'emprise doit être un MultiPolygon 2D valide.")

        return geometry

    @staticmethod
    def _date(value, label):
        if value is None or not str(value).strip():
            return None

        if isinstance(value, datetime):
            parsed = value.date()
        elif isinstance(value, date):
            parsed = value
        else:
            text = str(value).strip()
            parsed = None

            try:
                parsed = datetime.fromisoformat(text).date()
            except ValueError:
                for pattern in ("%d/%m/%Y", "%Y%m%d"):
                    try:
                        parsed = datetime.strptime(text, pattern).date()
                        break
                    except ValueError:
                        continue

            if parsed is None:
                raise ValueError(f"Format invalide pour la {label} : {text}")

        return QDate(parsed.year, parsed.month, parsed.day)

    @staticmethod
    def _duration(value, *, half_days=False):
        """Retourne la durée en jours pour la persistance, sans modifier la demande."""
        if value is None or not str(value).strip():
            return None

        try:
            duration = Decimal(str(value).strip().replace(",", "."))
        except InvalidOperation as exc:
            raise ValueError("La durée des travaux est invalide.") from exc

        if not duration.is_finite() or duration < 0:
            raise ValueError("La durée des travaux doit être positive ou nulle.")

        if half_days:
            duration /= 2

        converted = float(duration)
        if converted == float("inf"):
            raise ValueError("La durée des travaux est trop grande.")

        return converted
