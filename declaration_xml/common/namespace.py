# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

TELESERVICE_NAMESPACE = "http://www.reseaux-et-canalisations.gouv.fr/schema-teleservice/3.2"

INSEE_NAMESPACE = "http://xml.insee.fr/schema"

GML_NAMESPACE = "http://www.opengis.net/gml/3.2"

XLINK_NAMESPACE = "http://www.w3.org/1999/xlink"

NAMESPACES: dict[str, str] = {
    "ts": TELESERVICE_NAMESPACE,
    "insee": INSEE_NAMESPACE,
    "gml": GML_NAMESPACE,
    "xlink": XLINK_NAMESPACE,
}
