"""Litho Studio — Phase 1 local photo editor."""

from __future__ import annotations

import hashlib
from io import BytesIO

import streamlit as st
from dotenv import load_dotenv

from core.image_loader import load_image
from core.image_processing import ProcessingSettings, crop_to_aspect, process_image
from ui.lithophane_panel import render_lithophane_section
from ui.sidebar import (
    crop_controls,
    processing_controls,
    restore_crop_state,
    save_crop_state,
)


st.set_page_config(
    page_title="Litho Studio",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)
load_dotenv()

st.markdown(
    """
    <style>
    :root { color-scheme: dark; }
    .block-container {
        max-width: 1440px;
        padding-top: .75rem;
        padding-bottom: 3rem;
    }
    .hero { border-bottom: 1px solid #2b313c; padding-bottom: 1rem; margin-bottom: 1rem; }
    .hero p, .muted { color: #aab4c2; }
    [data-testid="stMetric"] {
        background: #171b22; border: 1px solid #343e4c;
        border-radius: 10px; padding: 12px 16px;
    }
    [data-testid^="stBaseButton-"] {
        min-height: 2.5rem;
        border: 1px solid #465365 !important;
        border-radius: 8px !important;
        font-weight: 600;
        transition: background-color .15s ease, border-color .15s ease, color .15s ease;
    }
    [data-testid="stBaseButton-secondary"] {
        background: #202833 !important;
        color: #e8edf5 !important;
    }
    [data-testid="stBaseButton-secondary"]:hover:not(:disabled) {
        background: #2b3645 !important;
        border-color: #7aa8f8 !important;
        color: #ffffff !important;
    }
    [data-testid="stBaseButton-primary"] {
        background: #4f8df7 !important;
        border-color: #4f8df7 !important;
        color: #ffffff !important;
    }
    [data-testid="stBaseButton-primary"]:hover:not(:disabled) {
        background: #3978e3 !important;
        border-color: #8ab4ff !important;
    }
    [data-testid^="stBaseButton-"]:focus-visible {
        outline: 2px solid #a9c8ff !important;
        outline-offset: 2px;
        box-shadow: none !important;
    }
    [data-testid^="stBaseButton-"]:disabled {
        background: #252a32 !important;
        border-color: #343a44 !important;
        color: #858e9b !important;
        opacity: .8;
        cursor: not-allowed;
    }
    [data-baseweb="select"] > div,
    [data-testid="stNumberInput"] input,
    [data-testid="stFileUploaderDropzone"] {
        border-radius: 8px;
    }
    .js-plotly-plot .modebar-group {
        background: rgba(23, 27, 34, .94);
        border: 1px solid #343e4c;
        border-radius: 7px;
    }
    .js-plotly-plot .modebar-btn path { fill: #b8c2d0 !important; }
    .js-plotly-plot .modebar-btn:hover path { fill: #ffffff !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="hero"><h1>Litho Studio</h1>'
    '<p>Przygotuj zdjęcie do dalszej pracy nad litofanią — lokalnie i bez utraty oryginału.</p></div>',
    unsafe_allow_html=True,
)

uploaded_files = st.file_uploader(
    "Wybierz zdjęcia",
    type=["jpg", "jpeg", "png"],
    accept_multiple_files=True,
    key="uploaded_images",
    help="Możesz dodać kilka zdjęć i przełączać aktywne zdjęcie.",
)

if not uploaded_files:
    st.info("Prześlij zdjęcie, aby rozpocząć. Przetwarzanie odbywa się lokalnie na tym komputerze.")
    st.markdown("**Etap 1:** import zdjęcia, kadrowanie i podgląd obróbki w skali szarości.")
    st.stop()

image_records: dict[str, tuple[str, bytes]] = {}
for uploaded in uploaded_files:
    image_bytes = uploaded.getvalue()
    image_id = hashlib.sha256(image_bytes).hexdigest()
    image_records.setdefault(image_id, (uploaded.name, image_bytes))

image_ids = list(image_records)
previous_image_ids = st.session_state.get("uploaded_image_ids", [])
added_image_ids = [
    image_id for image_id in image_ids if image_id not in previous_image_ids
]
previous_active_image_id = st.session_state.get("last_active_image_id")
if previous_active_image_id:
    save_crop_state(previous_active_image_id)

active_image_id = st.session_state.get("active_image_id")
if not previous_image_ids:
    active_image_id = image_ids[0]
elif added_image_ids:
    active_image_id = added_image_ids[-1]
elif active_image_id not in image_ids:
    active_image_id = image_ids[0]

st.session_state["uploaded_image_ids"] = image_ids
st.session_state["active_image_id"] = active_image_id
if len(image_ids) > 1:
    st.selectbox(
        "Aktywne zdjęcie",
        image_ids,
        format_func=lambda image_id: f"{image_records[image_id][0]} · {image_id[:10]}",
        key="active_image_id",
    )
active_image_id = st.session_state["active_image_id"]
restore_crop_state(active_image_id)

active_file_name, active_image_bytes = image_records[
    active_image_id
]
try:
    original, metadata = load_image(active_image_bytes)
except ValueError as exc:
    st.error(str(exc))
    st.stop()

settings, flips = processing_controls(active_image_id)
aspect_ratio, width_fraction, horizontal_position, vertical_position = crop_controls(
    original.width, original.height
)
save_crop_state(active_image_id)
st.session_state["last_active_image_id"] = active_image_id

cropped = crop_to_aspect(
    original,
    aspect_ratio,
    width_fraction,
    horizontal_position,
    vertical_position,
)
processed = process_image(cropped, settings, **flips)

st.subheader("Podgląd zdjęcia")
original_column, processed_column = st.columns(2, gap="large")
with original_column:
    st.markdown("**Przed obróbką — wybrany kadr**")
    st.image(cropped, width="stretch")
with processed_column:
    st.markdown("**Po obróbce — skala szarości**")
    st.image(processed, width="stretch")
with st.expander("Oryginalne zdjęcie (bez zmian)", expanded=False):
    st.image(original, width="stretch")

dimension_col, format_col, mode_col, size_col = st.columns(4)
dimension_col.metric("Wymiary", f"{metadata.width} × {metadata.height} px")
format_col.metric("Format", metadata.format)
mode_col.metric("Tryb źródłowy", metadata.mode)
size_col.metric("Rozmiar pliku", f"{metadata.file_size / 1024:.1f} KB")
details = []
if metadata.camera:
    details.append(f"Aparat: {metadata.camera}")
if metadata.captured_at:
    details.append(f"Data wykonania: {metadata.captured_at}")
if details:
    st.caption(" · ".join(details))

png_buffer = BytesIO()
processed.save(png_buffer, format="PNG")
st.download_button(
    "Pobierz przetworzone PNG",
    data=png_buffer.getvalue(),
    file_name="litho-studio-processed.png",
    mime="image/png",
)

unprocessed_crop = process_image(cropped, ProcessingSettings())
render_lithophane_section(processed, unprocessed_crop, active_file_name)
