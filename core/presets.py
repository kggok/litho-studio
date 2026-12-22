"""Deterministic photo-processing and flat-lithophane starting presets."""

from __future__ import annotations

from dataclasses import dataclass
from typing import MutableMapping

from core.image_processing import ProcessingSettings


@dataclass(frozen=True)
class PhotoPreset:
    settings: ProcessingSettings
    description: str
    intended_use: str


@dataclass(frozen=True)
class GeometryPreset:
    min_thickness_mm: float
    max_thickness_mm: float
    resolution_mm: float
    description: str
    intended_use: str


PHOTO_PRESETS: dict[str, PhotoPreset] = {
    "Natural": PhotoPreset(
        ProcessingSettings(),
        "Neutralny punkt wyjścia bez dodatkowego rozjaśniania ani wyostrzania.",
        "Zdjęcia z poprawnym oświetleniem i kontrastem.",
    ),
    "Pet / Fur": PhotoPreset(
        ProcessingSettings(contrast=1.1, sharpness=0.4, noise_reduction=0.5),
        "Delikatnie podkreśla fakturę sierści bez mocnego wyostrzania.",
        "Zwierzęta i zdjęcia z widoczną sierścią.",
    ),
    "Portrait": PhotoPreset(
        ProcessingSettings(contrast=1.05, gamma=1.05, sharpness=0.2, noise_reduction=1.0),
        "Łagodna korekta tonów i niewielka redukcja szumu.",
        "Portrety i zdjęcia twarzy.",
    ),
    "Dark Photo": PhotoPreset(
        ProcessingSettings(
            brightness=5,
            contrast=1.05,
            gamma=1.1,
            exposure=0.2,
            sharpness=0.2,
            noise_reduction=0.5,
        ),
        "Umiarkowanie rozjaśnia ciemne tony, zachowując możliwość ręcznej korekty.",
        "Zdjęcia lekko niedoświetlone.",
    ),
    "Low Contrast": PhotoPreset(
        ProcessingSettings(contrast=1.2, sharpness=0.2),
        "Zwiększa separację tonów w obrazie o małym kontraście.",
        "Zdjęcia płaskie tonalnie lub z małą różnicą jasności.",
    ),
    "Fine Details": PhotoPreset(
        ProcessingSettings(contrast=1.05, sharpness=0.5),
        "Stosuje lekkie wyostrzenie bez rozmywania drobnych elementów.",
        "Zdjęcia z drobnymi, istotnymi detalami.",
    ),
}


GEOMETRY_PRESETS: dict[str, GeometryPreset] = {
    "Standard": GeometryPreset(
        min_thickness_mm=0.8,
        max_thickness_mm=3.0,
        resolution_mm=0.4,
        description="Zrównoważone ustawienie początkowe dla ogólnych zastosowań.",
        intended_use="Uniwersalny punkt wyjścia.",
    ),
    "High Contrast": GeometryPreset(
        min_thickness_mm=0.8,
        max_thickness_mm=3.5,
        resolution_mm=0.4,
        description="Szerszy zakres grubości może zwiększyć różnicę tonalną modelu.",
        intended_use="Zdjęcia wymagające mocniejszego rozdzielenia jasnych i ciemnych tonów.",
    ),
    "Fine Details": GeometryPreset(
        min_thickness_mm=0.8,
        max_thickness_mm=3.0,
        resolution_mm=0.25,
        description="Gęstsza siatka próbek zachowuje więcej przestrzennych detali.",
        intended_use="Obrazy z drobnymi elementami, kosztem większej siatki.",
    ),
}


PHOTO_PRESET_LABELS = {
    "Natural": "Naturalny",
    "Pet / Fur": "Zwierzęta / sierść",
    "Portrait": "Portret",
    "Dark Photo": "Ciemne zdjęcie",
    "Low Contrast": "Niski kontrast",
    "Fine Details": "Drobne detale",
}

GEOMETRY_PRESET_LABELS = {
    "Standard": "Standardowy",
    "High Contrast": "Wysoki kontrast",
    "Fine Details": "Drobne detale",
}


def apply_photo_preset(state: MutableMapping[str, object], name: str) -> None:
    """Write preset processing values to their Streamlit widget state keys."""
    try:
        settings = PHOTO_PRESETS[name].settings
    except KeyError as exc:
        raise ValueError(f"Nieznany preset zdjęcia: {name}") from exc

    state["photo_brightness"] = settings.brightness
    state["photo_contrast"] = settings.contrast
    state["photo_gamma"] = settings.gamma
    state["photo_exposure"] = settings.exposure
    state["photo_sharpness"] = settings.sharpness
    state["photo_blur"] = settings.blur
    state["photo_noise_reduction"] = settings.noise_reduction
    state["photo_grayscale_mode"] = settings.grayscale_mode
    state["photo_weight_red"] = settings.custom_weights[0]
    state["photo_weight_green"] = settings.custom_weights[1]
    state["photo_weight_blue"] = settings.custom_weights[2]


def apply_geometry_preset(state: MutableMapping[str, object], name: str) -> None:
    """Write geometry preset values to the existing lithophane widget keys."""
    try:
        preset = GEOMETRY_PRESETS[name]
    except KeyError as exc:
        raise ValueError(f"Nieznany preset geometrii: {name}") from exc

    state["litho_min_thickness"] = preset.min_thickness_mm
    state["litho_max_thickness"] = preset.max_thickness_mm
    state["litho_resolution_mm"] = preset.resolution_mm
