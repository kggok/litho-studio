"""Local grayscale-to-thickness mapping and flat lithophane mesh generation."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable

import cv2
import numpy as np
from PIL import Image
import trimesh

from core.geometry import build_solid_heightmap_mesh


ProgressCallback = Callable[[float, str], None]


@dataclass(frozen=True)
class LithophaneSettings:
    width_mm: float = 125.0
    height_mm: float = 170.0
    min_thickness_mm: float = 0.8
    max_thickness_mm: float = 3.0
    border_mm: float = 2.0
    resolution_mm: float = 0.4
    invert: bool = False


@dataclass(frozen=True)
class LithophaneResult:
    mesh: trimesh.Trimesh
    height_map: np.ndarray
    sample_count: int
    sample_spacing_mm: tuple[float, float]
    warnings: tuple[str, ...]


def map_grayscale_to_thickness(
    grayscale: np.ndarray,
    min_thickness_mm: float,
    max_thickness_mm: float,
    *,
    invert: bool = False,
) -> np.ndarray:
    """Map black to maximum thickness and white to minimum thickness by default."""
    try:
        minimum = float(min_thickness_mm)
        maximum = float(max_thickness_mm)
    except (TypeError, ValueError) as exc:
        raise ValueError("Grubości muszą być poprawnymi wartościami liczbowymi.") from exc
    if not math.isfinite(minimum) or minimum <= 0:
        raise ValueError("Minimalna grubość musi być większa od zera.")
    if not math.isfinite(maximum) or maximum <= minimum:
        raise ValueError("Maksymalna grubość musi być większa od minimalnej.")

    values = np.asarray(grayscale)
    if not np.issubdtype(values.dtype, np.number) or np.issubdtype(
        values.dtype, np.complexfloating
    ):
        raise ValueError("Obraz musi zawierać wartości liczbowe.")
    if values.size == 0 or not np.isfinite(values).all():
        raise ValueError("Obraz musi zawierać skończone wartości pikseli.")
    if np.any(values < 0) or np.any(values > 255):
        raise ValueError("Wartości obrazu muszą mieścić się w zakresie 0–255.")

    normalized = values.astype(np.float32) / 255.0
    if invert:
        normalized = 1.0 - normalized
    return maximum - normalized * (maximum - minimum)


def _validate_settings(settings: LithophaneSettings, max_samples: int) -> None:
    for name, value in (
        ("Szerokość", settings.width_mm),
        ("Wysokość", settings.height_mm),
        ("Rozdzielczość geometrii", settings.resolution_mm),
    ):
        if not isinstance(value, (int, float, np.number)) or not math.isfinite(
            float(value)
        ) or value <= 0:
            raise ValueError(f"{name} musi być większa od zera.")
    if (
        not isinstance(settings.border_mm, (int, float, np.number))
        or not math.isfinite(float(settings.border_mm))
        or settings.border_mm < 0
    ):
        raise ValueError("Grubość obramowania nie może być ujemna.")
    if settings.border_mm * 2 >= min(settings.width_mm, settings.height_mm):
        raise ValueError("Obramowanie musi być mniejsze niż połowa krótszego boku.")
    if max_samples < 4:
        raise ValueError("Limit próbek geometrii musi wynosić co najmniej 4.")
    map_grayscale_to_thickness(
        np.asarray([0], dtype=np.uint8),
        settings.min_thickness_mm,
        settings.max_thickness_mm,
    )


def _grayscale_array(image: Image.Image | np.ndarray) -> np.ndarray:
    if isinstance(image, Image.Image):
        return np.asarray(image.convert("L"), dtype=np.uint8)
    pixels = np.asarray(image)
    if not np.issubdtype(pixels.dtype, np.number) or np.issubdtype(
        pixels.dtype, np.complexfloating
    ):
        raise ValueError("Obraz musi zawierać wartości liczbowe.")
    if pixels.ndim == 3:
        if pixels.shape[2] not in (3, 4):
            raise ValueError("Kolorowy obraz musi mieć 3 kanały RGB lub 4 kanały RGBA.")
        if (
            not np.isfinite(pixels).all()
            or np.any(pixels < 0)
            or np.any(pixels > 255)
        ):
            raise ValueError("Wartości obrazu muszą mieścić się w zakresie 0–255.")
        pixels = cv2.cvtColor(
            np.rint(pixels[:, :, :3]).astype(np.uint8), cv2.COLOR_RGB2GRAY
        )
    if pixels.ndim != 2 or min(pixels.shape) < 1:
        raise ValueError("Obraz wejściowy musi być obrazem w skali szarości.")
    if not np.isfinite(pixels).all() or np.any(pixels < 0) or np.any(pixels > 255):
        raise ValueError("Wartości obrazu muszą mieścić się w zakresie 0–255.")
    return np.rint(pixels).astype(np.uint8)


def _bounded_grid(
    width_mm: float,
    height_mm: float,
    resolution_mm: float,
    max_samples: int,
) -> tuple[int, int, bool]:
    columns = max(2, int(math.ceil(width_mm / resolution_mm)) + 1)
    rows = max(2, int(math.ceil(height_mm / resolution_mm)) + 1)
    requested_count = rows * columns
    if requested_count <= max_samples:
        return rows, columns, False

    scale = math.sqrt(max_samples / requested_count)
    rows = max(2, int(math.floor((rows - 1) * scale)) + 1)
    columns = max(2, int(math.floor((columns - 1) * scale)) + 1)
    while rows * columns > max_samples:
        if rows >= columns and rows > 2:
            rows -= 1
        elif columns > 2:
            columns -= 1
        else:
            raise ValueError("Limit próbek jest zbyt niski dla tej geometrii.")
    return rows, columns, True


def generate_lithophane(
    image: Image.Image | np.ndarray,
    settings: LithophaneSettings,
    *,
    max_samples: int = 300_000,
    progress_callback: ProgressCallback | None = None,
) -> LithophaneResult:
    """Create a watertight flat lithophane mesh from a grayscale image.

    The border is a flat margin at the configured minimum thickness. The mesh
    dimensions include this margin and are exactly the requested physical size.
    """
    _validate_settings(settings, max_samples)

    def report(progress: float, message: str) -> None:
        if progress_callback is not None:
            progress_callback(progress, message)

    grayscale = _grayscale_array(image)
    rows, columns, capped = _bounded_grid(
        settings.width_mm,
        settings.height_mm,
        settings.resolution_mm,
        max_samples,
    )
    x_coordinates = np.linspace(0.0, settings.width_mm, columns)
    y_coordinates = np.linspace(0.0, settings.height_mm, rows)
    inner_columns = np.flatnonzero(
        (x_coordinates >= settings.border_mm)
        & (x_coordinates <= settings.width_mm - settings.border_mm)
    )
    inner_rows = np.flatnonzero(
        (y_coordinates >= settings.border_mm)
        & (y_coordinates <= settings.height_mm - settings.border_mm)
    )
    if inner_columns.size < 2 or inner_rows.size < 2:
        raise ValueError(
            "Rozdzielczość geometrii jest zbyt mała dla wybranego obramowania."
        )

    warnings: list[str] = []
    if capped:
        warnings.append(
            "Ograniczono liczbę próbek geometrii; szczegóły drobniejsze od "
            "zwiększonego odstępu próbek zostaną uproszczone."
        )
    if grayscale.shape != (inner_rows.size, inner_columns.size):
        warnings.append(
            "Zdjęcie przeskalowano filtrem Lanczos do siatki geometrii; "
            "detale mniejsze od odstępu próbek mogą zostać uśrednione."
        )

    report(0.1, "Przygotowywanie mapy wysokości")
    resized = Image.fromarray(grayscale).resize(
        (inner_columns.size, inner_rows.size),
        resample=Image.Resampling.LANCZOS,
    )
    image_samples = np.asarray(resized, dtype=np.uint8)
    inner_heights = map_grayscale_to_thickness(
        image_samples,
        settings.min_thickness_mm,
        settings.max_thickness_mm,
        invert=settings.invert,
    )

    height_map = np.full(
        (rows, columns), settings.min_thickness_mm, dtype=np.float32
    )
    height_map[np.ix_(inner_rows, inner_columns)] = inner_heights
    report(0.55, "Budowanie zamkniętej siatki 3D")
    mesh = build_solid_heightmap_mesh(
        height_map, settings.width_mm, settings.height_mm
    )
    report(0.9, "Sprawdzanie poprawności siatki")

    spacing = (
        settings.width_mm / (columns - 1),
        settings.height_mm / (rows - 1),
    )
    if capped:
        warnings.append(
            f"Rzeczywisty odstęp próbek wynosi około "
            f"{spacing[0]:.2f} × {spacing[1]:.2f} mm."
        )
    report(1.0, "Litofania gotowa")
    return LithophaneResult(
        mesh=mesh,
        height_map=height_map,
        sample_count=rows * columns,
        sample_spacing_mm=spacing,
        warnings=tuple(warnings),
    )


def create_preview_mesh(
    result: LithophaneResult,
    settings: LithophaneSettings,
    *,
    max_samples: int = 12_000,
) -> trimesh.Trimesh:
    """Build a lower-resolution preview without changing the export mesh."""
    rows, columns = result.height_map.shape
    if rows * columns <= max_samples:
        return result.mesh
    preview_rows, preview_columns, _ = _bounded_grid(
        settings.width_mm,
        settings.height_mm,
        max(settings.width_mm, settings.height_mm)
        / max(1, int(math.sqrt(max_samples))),
        max_samples,
    )
    reduced = cv2.resize(
        result.height_map,
        (preview_columns, preview_rows),
        interpolation=cv2.INTER_AREA,
    )
    return build_solid_heightmap_mesh(
        reduced, settings.width_mm, settings.height_mm
    )
