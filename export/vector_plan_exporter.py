# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

"""Exports vectoriels des réseaux autour de l'emprise."""

import re
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from qgis.core import (
    Qgis,
    QgsCoordinateReferenceSystem,
    QgsDxfExport,
    QgsMapSettings,
    QgsProject,
    QgsVectorFileWriter,
    QgsVectorLayer,
)
from qgis.PyQt.QtCore import QFile, QIODevice

from ..folios.network_detection import calculate_network_extent, detect_networks
from ..ui.config.model.network import NetworksConfig


def export_vector_plan(
    plan_format: str,
    emprise: QgsVectorLayer,
    config: NetworksConfig,
    output_directory: Path,
    no_teleservice: str,
) -> Path | None:
    """Écrit un DXF ou un ZIP de shapefiles et renvoie le fichier à joindre."""
    if plan_format not in {"DXF", "SHP"}:
        raise ValueError(f"Format vectoriel non pris en charge : {plan_format}")
    if not emprise.isValid():
        raise ValueError("L'emprise des travaux est invalide.")

    project = QgsProject.instance()
    tree = project.layerTreeRoot()
    sources = {}
    for network in config.networks:
        for layer_id in network.layer_ids:
            source = project.mapLayer(layer_id)
            if not isinstance(source, QgsVectorLayer) or not source.isValid():
                raise ValueError(f"Couche indisponible pour le réseau {network.type_name}.")
            if plan_format == "DXF" and source.geometryType() != Qgis.GeometryType.Line:
                continue
            node = tree.findLayer(layer_id)
            if node is not None and node.isVisible() and source.isSpatial():
                sources.setdefault(
                    layer_id, {"type": network.type, "type_name": network.type_name, "layer": source}
                )

    crs = QgsCoordinateReferenceSystem("EPSG:2154")
    networks = detect_networks(list(sources.values()), emprise, crs)
    if not networks:
        return None

    layers = []
    for index, network in enumerate(networks, start=1):
        layer = network.layer
        code = re.sub(r"[^a-zA-Z0-9_-]+", "_", network.type).strip("_") or "reseau"
        layer.setName(f"{code}_{index:02d}")
        layers.append(layer)

    reference = re.sub(r"[^a-zA-Z0-9_-]+", "_", no_teleservice)
    extension = "dxf" if plan_format == "DXF" else "zip"
    path = output_directory / f"{plan_format}_{reference}.{extension}"
    with TemporaryDirectory(prefix=".plans-vectoriels-", dir=output_directory) as directory:
        staged = Path(directory) / path.name
        if plan_format == "DXF":
            _write_dxf(staged, layers, calculate_network_extent(networks), crs, project)
        else:
            _write_shp_zip(staged, layers, project)
        staged.replace(path)
    return path


def _write_dxf(path, layers, extent, crs, project):
    settings = QgsMapSettings()
    settings.setTransformContext(project.transformContext())
    settings.setDestinationCrs(crs)

    exporter = QgsDxfExport()
    exporter.setMapSettings(settings)
    exporter.setDestinationCrs(crs)
    exporter.addLayers([QgsDxfExport.DxfLayer(layer, -1) for layer in layers])
    if extent is None:
        raise ValueError("L'emprise des géométries à exporter est vide.")
    # Une ligne horizontale, verticale ou un point produit une étendue dégénérée.
    extent.grow(0.01)
    exporter.setExtent(extent)

    device = QFile(str(path))
    if not device.open(QIODevice.OpenModeFlag.WriteOnly):
        raise OSError(f"Impossible d'ouvrir le DXF : {device.errorString()}")
    try:
        result = exporter.writeToFile(device, "CP1252")
        if result != QgsDxfExport.ExportResult.Success:
            raise RuntimeError(f"Échec de l'export DXF : {result}")
        if not device.flush():
            raise OSError(f"Impossible d'écrire le DXF : {device.errorString()}")
    finally:
        device.close()
    _normalize_dxf_polyline_widths(path)


def _normalize_dxf_polyline_widths(path: Path) -> None:
    """Remplace la largeur négative de QGIS par la largeur DXF par défaut."""
    normalized = path.with_suffix(".normalized")
    entity = b""
    with path.open("rb") as source, normalized.open("wb") as target:
        for group_code in source:
            value = source.readline()
            code = group_code.strip()
            if code == b"0":
                entity = value.strip()
            elif code == b"43" and entity == b"LWPOLYLINE" and value.strip() == b"-1.0":
                value = value.replace(b"-1.0", b"0.0", 1)
            target.write(group_code)
            target.write(value)
    normalized.replace(path)


def _write_shp_zip(path, layers, project):
    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = "ESRI Shapefile"
    options.fileEncoding = "UTF-8"
    for layer in layers:
        destination = path.with_name(f"{layer.name()}.shp")
        result, error, *_ = QgsVectorFileWriter.writeAsVectorFormatV3(
            layer, str(destination), project.transformContext(), options
        )
        if result != QgsVectorFileWriter.WriterError.NoError:
            raise RuntimeError(f"Échec de l'export SHP pour {layer.name()} : {error}")
        if any(
            not destination.with_suffix(ext).is_file() for ext in (".shp", ".shx", ".dbf", ".prj")
        ):
            raise RuntimeError(f"Le shapefile {layer.name()} est incomplet.")

    with ZipFile(path, "w", compression=ZIP_DEFLATED) as archive:
        for part in sorted(path.parent.iterdir()):
            if part != path:
                archive.write(part, part.name)
