# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

"""Copies de réseaux découpées pour le seul export du plan d'ensemble."""

from qgis.core import (
    Qgis,
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsFeature,
    QgsFeatureRequest,
    QgsGeometry,
    QgsLayoutItemMap,
    QgsMapLayerStyle,
    QgsMemoryProviderUtils,
    QgsProperty,
    QgsRenderContext,
    QgsSimpleLineSymbolLayer,
    QgsVectorLayer,
    QgsWkbTypes,
)
from qgis.PyQt.QtCore import Qt


class OverviewNetworkMask:
    """Ne modifie ni les couches SIG ni la mise en page originale."""

    BAND_METERS = 5.0

    def __init__(self, project, folios_layer, network_layer_ids):
        self.project = project
        self.folios_layer = folios_layer
        self.network_layer_ids = set(network_layer_ids)
        self.layers = []

    def _coverage(self):
        layer = self.folios_layer
        if layer is None or not layer.isValid() or not layer.crs().isValid():
            raise ValueError("Folios indisponibles pour la restriction des réseaux.")
        metric_crs = QgsCoordinateReferenceSystem("EPSG:2154")
        transform = QgsCoordinateTransform(layer.crs(), metric_crs, self.project)
        geometries = []
        for feature in layer.getFeatures():
            geometry = QgsGeometry(feature.geometry())
            if geometry.isNull() or geometry.isEmpty():
                continue
            geometry.transform(transform)
            if not geometry.isGeosValid():
                geometry = geometry.makeValid()
            geometries.append(geometry)
        if not geometries:
            raise ValueError("La couche de folios est vide.")
        merged = QgsGeometry.unaryUnion(geometries)
        if merged.isNull() or merged.isEmpty() or not merged.isGeosValid():
            raise ValueError("Impossible de fusionner les emprises des folios.")
        return merged, metric_crs

    def _clip_layer(self, source, buffer, metric_crs, exclude=None):
        if (
            not isinstance(source, QgsVectorLayer)
            or not source.isValid()
            or not source.crs().isValid()
        ):
            raise ValueError(f"Couche de réseau invalide : {source.name()}")
        mask = QgsGeometry(buffer)
        mask.transform(QgsCoordinateTransform(metric_crs, source.crs(), self.project))
        exclusion = None
        if exclude is not None:
            exclusion = QgsGeometry(exclude)
            exclusion.transform(QgsCoordinateTransform(metric_crs, source.crs(), self.project))
        target = QgsMemoryProviderUtils.createMemoryLayer(
            source.name(),
            source.fields(),
            QgsWkbTypes.multiType(source.wkbType()),
            source.crs(),
            False,
        )
        if target is None or not target.isValid():
            raise RuntimeError(f"Impossible de copier le réseau : {source.name()}")
        self.layers.append(target)
        provider = target.dataProvider()
        request = QgsFeatureRequest().setFilterRect(mask.boundingBox())
        for feature in source.getFeatures(request):
            geometry = QgsGeometry(feature.geometry())
            if geometry.isNull() or geometry.isEmpty():
                continue
            if not geometry.isGeosValid():
                geometry = geometry.makeValid()
            clipped = geometry.intersection(mask)
            if exclusion is not None and not clipped.isNull():
                clipped = clipped.difference(exclusion)
            if clipped.lastError():
                raise RuntimeError(
                    f"Découpe impossible pour {source.name()} : {clipped.lastError()}"
                )
            if clipped.isNull() or clipped.isEmpty():
                continue
            clipped.convertGeometryCollectionToSubclass(source.geometryType())
            if clipped.isEmpty() or clipped.type() != source.geometryType():
                continue
            if not clipped.convertToMultiType():
                raise RuntimeError(f"Géométrie découpée incompatible : {source.name()}")
            result = QgsFeature(target.fields())
            result.setAttributes(feature.attributes())
            result.setGeometry(clipped)
            result.setId(feature.id())
            ok, _ = provider.addFeatures([result])
            if not ok:
                raise RuntimeError(f"Impossible de remplir la copie de {source.name()}")
        target.updateExtents()
        return target

    @staticmethod
    def _dash_style(layer):
        """Conserve les règles/catégories et leur couleur, remplace le trait."""
        renderer = layer.renderer()
        if renderer is None:
            raise RuntimeError("Symbologie de réseau indisponible.")
        for symbol in renderer.symbols(QgsRenderContext()):
            # La largeur du symbole source peut être en mètres ou en unités mixtes.
            # Un trait papier explicite évite de l’interpréter comme des millimètres.
            line = QgsSimpleLineSymbolLayer(symbol.color(), 0.2, Qt.PenStyle.DashLine)
            line.setWidthUnit(Qgis.RenderUnit.Millimeters)
            line.setPenCapStyle(Qt.PenCapStyle.FlatCap)
            line.setUseCustomDashPattern(True)
            line.setCustomDashVector([0.4, 0.3])
            line.setCustomDashPatternUnit(Qgis.RenderUnit.Millimeters)
            symbol.setDataDefinedWidth(QgsProperty())
            # Retirer également les marqueurs et effets de ligne du style initial.
            while symbol.symbolLayerCount() > 1:
                symbol.deleteSymbolLayer(symbol.symbolLayerCount() - 1)
            symbol.changeSymbolLayer(0, line)
        layer.setLabelsEnabled(False)
        layer.setDiagramRenderer(None)

    def apply(self, layout):
        coverage, metric_crs = self._coverage()
        outer = coverage.buffer(self.BAND_METERS, 12)
        band = outer.difference(coverage)
        if outer.isNull() or band.isNull() or not outer.isGeosValid() or not band.isGeosValid():
            raise ValueError("Impossible de créer la bande extérieure de 5 m.")
        for item in layout.items():
            if not isinstance(item, QgsLayoutItemMap):
                continue
            sources = list(item.layersToRender())
            overrides = dict(item.layerStyleOverrides())
            if item.followVisibilityPreset():
                overrides = self.project.mapThemeCollection().mapThemeStyleOverrides(
                    item.followVisibilityPresetName()
                )
            replacements = []
            for source in sources:
                if source.id() not in self.network_layer_ids:
                    replacements.append(source)
                    continue
                target = self._clip_layer(source, coverage, metric_crs)
                style = QgsMapLayerStyle()
                style.readFromLayer(source)
                if source.id() in overrides:
                    style = QgsMapLayerStyle(overrides[source.id()])
                style.writeToLayer(target)
                self.project.addMapLayer(target, False)
                replacements.append(target)
                if source.geometryType() == Qgis.GeometryType.Line and not band.isEmpty():
                    extension = self._clip_layer(source, band, metric_crs, exclude=coverage)
                    style.writeToLayer(extension)
                    extension.setName(source.name() + " — prolongement hors folios")
                    self._dash_style(extension)
                    self.project.addMapLayer(extension, False)
                    replacements.append(extension)
            item.setFollowVisibilityPreset(False)
            item.setLayers(replacements)
            item.setKeepLayerSet(True)
            # Les styles de fond de plan verrouillés restent applicables.
            item.setLayerStyleOverrides(
                {
                    layer.id(): overrides[layer.id()]
                    for layer in replacements
                    if layer.id() in overrides
                }
            )
            item.refresh()
            # Refuser l'export si une expression de carte réintroduit un réseau source.
            if any(layer.id() in self.network_layer_ids for layer in item.layersToRender()):
                raise RuntimeError(
                    "La carte réintroduit un réseau non découpé. Vérifiez ses couches définies par expression."
                )

    def clear(self):
        for layer in self.layers:
            if self.project.mapLayer(layer.id()) is layer:
                self.project.removeMapLayer(layer.id())
            else:
                layer.deleteLater()
        self.layers.clear()
