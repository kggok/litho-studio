"""Image-processing controls for the Streamlit sidebar."""

from __future__ import annotations

import streamlit as st

from core.image_processing import ProcessingSettings


def processing_controls() -> tuple[ProcessingSettings, dict[str, float | bool]]:
    st.sidebar.header("Obróbka zdjęcia")
    st.sidebar.caption("Każda zmiana jest odwracalna — oryginał pozostaje bez zmian.")

    brightness = st.sidebar.slider("Jasność", -100, 100, 0, help="Dodaje lub odejmuje jasność.")
    contrast = st.sidebar.slider("Kontrast", 0.0, 3.0, 1.0, 0.05)
    gamma = st.sidebar.slider("Gamma", 0.2, 3.0, 1.0, 0.05)
    exposure = st.sidebar.slider("Ekspozycja (EV)", -3.0, 3.0, 0.0, 0.1)
    sharpness = st.sidebar.slider("Wyostrzanie", 0.0, 3.0, 0.0, 0.1)
    blur = st.sidebar.slider("Rozmycie", 0.0, 5.0, 0.0, 0.1)
    noise_reduction = st.sidebar.slider("Redukcja szumu", 0.0, 20.0, 0.0, 0.5)

    st.sidebar.subheader("Konwersja do skali szarości")
    mode = st.sidebar.selectbox(
        "Metoda", ["Luminancja", "Średnia", "Własne wagi"], index=0
    )
    if mode == "Własne wagi":
        red = st.sidebar.slider("Udział czerwieni", 0.0, 1.0, 0.299, 0.01)
        green = st.sidebar.slider("Udział zieleni", 0.0, 1.0, 0.587, 0.01)
        blue = st.sidebar.slider("Udział błękitu", 0.0, 1.0, 0.114, 0.01)
        weights = (red, green, blue)
    else:
        weights = (0.299, 0.587, 0.114)

    negative = st.sidebar.checkbox("Negatyw")
    flip_horizontal = st.sidebar.checkbox("Odbicie poziome")
    flip_vertical = st.sidebar.checkbox("Odbicie pionowe")
    settings = ProcessingSettings(
        brightness=brightness,
        contrast=contrast,
        gamma=gamma,
        exposure=exposure,
        sharpness=sharpness,
        blur=blur,
        noise_reduction=noise_reduction,
        grayscale_mode={
            "Luminancja": "Luminance",
            "Średnia": "Average",
            "Własne wagi": "Custom",
        }[mode],
        custom_weights=weights,
        negative=negative,
    )
    return settings, {
        "flip_horizontal": flip_horizontal,
        "flip_vertical": flip_vertical,
    }


def crop_controls(width: int, height: int) -> tuple[float, float, float, float]:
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
    selected = st.selectbox("Proporcje kadru", list(ratios))
    col1, col2 = st.columns(2)
    with col1:
        width_fraction = st.slider("Szerokość kadru (%)", 25, 100, 100, 1) / 100
        horizontal_position = st.slider("Pozycja pozioma", 0, 100, 50, 1) / 100
    with col2:
        vertical_position = st.slider("Pozycja pionowa", 0, 100, 50, 1) / 100
        st.caption(
            "Pozycja 0% oznacza górę/lewą krawędź, 100% — dół/prawą krawędź."
        )
    return ratios[selected], width_fraction, horizontal_position, vertical_position
