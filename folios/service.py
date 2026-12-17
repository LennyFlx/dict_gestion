# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from qgis.core import QgsCoordinateReferenceSystem, QgsProject, QgsVectorLayer

from ..services.layer_group_service import add_generated_layer
from .grid import (
    calculate_folio_dimensions,
    filter_grid_by_networks,
    generate_grid,
)
from .layer import apply_folio_style, create_folio_layer
from .models import FolioGenerationResult
from .network_detection import (
    calculate_network_extent,
    detect_networks,
)


class FolioService:
    LAYER_ROLE_PROPERTY = "dict_gestion/layer_role"
    LAYER_ROLE = "folios"

    WORKING_CRS_AUTHID = "EPSG:2154"  # RGF93 / Lambert-93

    def __init__(self, network_config_service):
        self.network_config_service = network_config_service

    def generate(
        self,
        emprise: QgsVectorLayer,
        networks_config,
        layout,
        print_scale: int,
        demande=None,
    ) -> FolioGenerationResult:
        if not networks_config.networks:
            raise ValueError(
                "Aucun réseau n'est configuré. Configurez les réseaux avant de charger le XML."
            )

        project = QgsProject.instance()

        working_crs = QgsCoordinateReferenceSystem(self.WORKING_CRS_AUTHID)

        if not working_crs.isValid():
            raise ValueError(f"CRS de travail invalide : {self.WORKING_CRS_AUTHID}")

        previous_layer_ids = [
            layer.id()
            for layer in project.mapLayers().values()
            if layer.customProperty(self.LAYER_ROLE_PROPERTY, "") == self.LAYER_ROLE
        ]

        # 1. Résolution des couches configurées
        networks = []

        for network in networks_config.networks:
            if not network.layer_ids:
                raise ValueError(
                    f"Le réseau '{network.type_name}' ne possède aucune couche associée."
                )

            for layer_id in network.layer_ids:
                layer = self.network_config_service.get_layer(layer_id)

                if layer is None or not layer.isValid():
                    raise ValueError(
                        f"Une couche du réseau '{network.type_name}' "
                        f"est introuvable ou invalide : {layer_id}"
                    )

                networks.append(
                    {
                        "type": network.type,
                        "type_name": network.type_name,
                        "layer": layer,
                    }
                )

        # 2. Détection des réseaux
        detected_networks = detect_networks(
            networks=networks,
            extent_layer=emprise,
            target_crs=working_crs,
        )

        if not detected_networks:
            project.removeMapLayers(previous_layer_ids)
            if demande is not None:
                demande.reponse.concerne = False
                demande.reponse.intersections.clear()
                demande.reponse.plans.clear()

            return FolioGenerationResult(
                layer=None,
                network_types=[],
            )

        # 3. Emprise globale des réseaux détectés
        network_extent = calculate_network_extent(detected_networks)

        if network_extent is None:
            raise RuntimeError(
                "Des réseaux ont été détectés, mais leur emprise n'a pas pu être déterminée."
            )

        # 4. Dimensions d'un folio
        dimensions = calculate_folio_dimensions(
            layout=layout,
            scale=print_scale,
        )

        # 5. Génération de la grille
        grid = generate_grid(
            extent=network_extent,
            dimensions=dimensions,
        )

        # 6. Conservation des folios contenant un réseau
        grid = filter_grid_by_networks(
            cells=grid,
            network_layers=[network.layer for network in detected_networks],
        )

        if not grid:
            raise RuntimeError("Des réseaux ont été détectés, mais aucun folio n'a pu être généré.")

        # 7. Création de la couche
        layer = create_folio_layer(
            geometries=grid,
            layout_name=layout.name(),
            print_scale=print_scale,
            crs=working_crs,
        )

        # 8. Application du style QML
        apply_folio_style(layer)

        # 9. Identification et ajout au projet
        layer.setCustomProperty(
            self.LAYER_ROLE_PROPERTY,
            self.LAYER_ROLE,
        )
        add_generated_layer(project, layer)
        project.removeMapLayers(previous_layer_ids)

        if demande is not None:
            demande.reponse.plans.clear()
            demande.reponse.intersections = list(
                dict.fromkeys(network.type for network in detected_networks)
            )
            demande.reponse.concerne = True

        return FolioGenerationResult(
            layer=layer,
            network_types=list(dict.fromkeys(network.type_name for network in detected_networks)),
        )
