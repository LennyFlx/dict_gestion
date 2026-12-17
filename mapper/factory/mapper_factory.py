# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from ...mapper.atu_mapper import ATUMapper
from ...mapper.dc_mapper import DCMapper
from ...mapper.dict_mapper import DICTMapper
from ...mapper.dossier_mapper import DossierMapper
from ...mapper.dt_mapper import DTMapper


class MapperFactory:
    @staticmethod
    def create() -> DossierMapper:
        return DossierMapper(
            dt_mapper=DTMapper(),
            dict_mapper=DICTMapper(),
            dc_mapper=DCMapper(),
            atu_mapper=ATUMapper(),
        )
