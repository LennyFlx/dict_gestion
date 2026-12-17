# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from datetime import date, datetime
from decimal import Decimal, InvalidOperation


XSD_NS = "http://www.w3.org/2001/XMLSchema"
GML_NS = "http://www.opengis.net/gml/3.2"

MEASURE_TYPES = {
    f"{{{GML_NS}}}MeasureType",
    f"{{{GML_NS}}}LengthType",
}

LENGTH_UNITS = {
    "m": "urn:ogc:def:uom:OGC::m",
    "cm": "urn:ogc:def:uom:OGC::cm",
    "mm": "urn:ogc:def:uom:OGC::mm",
}


def is_measure(prop):
    """Indique si la propriété représente une mesure."""

    return prop.get("type") in MEASURE_TYPES


def normalize_number(value):
    """Normalise une valeur numérique."""

    if isinstance(value, bool):
        raise ValueError("Une valeur numérique est attendue.")

    try:
        number = Decimal(str(value).strip().replace(",", "."))
    except InvalidOperation as exc:
        raise ValueError(
            f"Valeur numérique invalide : {value}"
        ) from exc

    if not number.is_finite():
        raise ValueError(
            f"Valeur numérique invalide : {value}"
        )

    return number


def normalize_boolean(value):
    """Convertit une valeur métier en booléen."""

    if isinstance(value, bool):
        return value

    text = str(value).strip().casefold()

    if text in {"true", "1", "oui"}:
        return True

    if text in {"false", "0", "non"}:
        return False

    raise ValueError(
        f"Valeur booléenne invalide : {value}"
    )


def normalize_date(value):
    """Convertit une date vers le format ISO."""

    if isinstance(value, datetime):
        return value.date().isoformat()

    if isinstance(value, date):
        return value.isoformat()

    # Prise en charge des QDate et QDateTime.
    if hasattr(value, "toPyDateTime"):
        return value.toPyDateTime().date().isoformat()

    if hasattr(value, "toPyDate"):
        return value.toPyDate().isoformat()

    try:
        return date.fromisoformat(str(value)).isoformat()

    except ValueError as exc:
        raise ValueError(
            f"Date invalide : {value}"
        ) from exc


def normalize_measure(prop, value, unit):
    """Normalise une mesure et son unité."""

    if not unit:
        raise ValueError(
            "L'unité de mesure est obligatoire."
        )

    name = prop["name"]
    declared_units = prop.get("unit_uris", [])

    if prop.get("qualification") == "conflicting_unit":
        raise ValueError(
            f"L'unité de {name} est ambiguë dans le standard."
        )

    if name == "dimension":
        allowed_units = list(LENGTH_UNITS.values())
        unit = LENGTH_UNITS.get(unit, unit)

    elif declared_units:
        allowed_units = declared_units

        if (
            unit == "m"
            and "http://www.opengis.net/def/uom/OGC/1.0/metre"
            in allowed_units
        ):
            unit = (
                "http://www.opengis.net/def/uom/OGC/1.0/metre"
            )

    elif name == "hauteurMinReg":
        allowed_units = [LENGTH_UNITS["m"]]
        unit = LENGTH_UNITS.get(unit, unit)

    else:
        raise ValueError(
            f"Les unités de {name} restent à qualifier."
        )

    if unit not in allowed_units:
        raise ValueError(
            f"Unité invalide pour {name} : {unit}"
        )

    number = normalize_number(value)

    return {
        "value": format(number, "f"),
        "unit": unit,
    }


def normalize_value(prop, value):
    """Normalise une propriété simple du StaR-DT."""

    if value is None:
        return None

    type_name = prop.get("type")

    if type_name == f"{{{XSD_NS}}}boolean":
        return normalize_boolean(value)

    if type_name == f"{{{XSD_NS}}}date":
        return normalize_date(value)

    if type_name == f"{{{XSD_NS}}}integer":
        number = normalize_number(value)

        if number != number.to_integral_value():
            raise ValueError(
                f"Un nombre entier est attendu : {value}"
            )

        return int(number)

    if type_name == f"{{{XSD_NS}}}string":
        return str(value)

    return value

def property_items(prop, value):
    """Normalise les occurrences d'une propriété."""

    if value is None:
        items = []

    elif isinstance(value, (list, tuple)):
        items = list(value)

    else:
        items = [value]

    min_occurs = prop["min_occurs"]
    max_occurs = prop["max_occurs"]

    if len(items) < min_occurs:
        raise ValueError(
            f"{prop['name']} : "
            f"{min_occurs} valeur(s) minimum attendue(s)."
        )

    if max_occurs is not None and len(items) > max_occurs:
        raise ValueError(
            f"{prop['name']} : "
            f"{max_occurs} valeur(s) maximum autorisée(s)."
        )

    if any(item is None for item in items):
        raise ValueError(
            f"{prop['name']} contient une valeur nulle."
        )

    return items