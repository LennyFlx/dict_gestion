# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

"""Rangement des couches temporaires générées par le plugin."""


def add_generated_layer(project, layer):
    """Ajoute la couche en tête du groupe DICT, sans insertion ailleurs."""
    root = project.layerTreeRoot()
    group = root.findGroup("DICT")
    if group is None:
        group = root.insertGroup(0, "DICT")

    project.addMapLayer(layer, False)
    group.insertLayer(0, layer)
