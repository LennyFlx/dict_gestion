# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from qgis.core import QgsExpressionContextUtils, QgsProject

from ..mapper.models.demande import Demande


class ProjectVariableService:
    def set(self, name: str, value: object) -> None:
        QgsExpressionContextUtils.setProjectVariable(
            QgsProject.instance(),
            name,
            value,
        )

    def set_demande(self, demande: Demande) -> None:
        self.set("dict_no_teleservice", demande.no_teleservice)
        self.set("dict_type_demande", demande.type_demande)
        self.set("dict_tvx_adresse", demande.tvx_adresse)
        self.set("dict_tvx_commune", demande.tvx_commune)
        self.set("dict_tvx_code_insee", demande.tvx_code_insee)
        self.set("dict_tvx_description", demande.tvx_description)

    def clear_demande(self) -> None:
        for name in (
            "dict_no_teleservice",
            "dict_type_demande",
            "dict_tvx_adresse",
            "dict_tvx_commune",
            "dict_tvx_code_insee",
            "dict_tvx_description",
        ):
            self.set(name, "")
