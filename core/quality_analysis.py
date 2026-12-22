"""Heuristic image and geometry checks for lithophane preparation."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image

from core.lithophane_generator import LithophaneSettings


@dataclass(frozen=True)
class LithophaneQualityReport:
    contrast_stddev: float
    tonal_range: float
    mean_brightness: float
    warnings: tuple[str, ...]
    disclaimer: str


def analyze_lithophane_quality(
    image: Image.Image | np.ndarray,
    settings: LithophaneSettings,
    *,
    geometry_spacing_mm: tuple[float, float] | None = None,
    sample_count: int | None = None,
) -> LithophaneQualityReport:
    """Report measurable image/geometry risks without predicting print success."""
    pixels = (
        np.asarray(image.convert("L"), dtype=np.uint8)
        if isinstance(image, Image.Image)
        else np.asarray(image)
    )
    if pixels.ndim == 3:
        pixels = np.mean(pixels[..., :3], axis=2)
    if pixels.ndim != 2 or pixels.size == 0 or not np.isfinite(pixels).all():
        raise ValueError("Nie można przeanalizować pustego lub nieprawidłowego obrazu.")
    if np.any(pixels < 0) or np.any(pixels > 255):
        raise ValueError("Wartości obrazu muszą mieścić się w zakresie 0–255.")

    values = pixels.astype(np.float32)
    percentile_5, percentile_95 = np.percentile(values, [5, 95])
    tonal_range = float(percentile_95 - percentile_5)
    contrast = float(np.std(values))
    brightness = float(np.mean(values))
    warnings: list[str] = []

    if tonal_range < 55 or contrast < 25:
        warnings.append(
            "Zdjęcie ma niski kontrast tonalny; rozważ zwiększenie kontrastu przed generowaniem."
        )
    if brightness < 65:
        warnings.append(
            "Zdjęcie jest bardzo ciemne; sprawdź widoczność głównego motywu w podglądzie."
        )
    elif brightness > 190:
        warnings.append(
            "Zdjęcie jest bardzo jasne; część szczegółów może zlać się z jasnym tłem."
        )
    if settings.max_thickness_mm - settings.min_thickness_mm < 0.6:
        warnings.append(
            "Zakres grubości jest wąski; różnice przepuszczania światła mogą być słabo widoczne."
        )
    if settings.min_thickness_mm < 0.6:
        warnings.append(
            "Minimalna grubość jest mała i może być trudna do wydrukowania; zależy to od drukarki i filamentu."
        )
    if geometry_spacing_mm is not None and max(geometry_spacing_mm) > 0.8:
        warnings.append(
            "Odstęp próbek geometrii przekracza 0,8 mm; drobne detale obrazu mogą zostać utracone."
        )
    if sample_count is not None and sample_count > 200_000:
        warnings.append(
            "Siatka zawiera dużo próbek i może zwiększyć czas generowania, podglądu oraz eksportu."
        )

    return LithophaneQualityReport(
        contrast_stddev=contrast,
        tonal_range=tonal_range,
        mean_brightness=brightness,
        warnings=tuple(warnings),
        disclaimer=(
            "Analiza sprawdza obraz i parametry geometryczne. Nie przewiduje "
            "dokładnie wyniku druku ani właściwości konkretnego filamentu."
        ),
    )
