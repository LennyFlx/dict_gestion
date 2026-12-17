# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

def classFactory(iface):
    """Crée l’instance du plugin pour QGIS."""
    from .plugin import DictGestionPlugin

    return DictGestionPlugin(iface)
