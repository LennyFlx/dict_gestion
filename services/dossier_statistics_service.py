# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from qgis.core import QgsFeatureRequest, QgsProject, QgsVectorLayer
from qgis.PyQt.QtCore import QDate, QDateTime, QTime, Qt

from .dossier_config_service import DossiersConfigService


class DossierStatisticsService:
    """Calcule les statistiques de traitement des déclarations."""

    @staticmethod
    def counts():
        config = DossiersConfigService().load()

        if not config.database_enabled:
            raise ValueError("Enregistrement en base désactivé.")

        layer = QgsProject.instance().mapLayer(
            config.dossiers_layer_id
        )

        if not isinstance(layer, QgsVectorLayer) or not layer.isValid():
            raise ValueError("Couche de suivi indisponible.")

        if layer.fields().indexFromName("created_at") < 0:
            raise ValueError("Champ created_at introuvable.")

        if layer.subsetString().strip():
            raise ValueError("La couche de suivi est filtrée.")

        today = QDate.currentDate()

        month_start = QDate(today.year(), today.month(), 1)
        month_end = month_start.addMonths(1)

        def boundary(day):
            dt = QDateTime(day, QTime(0, 0))

            return dt.toOffsetFromUtc(
                dt.offsetFromUtc()
            ).toString(Qt.DateFormat.ISODate)

        expression = (
            f'"created_at" >= to_datetime(\'{boundary(month_start)}\') AND '
            f'"created_at" < to_datetime(\'{boundary(month_end)}\')'
        )

        request = QgsFeatureRequest()
        request.setFilterExpression(expression)
        request.setFlags(QgsFeatureRequest.Flag.NoGeometry)
        request.setSubsetOfAttributes(
            ["created_at"],
            layer.fields()
        )

        day_count = 0
        month_count = 0

        for feature in layer.getFeatures(request):
            created = feature["created_at"]

            if not isinstance(created, QDateTime):
                continue

            if not created.isValid():
                continue

            created_day = created.toLocalTime().date()

            if month_start <= created_day < month_end:
                month_count += 1

                if created_day == today:
                    day_count += 1

        return day_count, month_count