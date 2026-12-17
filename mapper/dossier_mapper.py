# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from ..declaration_xml.detection.document_type import DocumentType
from ..declaration_xml.models import DossierConsultation
from ..mapper.atu_mapper import ATUMapper
from ..mapper.dc_mapper import DCMapper
from ..mapper.dict_mapper import DICTMapper
from ..mapper.dt_mapper import DTMapper
from ..mapper.models.demande import Demande


class DossierMapper:
    def __init__(
        self,
        dt_mapper: DTMapper,
        dict_mapper: DICTMapper,
        dc_mapper: DCMapper,
        atu_mapper: ATUMapper,
    ) -> None:
        self._dt_mapper = dt_mapper
        self._dict_mapper = dict_mapper
        self._dc_mapper = dc_mapper
        self._atu_mapper = atu_mapper

    def map(
        self,
        dossier: DossierConsultation,
    ) -> Demande:

        match dossier.type_document:
            case DocumentType.DT.value:
                return self._dt_mapper.map(dossier.demande_dt)

            case DocumentType.DICT.value:
                return self._dict_mapper.map(dossier.demande_dict)

            case DocumentType.DC.value:
                return self._dc_mapper.map(dossier.declaration_conjointe)

            case DocumentType.ATU.value:
                return self._atu_mapper.map(dossier.demande_atu)

            case _:
                raise ValueError(...)
