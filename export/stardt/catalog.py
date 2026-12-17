# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

import json
from pathlib import Path


CATALOG_PATH = (
    Path(__file__).resolve().parents[2]
    / "resources"
    / "stardt"
    / "catalog.json"
)


class Catalog:
    """Référentiel statique du standard StaR-DT."""

    def __init__(self):
        with CATALOG_PATH.open(encoding="utf-8") as file:
            self._data = json.load(file)

        self._classes = self._data["classes"]
        self._complex_types = self._data["complex_types"]
        self._simple_types = self._data["simple_types"]
        self._dictionaries = self._data["dictionaries"]

    @property
    def version(self) -> str:
        """Retourne la version du standard."""
        return self._data["standard_version"]

    def classes(self, include_abstract: bool = False) -> list[str]:
        """Retourne les noms des classes du référentiel."""
        return [
            name
            for name, definition in self._classes.items()
            if include_abstract or not definition["abstract"]
        ]

    def get_class(self, name: str) -> dict:
        """Retourne la définition d'une classe."""
        return self._classes[name]

    def _type_properties(self, type_name: str) -> list[dict]:
        """Retourne les propriétés directes et héritées d'un type."""
        definition = self._complex_types.get(type_name)

        if definition is None:
            return []

        properties = []

        if definition["base"]:
            properties.extend(
                self._type_properties(definition["base"])
            )

        properties.extend(definition["properties"])

        return properties

    def properties(self, class_name: str) -> list[dict]:
        """Retourne les propriétés d'une classe dans l'ordre XML."""
        definition = self.get_class(class_name)

        return self._type_properties(definition["type"])

    def required_properties(self, class_name: str) -> list[dict]:
        """Retourne les propriétés obligatoires."""
        return [
            prop
            for prop in self.properties(class_name)
            if prop["min_occurs"] > 0
        ]

    def optional_properties(self, class_name: str) -> list[dict]:
        """Retourne les propriétés facultatives."""
        return [
            prop
            for prop in self.properties(class_name)
            if prop["min_occurs"] == 0
        ]

    def geometry_types(self, class_name: str) -> list[str]:
        """Retourne les familles de géométries d'une classe."""
        return list(dict.fromkeys(
            prop["geometry_family"]
            for prop in self.properties(class_name)
            if prop["geometry_family"]
        ))

    def geometry_classes(self, geometry_type: str) -> list[str]:
        """Retourne les classes compatibles avec une géométrie."""
        return [
            name
            for name in self.classes()
            if geometry_type in self.geometry_types(name)
        ]

    def get_dictionary(self, name: str) -> list[dict]:
        """Retourne les valeurs d'un dictionnaire."""
        return self._dictionaries[name]["values"]

    def _simple_type_values(self, type_name: str) -> list[dict]:
        """Retourne les valeurs énumérées d'un type simple."""
        definition = self._simple_types.get(type_name)

        if definition is None:
            return []

        values = list(definition["values"])

        for member in definition["members"]:
            values.extend(self._simple_type_values(member))

        if definition["base"]:
            values.extend(
                self._simple_type_values(definition["base"])
            )

        return values

    def values(self, prop: dict) -> list[dict]:
        """Retourne les valeurs normalisées d'une propriété."""
        dictionary = prop.get("code_list")

        if dictionary:
            return self._dictionaries.get(
                dictionary, {}
            ).get("values", [])

        return self._simple_type_values(prop.get("type"))

    def associations(self, class_name: str) -> list[dict]:
        """Retourne les propriétés associées à d'autres objets."""
        return [
            prop
            for prop in self.properties(class_name)
            if prop.get("target")
            or any(
                nested.get("target")
                for nested in (
                    prop.get("inline_type") or {}
                ).get("properties", [])
            )
        ]