# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 DLVAgglo

from __future__ import annotations

import filecmp
import shutil
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from ..vendor.pypdf import PdfReader, PdfWriter
from ..vendor.pypdf.generic import (
    DecodedStreamObject,
    DictionaryObject,
    NameObject,
)


STARDT_FILENAME = "StaR-DT.gml"

def dossier_attachment_paths(
    directory: Path,
    receipt_path: Path,
    stardt_path: Path | None = None,
) -> list[Path]:
    """Liste les pièces jointes du dossier."""

    directory = Path(directory).resolve()
    receipt_path = Path(receipt_path).resolve()

    paths = [
        path
        for path in directory.rglob("*")
        if path.is_file()
        and _is_attachment_path(
            path.relative_to(directory)
        )
        and path.resolve() != receipt_path
    ]

    if stardt_path is not None:
        stardt_path = Path(stardt_path).resolve()

        expected_path = (
            directory / STARDT_FILENAME
        )

        if stardt_path != expected_path:
            raise ValueError(
                "Le fichier StaR-DT ne correspond pas "
                "au dossier courant."
            )

        if not stardt_path.is_file():
            raise FileNotFoundError(
                "Le fichier StaR-DT validé est introuvable."
            )

        paths.append(stardt_path)

    return sorted(paths)


def _is_attachment_path(relative_path: Path) -> bool:
    return (
        relative_path.suffix.lower() != ".xml"
        and relative_path.name.casefold()
        != STARDT_FILENAME.casefold()
        and not any(
            part.startswith(".")
            for part in relative_path.parts
        )
    )


class DossierSaveService:
    """Finalise le récépissé sauvegardé et copie les annexes."""

    def save(
            self,
            receipt_path: Path,
            output_directory: Path,
            annexes_dir: str = "",
            stardt_path: Path | None = None,
    ) -> tuple[Path, list[Path]]:
        receipt_path = Path(receipt_path).resolve()
        output_directory = Path(output_directory).resolve()

        if not receipt_path.is_file():
            raise FileNotFoundError(
                "Le récépissé est introuvable. Générez-le et sauvegardez "
                "vos corrections avant de finaliser le dossier."
            )

        if not output_directory.is_dir():
            raise NotADirectoryError(f"Dossier de sortie introuvable : {output_directory}")

        copies = []

        if annexes_dir.strip():
            source_dir = Path(annexes_dir).resolve()

            if not source_dir.is_dir():
                raise NotADirectoryError(f"Dossier des annexes introuvable : {source_dir}")

            if source_dir == output_directory or source_dir in output_directory.parents:
                raise ValueError(
                    "Le dossier de sortie ne doit pas être situé "
                    "dans le dossier source des annexes."
                )

            for source in sorted(source_dir.rglob("*")):
                if source.is_symlink():
                    raise ValueError(f"Lien symbolique non pris en charge : {source}")

                if not source.is_file():
                    continue

                relative_path = source.relative_to(source_dir)
                if (
                    relative_path.name.casefold() == STARDT_FILENAME.casefold()
                ):
                    raise ValueError(
                        "Une annexe utilise le nom réservé "
                        f"au StaR-DT : {relative_path}"
                    )
                target = output_directory / relative_path
                resolved_target = target.resolve()

                if output_directory not in resolved_target.parents:
                    raise ValueError(f"Destination d'annexe hors du dossier : {target}")

                if resolved_target == receipt_path:
                    raise ValueError(
                        f"Une annexe porte un nom réservé au récépissé : {relative_path}"
                    )

                if target.exists():
                    if target.is_file() and filecmp.cmp(source, target, shallow=False):
                        continue

                    raise FileExistsError(f"Une annexe remplacerait un fichier existant : {target}")

                copies.append((source, relative_path))

        attachment_count = len(
            dossier_attachment_paths(
                output_directory,
                receipt_path,
                stardt_path=stardt_path,
            )
        ) + sum(
            _is_attachment_path(relative_path)
            for _, relative_path in copies
        )

        with TemporaryDirectory(
            prefix=".dict-finalisation-",
            dir=output_directory,
        ) as temp_dir:
            staging = Path(temp_dir)
            staged_receipt = staging / "receipt.pdf"

            staged_receipt.write_bytes(
                self._flatten_pdf(receipt_path.read_bytes(), attachment_count)
            )

            for source, relative_path in copies:
                staged_annex = staging / "annexes" / relative_path
                staged_annex.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, staged_annex)

            copied_paths = []

            for _, relative_path in copies:
                target = output_directory / relative_path
                target.parent.mkdir(parents=True, exist_ok=True)
                staged_annex = staging / "annexes" / relative_path

                try:
                    with target.open("xb") as destination, staged_annex.open("rb") as source:
                        shutil.copyfileobj(source, destination)
                except FileExistsError:
                    raise
                except Exception:
                    target.unlink(missing_ok=True)
                    raise

                copied_paths.append(target)
            try:
                staged_receipt.replace(receipt_path)
            except PermissionError as exc:
                raise PermissionError(
                    "Impossible de remplacer le récépissé. "
                    "Fermez-le dans votre lecteur PDF, puis réessayez."
                ) from exc

        return receipt_path, copied_paths

    @staticmethod
    def _flatten_pdf(content: bytes, attachment_count: int) -> bytes:
        reader = PdfReader(BytesIO(content))
        fields = reader.get_fields() or {}

        if any(field.get("/FT") == "/Sig" for field in fields.values()):
            raise ValueError("Ce PDF contient un champ de signature numérique.")

        writer = PdfWriter()

        try:
            writer.clone_document_from_reader(reader)
            if "NbPJ" in fields:
                writer.update_page_form_field_values(
                    None, {"NbPJ": str(attachment_count)}, auto_regenerate=False
                )

            for page in writer.pages:
                resources = DictionaryObject(
                    page.get("/Resources", DictionaryObject()).get_object()
                )
                xobjects = DictionaryObject(
                    resources.get("/XObject", DictionaryObject()).get_object()
                )
                commands = []

                for index, reference in enumerate(page.get("/Annots", [])):
                    widget = reference.get_object()

                    if widget.get("/Subtype") != "/Widget":
                        continue

                    # Ne pas rendre les champs invisibles ou masqués.
                    if int(widget.get("/F", 0)) & 3:
                        continue

                    name = widget.get_inherited("/T", "(sans nom)")
                    appearance = widget.get("/AP", DictionaryObject()).get_object()
                    normal = appearance.get("/N")

                    if normal is None:
                        value = widget.get_inherited("/V", "")

                        if str(value or "").strip():
                            raise ValueError(
                                f"Apparence absente pour le champ '{name}'. "
                                "Sauvegardez le PDF dans votre lecteur "
                                "avant de finaliser."
                            )

                        continue

                    normal = normal.get_object()

                    # Les cases à cocher possèdent une apparence
                    # différente selon leur état.
                    if not hasattr(normal, "get_data"):
                        state = widget.get(
                            "/AS",
                            widget.get_inherited("/V", "/Off"),
                        )
                        selected = normal.get(state)

                        if selected is None:
                            raise ValueError(f"Apparence introuvable pour le champ '{name}'.")

                        normal = selected.get_object()

                    appearance_ref = getattr(normal, "indirect_reference", None)

                    if appearance_ref is None:
                        raise ValueError(f"Apparence PDF non prise en charge : '{name}'.")

                    # Calculer le placement de l'apparence existante
                    # dans le rectangle du champ, sans modifier son texte.
                    x0, y0, x1, y1 = map(float, widget["/Rect"])
                    bx0, by0, bx1, by1 = map(float, normal["/BBox"])
                    a, b, c, d, e, f = map(
                        float,
                        normal.get("/Matrix", [1, 0, 0, 1, 0, 0]),
                    )

                    corners = [
                        (
                            a * x + c * y + e,
                            b * x + d * y + f,
                        )
                        for x, y in (
                            (bx0, by0),
                            (bx0, by1),
                            (bx1, by0),
                            (bx1, by1),
                        )
                    ]

                    left = min(x for x, _ in corners)
                    bottom = min(y for _, y in corners)
                    width = max(x for x, _ in corners) - left
                    height = max(y for _, y in corners) - bottom

                    if width <= 0 or height <= 0:
                        raise ValueError(f"Dimensions d'apparence invalides : '{name}'.")

                    sx = abs(x1 - x0) / width
                    sy = abs(y1 - y0) / height
                    tx = min(x0, x1) - sx * left
                    ty = min(y0, y1) - sy * bottom

                    resource_name = NameObject(f"/DICTField{index}")

                    while resource_name in xobjects:
                        resource_name = NameObject(f"{resource_name}_")

                    xobjects[resource_name] = appearance_ref

                    commands.append(
                        (
                            f"q {sx:.12g} 0 0 {sy:.12g} {tx:.12g} {ty:.12g} cm {resource_name} Do Q"
                        ).encode("ascii")
                    )

                if commands:
                    resources[NameObject("/XObject")] = xobjects
                    page[NameObject("/Resources")] = resources

                    original = page.get_contents()
                    original_data = original.get_data() if original is not None else b""

                    stream = DecodedStreamObject()
                    stream.set_data(b"q\n" + original_data + b"\nQ\n" + b"\n".join(commands))
                    page.replace_contents(stream)

            # Retirer les champs après intégration de leur apparence.
            writer.remove_annotations(subtypes="/Widget")
            writer.root_object.pop("/AcroForm", None)

            result = BytesIO()
            writer.write(result)
            return result.getvalue()

        finally:
            writer.close()
