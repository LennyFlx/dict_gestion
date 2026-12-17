# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from dataclasses import dataclass, field


@dataclass
class NetworkConfig:
    """Configuration d'un type de réseau."""

    type: str
    type_name: str
    layer_ids: list[str] = field(default_factory=list)


@dataclass
class NetworksConfig:
    """Configuration de l'ensemble des réseaux."""

    networks: list[NetworkConfig] = field(default_factory=list)
