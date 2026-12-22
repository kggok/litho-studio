"""Validated binary STL export utilities."""

from __future__ import annotations

from io import BytesIO

import trimesh

from core.geometry import MeshValidation, validate_mesh


def export_stl(mesh: trimesh.Trimesh) -> bytes:
    """Validate a mesh and serialize it to a binary STL byte string."""
    validate_mesh(mesh)
    try:
        output = BytesIO()
        mesh.export(file_obj=output, file_type="stl")
    except (OSError, ValueError, TypeError) as exc:
        raise RuntimeError(f"Nie udało się utworzyć pliku STL: {exc}") from exc
    data = output.getvalue()
    if len(data) < 84:
        raise RuntimeError("Wyeksportowany plik STL jest niekompletny.")
    return data


def mesh_report(mesh: trimesh.Trimesh) -> MeshValidation:
    """Return a fresh validation report for display before STL download."""
    return validate_mesh(mesh)
