"""Construction and validation of printable closed height-map solids."""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
import trimesh


@dataclass(frozen=True)
class MeshValidation:
    is_watertight: bool
    winding_consistent: bool
    positive_volume: bool
    vertex_count: int
    triangle_count: int
    dimensions_mm: tuple[float, float, float]
    volume_mm3: float


def build_solid_heightmap_mesh(
    height_map: np.ndarray,
    width_mm: float,
    height_mm: float,
) -> trimesh.Trimesh:
    """Build a closed solid with a relief front, flat Z=0 back, and side walls."""
    heights = np.asarray(height_map, dtype=np.float64)
    if heights.ndim != 2 or min(heights.shape) < 2:
        raise ValueError("Mapa wysokości musi mieć co najmniej 2 wiersze i 2 kolumny.")
    if not np.isfinite(heights).all() or np.any(heights <= 0):
        raise ValueError("Wysokości muszą być skończone i większe od zera.")
    if not math.isfinite(width_mm) or not math.isfinite(height_mm):
        raise ValueError("Wymiary modelu muszą być liczbami skończonymi.")
    if width_mm <= 0 or height_mm <= 0:
        raise ValueError("Szerokość i wysokość modelu muszą być większe od zera.")

    rows, columns = heights.shape
    x_coordinates = np.linspace(0.0, width_mm, columns, dtype=np.float64)
    y_coordinates = np.linspace(0.0, height_mm, rows, dtype=np.float64)
    x_grid, y_grid = np.meshgrid(x_coordinates, y_coordinates)
    front_vertices = np.column_stack(
        (x_grid.ravel(), y_grid.ravel(), heights.ravel())
    )
    back_vertices = front_vertices.copy()
    back_vertices[:, 2] = 0.0
    vertices = np.concatenate((front_vertices, back_vertices), axis=0)

    front_count = rows * columns
    upper_left = (
        np.arange(rows - 1, dtype=np.int64)[:, None] * columns
        + np.arange(columns - 1, dtype=np.int64)[None, :]
    ).ravel()
    upper_right = upper_left + 1
    lower_left = upper_left + columns
    lower_right = lower_left + 1

    front_faces = np.concatenate(
        (
            np.column_stack((upper_left, upper_right, lower_right)),
            np.column_stack((upper_left, lower_right, lower_left)),
        ),
        axis=0,
    )
    back_faces = np.concatenate(
        (
            np.column_stack(
                (upper_left + front_count, lower_right + front_count, upper_right + front_count)
            ),
            np.column_stack(
                (upper_left + front_count, lower_left + front_count, lower_right + front_count)
            ),
        ),
        axis=0,
    )

    perimeter = list(range(columns))
    perimeter.extend(row * columns + columns - 1 for row in range(1, rows))
    perimeter.extend((rows - 1) * columns + column for column in range(columns - 2, -1, -1))
    perimeter.extend(row * columns for row in range(rows - 2, 0, -1))
    starts = np.asarray(perimeter, dtype=np.int64)
    ends = np.roll(starts, -1)
    side_faces = np.concatenate(
        (
            np.column_stack((starts, starts + front_count, ends + front_count)),
            np.column_stack((starts, ends + front_count, ends)),
        ),
        axis=0,
    )

    faces = np.concatenate((front_faces, back_faces, side_faces), axis=0)
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)
    validate_mesh(mesh, expected_width_mm=width_mm, expected_height_mm=height_mm)
    return mesh


def validate_mesh(
    mesh: trimesh.Trimesh,
    *,
    expected_width_mm: float | None = None,
    expected_height_mm: float | None = None,
) -> MeshValidation:
    """Validate mesh closure, orientation, dimensions, and non-degenerate faces."""
    if len(mesh.vertices) == 0 or len(mesh.faces) == 0:
        raise ValueError("Siatka 3D jest pusta.")
    if not np.isfinite(mesh.vertices).all():
        raise ValueError("Siatka zawiera nieprawidłowe współrzędne.")
    if not np.isfinite(mesh.area_faces).all() or np.any(mesh.area_faces <= 1e-12):
        raise ValueError("Siatka zawiera zdegenerowane trójkąty.")

    dimensions = np.asarray(mesh.extents, dtype=np.float64)
    if not np.isfinite(dimensions).all() or np.any(dimensions <= 0):
        raise ValueError("Wymiary siatki muszą być dodatnie i skończone.")
    for axis, expected in ((0, expected_width_mm), (1, expected_height_mm)):
        if expected is not None and not math.isclose(
            float(dimensions[axis]), expected, rel_tol=1e-7, abs_tol=1e-6
        ):
            raise ValueError("Wymiary siatki nie zgadzają się z ustawieniami modelu.")

    watertight = bool(mesh.is_watertight)
    winding_consistent = bool(mesh.is_winding_consistent)
    volume = float(mesh.volume)
    positive_volume = math.isfinite(volume) and volume > 0
    if not watertight:
        raise ValueError("Siatka nie jest zamknięta (watertight).")
    if not winding_consistent:
        raise ValueError("Orientacja ścian siatki jest niespójna.")
    if not positive_volume:
        raise ValueError("Objętość siatki musi być dodatnia.")

    return MeshValidation(
        is_watertight=watertight,
        winding_consistent=winding_consistent,
        positive_volume=positive_volume,
        vertex_count=len(mesh.vertices),
        triangle_count=len(mesh.faces),
        dimensions_mm=tuple(float(value) for value in dimensions),
        volume_mm3=volume,
    )
