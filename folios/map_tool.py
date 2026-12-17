# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

import json
import math

from qgis.core import (
    Qgis,
    QgsFeature,
    QgsGeometry,
    QgsProject,
    QgsRectangle,
)
from qgis.gui import QgsMapTool, QgsRubberBand
from qgis.PyQt.QtCore import Qt, pyqtSignal
from qgis.PyQt.QtGui import QColor, QCursor


class FolioMapTool(QgsMapTool):
    changed = pyqtSignal(str)
    failed = pyqtSignal(str)
    finished = pyqtSignal()

    GRID_PROPERTY = "dict_gestion/folio_grid"

    def __init__(self, canvas, layer, mode: str):
        super().__init__(canvas)

        if mode not in {"add", "remove"}:
            raise ValueError("Mode de modification des folios invalide.")

        if layer.providerType() != "memory":
            raise ValueError("Cet outil nécessite la couche mémoire des folios.")

        if layer.isEditable():
            raise ValueError("Quittez le mode édition de la couche Folios.")

        self.layer_id = layer.id()
        self.mode = mode

        for name in ("numero", "layout", "print_scale"):
            if layer.fields().indexFromName(name) < 0:
                raise ValueError(f"Champ absent des folios : {name}")

        saved_grid = layer.customProperty(self.GRID_PROPERTY, "")

        if saved_grid:
            grid = json.loads(str(saved_grid))
        else:
            first = next(layer.getFeatures(), None)

            if first is None:
                raise ValueError("Aucun folio ne permet de déterminer la grille.")

            bounds = first.geometry().boundingBox()

            grid = {
                "x": bounds.xMinimum(),
                "y": bounds.yMaximum(),
                "width": bounds.width(),
                "height": bounds.height(),
                "layout": str(first["layout"]),
                "scale": int(first["print_scale"]),
            }

        self._x = float(grid["x"])
        self._y = float(grid["y"])
        self._width = float(grid["width"])
        self._height = float(grid["height"])
        self._layout_name = str(grid["layout"])
        self._scale = int(grid["scale"])

        if (
            not all(math.isfinite(value) for value in (self._x, self._y, self._width, self._height))
            or self._width <= 0
            or self._height <= 0
        ):
            raise ValueError("Les dimensions de la grille sont invalides.")

        # Vérifier la cohérence avant de mémoriser la grille.
        self._features_by_cell(layer)
        layer.setCustomProperty(self.GRID_PROPERTY, json.dumps(grid))

        self._rubber = QgsRubberBand(canvas, Qgis.GeometryType.Polygon)
        self._rubber.setWidth(2)
        self._rubber.hide()

        self.setCursor(QCursor(Qt.CursorShape.CrossCursor))

    def _layer(self):
        layer = QgsProject.instance().mapLayer(self.layer_id)

        if layer is None or not layer.isValid():
            raise RuntimeError("La couche des folios est introuvable.")

        if layer.isEditable():
            raise RuntimeError(
                "La couche Folios est en mode édition. Quittez ce mode avant d'utiliser cet outil."
            )

        return layer

    def _cell_at(self, point):
        column = math.floor((point.x() - self._x) / self._width)
        row = math.floor((self._y - point.y()) / self._height)
        return row, column

    def _rectangle(self, cell):
        row, column = cell

        left = self._x + column * self._width
        top = self._y - row * self._height

        return QgsRectangle(
            left,
            top - self._height,
            left + self._width,
            top,
        )

    def _features_by_cell(self, layer):
        """Retourne les folios indexés par ligne et colonne."""
        features = {}

        for feature in layer.getFeatures():
            bounds = feature.geometry().boundingBox()

            column_position = (bounds.xMinimum() - self._x) / self._width
            row_position = (self._y - bounds.yMaximum()) / self._height

            column = round(column_position)
            row = round(row_position)

            if (
                abs(column_position - column) > 1e-6
                or abs(row_position - row) > 1e-6
                or abs(bounds.width() / self._width - 1) > 1e-6
                or abs(bounds.height() / self._height - 1) > 1e-6
                or str(feature["layout"]) != self._layout_name
                or int(feature["print_scale"]) != self._scale
            ):
                raise ValueError(
                    "Les folios ne partagent plus la même grille, "
                    "le même gabarit ou la même échelle."
                )

            cell = row, column

            if cell in features:
                raise ValueError("Plusieurs folios occupent la même case.")

            features[cell] = feature

        return features

    def _preview(self, event):
        layer = self._layer()
        point = self.toLayerCoordinates(layer, event.pos())
        cell = self._cell_at(point)
        features = self._features_by_cell(layer)
        occupied = cell in features

        if self.mode == "remove" and not occupied:
            self._rubber.hide()
            return layer, cell, features

        color = QColor(210, 50, 50) if self.mode == "remove" or occupied else QColor(30, 140, 210)

        self._rubber.setStrokeColor(color)

        fill = QColor(color)
        fill.setAlpha(45)
        self._rubber.setFillColor(fill)

        geometry = QgsGeometry.fromRect(self._rectangle(cell))
        self._rubber.setToGeometry(geometry, layer)
        self._rubber.show()

        return layer, cell, features

    def canvasMoveEvent(self, event):
        try:
            self._preview(event)
        except Exception:
            # Le clic affichera l'erreur, sans saturer le journal
            # à chaque mouvement de souris.
            self._rubber.hide()

    def canvasReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            self.finished.emit()
            return

        if event.button() != Qt.MouseButton.LeftButton:
            return

        try:
            layer, cell, features = self._preview(event)

            if self.mode == "add" and cell in features:
                self.failed.emit("Cette case contient déjà un folio.")
                return

            if self.mode == "remove" and cell not in features:
                return

            self._apply_change(layer, cell, features)

            self.changed.emit("Folio ajouté." if self.mode == "add" else "Folio supprimé.")

            self._preview(event)

        except Exception as exc:
            self.failed.emit(str(exc))

    def _apply_change(self, layer, cell, features):
        if not layer.startEditing():
            raise RuntimeError("Impossible de modifier la couche Folios.")

        try:
            if self.mode == "add":
                feature = QgsFeature(layer.fields())
                feature.setGeometry(QgsGeometry.fromRect(self._rectangle(cell)))
                feature["numero"] = 0
                feature["layout"] = self._layout_name
                feature["print_scale"] = self._scale

                if not layer.addFeature(feature):
                    raise RuntimeError("Impossible d'ajouter le folio.")

                features[cell] = feature

            else:
                feature = features.pop(cell)

                if not layer.deleteFeature(feature.id()):
                    raise RuntimeError("Impossible de supprimer le folio.")

            number_index = layer.fields().indexFromName("numero")

            # Ligne du haut vers le bas, puis gauche vers droite.
            for number, position in enumerate(sorted(features), start=1):
                feature = features[position]

                if not layer.changeAttributeValue(
                    feature.id(),
                    number_index,
                    number,
                    skipDefaultValues=True,
                ):
                    raise RuntimeError("Impossible de renuméroter les folios.")

        except Exception:
            layer.rollBack()
            raise

        if not layer.commitChanges():
            errors = "; ".join(layer.commitErrors())

            # Une validation échouée peut laisser un état partiel :
            # invalider aussi les documents dans ce cas.
            self.changed.emit("La validation des folios a échoué : vérifiez la couche.")

            raise RuntimeError(f"Validation des folios impossible : {errors}")

        layer.updateExtents()
        layer.triggerRepaint()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.finished.emit()
            return

        super().keyPressEvent(event)

    def deactivate(self):
        self._rubber.hide()
        super().deactivate()

    def close(self):
        """Retire l'aperçu du canevas avant destruction de l'outil."""
        self._rubber.hide()
        self.canvas().scene().removeItem(self._rubber)
