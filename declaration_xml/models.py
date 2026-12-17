# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

from dataclasses import dataclass, fields, is_dataclass
from enum import Enum
from typing import Any

from .atu.models import DemandeATU
from .dc.models import DeclarationConjointe
from .demande.dict.models import DemandeDICT
from .demande.dt.models import DemandeDT
from .detection.document_type import DocumentType


@dataclass(frozen=True)
class DossierConsultation:
    """
    Représente un dossier XML issu du
    téléservice réseaux et canalisations.
    """

    type_document: DocumentType
    demande_atu: DemandeATU | None = None
    demande_dt: DemandeDT | None = None
    demande_dict: DemandeDICT | None = None
    declaration_conjointe: DeclarationConjointe | None = None

    def print_details(self) -> None:
        """
        Affiche le contenu complet du dossier de manière lisible.
        """

        def format_value(
            value: Any,
            prefix: str = "",
        ) -> list[str]:
            lines: list[str] = []

            if value is None:
                return lines

            if isinstance(value, Enum):
                lines.append(f"{prefix}{value.value}")
                return lines

            if is_dataclass(value):
                model_name = value.__class__.__name__
                lines.append(f"{prefix}{model_name}")

                model_fields = fields(value)

                for index, field in enumerate(model_fields):
                    field_value = getattr(value, field.name)

                    if field_value is None:
                        continue

                    is_last = index == len(model_fields) - 1
                    connector = "└── " if is_last else "├── "
                    child_prefix = "    " if is_last else "│   "

                    if is_dataclass(field_value):
                        lines.append(f"{prefix}{connector}{field.name}")
                        lines.extend(
                            format_value(
                                field_value,
                                prefix + child_prefix,
                            )
                        )

                    elif isinstance(field_value, list):
                        lines.append(f"{prefix}{connector}{field.name}")

                        for item_index, item in enumerate(field_value):
                            item_is_last = item_index == len(field_value) - 1
                            item_connector = "└── " if item_is_last else "├── "

                            if is_dataclass(item):
                                lines.append(
                                    f"{prefix}{child_prefix}"
                                    f"{item_connector}"
                                    f"{item.__class__.__name__}"
                                )
                                lines.extend(
                                    format_value(
                                        item,
                                        prefix
                                        + child_prefix
                                        + ("    " if item_is_last else "│   "),
                                    )
                                )
                            else:
                                lines.append(f"{prefix}{child_prefix}{item_connector}{item}")

                    else:
                        lines.append(f"{prefix}{connector}{field.name}: {field_value}")

                return lines

            lines.append(f"{prefix}{value}")
            return lines

        print("\n".join(format_value(self)))
