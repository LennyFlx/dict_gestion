# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from pathlib import Path

from datetime import datetime
from uuid import uuid4

from qgis.core import QgsProject

from .config import StarDTConfig
from .service import StarDTExportService


class StarDTResponseService:
    """Gestion du StaR-DT lors d'une réponse DT/DICT."""

    FILENAME = "StaR-DT.gml"

    def __init__(self, project=None):
        self.project = (
            project if project is not None
            else QgsProject.instance()
        )

        self.settings = StarDTConfig(self.project)

    def prepare(
        self,
        demande,
        area,
        area_crs,
        output_directory,
    ):
        """Prépare le complément StaR-DT du dossier."""

        path = Path(output_directory) / self.FILENAME

        result = {
            "status": None,
            "path": None,
            "feature_count": 0,
            "network_count": 0,
            "message": "",
        }

        # Le déclarant ne demande pas le StaR-DT.
        if not demande.stardt_demande:
            result["status"] = "not_requested"

            return result

        try:
            # La fonctionnalité n'est pas activée.
            if not self.settings.is_enabled():
                result["status"] = "disabled"

                result["message"] = (
                    "Le déclarant souhaite recevoir les données "
                    "au format StaR-DT, mais cette fonctionnalité "
                    "est désactivée."
                )

                return result

            # Génération et validation du fichier.
            service = StarDTExportService(self.project)

            export_result = service.export(
                area=area,
                area_crs=area_crs,
                path=path,
            )

            result["feature_count"] = (
                export_result["feature_count"]
            )

            result["network_count"] = (
                export_result["network_count"]
            )

            # Aucun ouvrage extrait.
            if export_result["path"] is None:
                result["status"] = "empty"

                result["message"] = (
                    "Aucun ouvrage n'a été extrait dans "
                    "la zone d'export StaR-DT."
                )

                return result

            # Export réussi.
            result["status"] = "success"

            result["path"] = export_result["path"]

            result["message"] = (
                f"Fichier StaR-DT généré : "
                f"{result['feature_count']} ouvrage(s), "
                f"{result['network_count']} réseau(x)."
            )

        except Exception as exc:
            result["status"] = "error"

            result["message"] = str(exc)

        return result

    def archive_previous_export(self, output_directory):
        """Archive un éventuel export StaR-DT précédent."""

        directory = Path(output_directory)

        path = directory / self.FILENAME

        if not path.exists():
            return None

        if not path.is_file() or path.is_symlink():
            raise ValueError(
                "Le chemin réservé au StaR-DT "
                "ne correspond pas à un fichier ordinaire."
            )

        backup_directory = (
                directory / ".stardt_backups"
        )

        backup_directory.mkdir(exist_ok=True)

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        backup_path = backup_directory / (
            f"StaR-DT_{timestamp}_{uuid4().hex[:8]}.gml"
        )

        path.rename(backup_path)

        return backup_path