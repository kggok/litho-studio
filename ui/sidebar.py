"""Image-processing controls for the Streamlit sidebar."""

from __future__ import annotations

import streamlit as st

from core.image_processing import ProcessingSettings
from core.presets import (
    PHOTO_PRESETS,
    PHOTO_PRESET_LABELS,
    apply_photo_preset,
)


_CROP_DEFAULTS = {
    "crop_aspect": "Oryginalne",
    "crop_width_percent": 100,
    "crop_horizontal_position": 50,
    "crop_vertical_position": 50,
}
_CROP_ASPECTS = {"Oryginalne", "1:1", "4:3", "3:2", "16:9", "2:3", "9:16"}


def _session_default(key: str, value: object) -> None:
    if key not in st.session_state:
        st.session_state[key] = value


def save_crop_state(image_id: str) -> None:
    """Persist the current crop widgets under the active image's content hash."""
    if not all(key in st.session_state for key in _CROP_DEFAULTS):
        return

    states = st.session_state.get("crop_states_by_image", {})
    states = dict(states) if isinstance(states, dict) else {}
    states[image_id] = {
        key: st.session_state[key]
        for key in _CROP_DEFAULTS
    }
    st.session_state["crop_states_by_image"] = states


def restore_crop_state(image_id: str) -> None:
    """Restore a saved crop state or initialize safe defaults for this image."""
    states = st.session_state.get("crop_states_by_image", {})
    saved = states.get(image_id, {}) if isinstance(states, dict) else {}

    for key, default in _CROP_DEFAULTS.items():
        value = saved.get(key, default) if isinstance(saved, dict) else default
        if key == "crop_aspect":
            valid = value in _CROP_ASPECTS
        elif key == "crop_width_percent":
            valid = (
                isinstance(value, int)
                and not isinstance(value, bool)
                and 25 <= value <= 100
            )
        else:
            valid = (
                isinstance(value, int)
                and not isinstance(value, bool)
                and 0 <= value <= 100
            )
        st.session_state[key] = value if valid else default


def _apply_selected_photo_preset() -> None:
    apply_photo_preset(st.session_state, st.session_state["photo_preset"])


def _reset_photo_editor(image_id: str) -> None:
    st.session_state["photo_preset"] = "Natural"
    apply_photo_preset(st.session_state, "Natural")
    st.session_state["photo_negative"] = False
    st.session_state["photo_flip_horizontal"] = False
    st.session_state["photo_flip_vertical"] = False
    for key, value in _CROP_DEFAULTS.items():
        st.session_state[key] = value
    states = st.session_state.get("crop_states_by_image", {})
    states = dict(states) if isinstance(states, dict) else {}
    states[image_id] = dict(_CROP_DEFAULTS)
    st.session_state["crop_states_by_image"] = states


def processing_controls(
    image_id: str,
) -> tuple[ProcessingSettings, dict[str, float | bool]]:
    st.sidebar.header("Obróbka zdjęcia")
    st.sidebar.caption("Każda zmiana jest odwracalna — oryginał pozostaje bez zmian.")

    _session_default("photo_preset", "Natural")
    if "photo_brightness" not in st.session_state:
        apply_photo_preset(st.session_state, st.session_state["photo_preset"])
    st.sidebar.selectbox(
        "Preset zdjęcia",
        tuple(PHOTO_PRESETS),
        format_func=lambda name: PHOTO_PRESET_LABELS[name],
        key="photo_preset",
        on_change=_apply_selected_photo_preset,
    )
    selected_preset = PHOTO_PRESETS[st.session_state["photo_preset"]]
    st.sidebar.caption(
        f"Wybrany profil: {PHOTO_PRESET_LABELS[st.session_state['photo_preset']]}. "
        f"{selected_preset.description} Zastosowanie: {selected_preset.intended_use}"
    )
    st.sidebar.button(
        "Przywróć oryginał",
        key="photo_reset_original",
        width="stretch",
        on_click=_reset_photo_editor,
        args=(image_id,),
        help="Resetuje obróbkę, odbicia i kadr; nie zmienia przesłanego pliku.",
    )

    brightness = st.sidebar.slider(
        "Jasność", -100, 100, key="photo_brightness",
        help="Dodaje lub odejmuje jasność.",
    )
    contrast = st.sidebar.slider(
        "Kontrast", 0.0, 3.0, step=0.05, key="photo_contrast"
    )
    gamma = st.sidebar.slider("Gamma", 0.2, 3.0, step=0.05, key="photo_gamma")
    exposure = st.sidebar.slider(
        "Ekspozycja (EV)", -3.0, 3.0, step=0.1, key="photo_exposure"
    )
    sharpness = st.sidebar.slider(
        "Wyostrzanie", 0.0, 3.0, step=0.1, key="photo_sharpness"
    )
    blur = st.sidebar.slider("Rozmycie", 0.0, 5.0, step=0.1, key="photo_blur")
    noise_reduction = st.sidebar.slider(
        "Redukcja szumu", 0.0, 20.0, step=0.5, key="photo_noise_reduction"
    )

    st.sidebar.subheader("Konwersja do skali szarości")
    mode = st.sidebar.selectbox(
        "Metoda",
        ["Luminance", "Average", "Custom"],
        format_func={
            "Luminance": "Luminancja",
            "Average": "Średnia",
            "Custom": "Własne wagi",
        }.__getitem__,
        key="photo_grayscale_mode",
    )
    _session_default("photo_weight_red", 0.299)
    _session_default("photo_weight_green", 0.587)
    _session_default("photo_weight_blue", 0.114)
    if mode == "Custom":
        red = st.sidebar.slider(
            "Udział czerwieni", 0.0, 1.0, step=0.01, key="photo_weight_red"
        )
        green = st.sidebar.slider(
            "Udział zieleni", 0.0, 1.0, step=0.01, key="photo_weight_green"
        )
        blue = st.sidebar.slider(
            "Udział błękitu", 0.0, 1.0, step=0.01, key="photo_weight_blue"
        )
        weights = (red, green, blue)
    else:
        weights = (0.299, 0.587, 0.114)

    negative = st.sidebar.checkbox("Negatyw", key="photo_negative")
    flip_horizontal = st.sidebar.checkbox(
        "Odbicie poziome", key="photo_flip_horizontal"
    )
    flip_vertical = st.sidebar.checkbox(
        "Odbicie pionowe", key="photo_flip_vertical"
    )
    settings = ProcessingSettings(
        brightness=brightness,
        contrast=contrast,
        gamma=gamma,
        exposure=exposure,
        sharpness=sharpness,
        blur=blur,
        noise_reduction=noise_reduction,
        grayscale_mode=mode,
        custom_weights=weights,
        negative=negative,
    )
    return settings, {
        "flip_horizontal": flip_horizontal,
        "flip_vertical": flip_vertical,
    }


def crop_controls(width: int, height: int) -> tuple[float, float, float, float]:
    """Return aspect ratio and crop width/positions normalized to the 0–1 range."""
    st.subheader("Kadrowanie")
    ratios = {
        "Oryginalne": width / height,
        "1:1": 1.0,
        "4:3": 4 / 3,
        "3:2": 3 / 2,
        "16:9": 16 / 9,
        "2:3": 2 / 3,
        "9:16": 9 / 16,
    }
    _session_default("crop_aspect", "Oryginalne")
    _session_default("crop_width_percent", 100)
    _session_default("crop_horizontal_position", 50)
    _session_default("crop_vertical_position", 50)
    selected = st.selectbox(
        "Proporcje kadru", list(ratios), key="crop_aspect"
    )
    col1, col2 = st.columns(2)
    with col1:
        width_percent = st.slider(
            "Szerokość kadru (%)", 25, 100, step=1, key="crop_width_percent"
        )
        horizontal_position = st.slider(
            "Pozycja pozioma", 0, 100, step=1, key="crop_horizontal_position"
        )
    with col2:
        vertical_position = st.slider(
            "Pozycja pionowa", 0, 100, step=1, key="crop_vertical_position"
        )
        st.caption(
            "Pozycja 0% oznacza górę/lewą krawędź, 100% — dół/prawą krawędź."
        )
    return (
        ratios[selected],
        width_percent / 100,
        horizontal_position / 100,
        vertical_position / 100,
    )
