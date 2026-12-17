# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from enum import Enum


# Conserve le rendu de str(DocumentType.DT), différent avec StrEnum.
class DocumentType(str, Enum):  # noqa: UP042
    """
    Types de documents pris en charge.
    """

    DT = "DT"
    DICT = "DICT"
    DC = "DC"
    ATU = "ATU"
