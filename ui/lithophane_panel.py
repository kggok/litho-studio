"""Streamlit controls, preview, and STL download for flat lithophanes."""

from __future__ import annotations

from dataclasses import asdict
import hashlib
import re
import unicodedata

import numpy as np
import plotly.graph_objects as go
import streamlit as st
import trimesh
from PIL import Image

from core.export import export_stl, mesh_report
from core.lithophane_generator import (
    LithophaneResult,
    LithophaneSettings,
    create_preview_mesh,
    generate_lithophane,
)
from core.quality_analysis import analyze_lithophane_quality


def _session_default(key: str, value: object) -> None:
    if key not in st.session_state:
        st.session_state[key] = value


def _result_key(image: Image.Image, settings: LithophaneSettings, max_samples: int) -> str:
    digest = hashlib.sha256()
    digest.update(f"{image.width}x{image.height}".encode("ascii"))
    digest.update(image.tobytes())
    digest.update(repr(asdict(settings)).encode("utf-8"))
    digest.update(str(max_samples).encode("ascii"))
    return digest.hexdigest()


def _model_figure(mesh: trimesh.Trimesh) -> go.Figure:
    vertices = mesh.vertices
    faces = mesh.faces
    figure = go.Figure(
        data=[
            go.Mesh3d(
                x=vertices[:, 0],
                y=vertices[:, 1],
                z=vertices[:, 2],
                i=faces[:, 0],
                j=faces[:, 1],
                k=faces[:, 2],
                color="#b9c9de",
                flatshading=True,
                lighting={
                    "ambient": 0.55,
                    "diffuse": 0.8,
                    "specular": 0.12,
                    "roughness": 0.72,
                },
                lightposition={"x": 100, "y": 120, "z": 180},
                hovertemplate="X: %{x:.2f} mm<br>Y: %{y:.2f} mm<br>Z: %{z:.2f} mm<extra></extra>",
            )
        ]
    )
    camera_views = (
        ("Przód", {"eye": {"x": 0, "y": 0, "z": 2.5}, "up": {"x": 0, "y": 1, "z": 0}}),
        ("Tył", {"eye": {"x": 0, "y": 0, "z": -2.5}, "up": {"x": 0, "y": 1, "z": 0}}),
        ("Bok", {"eye": {"x": 2.5, "y": 0, "z": 0}, "up": {"x": 0, "y": 0, "z": 1}}),
    )
    figure.update_layout(
        template="plotly_dark",
        margin={"l": 0, "r": 0, "t": 12, "b": 0},
        height=560,
        scene={
            "xaxis_title": "X (mm)",
            "yaxis_title": "Y (mm)",
            "zaxis_title": "Z (mm)",
            "aspectmode": "data",
            "camera": camera_views[0][1],
        },
        updatemenus=[
            {
                "type": "buttons",
                "direction": "right",
                "x": 0,
                "y": 1.08,
                "buttons": [
                    {
                        "label": label,
                        "method": "relayout",
                        "args": [{"scene.camera": camera}],
                    }
                    for label, camera in camera_views
                ],
            }
        ],
    )
    return figure


def _download_name(source_name: str, settings: LithophaneSettings) -> str:
    stem = source_name.rsplit(".", 1)[0]
    normalized = unicodedata.normalize("NFKD", stem).encode("ascii", "ignore").decode()
    safe_stem = re.sub(r"[^a-zA-Z0-9]+", "_", normalized).strip("_").lower() or "zdjecie"
    width = f"{settings.width_mm:g}".replace(".", "_")
    height = f"{settings.height_mm:g}".replace(".", "_")
    return f"litofania_{safe_stem}_{width}x{height}mm.stl"


def render_lithophane_section(
    processed_image: Image.Image,
    unprocessed_crop: Image.Image,
    source_name: str,
) -> None:
    """Render the generator using the existing editor's image outputs."""
    st.header("LITOFANIA 3D")
    st.caption(
        "Generowanie i eksport działają lokalnie. Podgląd pokazuje geometrię "
        "modelu; nie przewiduje dokładnie efektu druku."
    )

    left, right = st.columns([1, 1.35], gap="large")
    with left:
        image_choice = st.radio(
            "Obraz źródłowy",
            ["Użyj przetworzonego obrazu", "Użyj zdjęcia bez obróbki"],
            horizontal=False,
            key="litho_image_choice",
        )
        source_image = (
            processed_image
            if image_choice == "Użyj przetworzonego obrazu"
            else unprocessed_crop
        )

        with st.expander("Wymiary i grubość", expanded=True):
            _session_default("litho_width_mm", 125.0)
            width_mm = st.number_input(
                "Szerokość (mm)",
                min_value=1.0,
                max_value=500.0,
                step=1.0,
                key="litho_width_mm",
            )
            _session_default("litho_preserve_ratio", True)
            preserve_ratio = st.checkbox(
                "Zachowaj proporcje zdjęcia (wysokość automatyczna)",
                key="litho_preserve_ratio",
            )
            calculated_height = max(
                1.0, round(width_mm * source_image.height / source_image.width, 1)
            )
            if preserve_ratio:
                st.session_state["litho_height_mm"] = calculated_height
            else:
                _session_default("litho_height_mm", calculated_height)
            height_mm = st.number_input(
                "Wysokość (mm)",
                min_value=1.0,
                max_value=500.0,
                step=1.0,
                disabled=preserve_ratio,
                key="litho_height_mm",
            )
            min_thickness = st.number_input(
                "Minimalna grubość (mm)",
                min_value=0.1,
                max_value=10.0,
                value=0.8,
                step=0.1,
                key="litho_min_thickness",
            )
            max_thickness = st.number_input(
                "Maksymalna grubość (mm)",
                min_value=0.2,
                max_value=20.0,
                value=3.0,
                step=0.1,
                key="litho_max_thickness",
            )
            border_mm = st.number_input(
                "Szerokość obramowania (mm)",
                min_value=0.0,
                max_value=20.0,
                value=2.0,
                step=0.5,
                key="litho_border_mm",
                help="Płaski margines wokół zdjęcia ma minimalną grubość.",
            )
            resolution_mm = st.number_input(
                "Rozdzielczość geometrii (mm/próbkę)",
                min_value=0.1,
                max_value=3.0,
                value=0.4,
                step=0.05,
                key="litho_resolution_mm",
                help="To odstęp próbek siatki, a nie wysokość warstwy druku.",
            )

        with st.expander("Opcje obrazu i zaawansowane", expanded=False):
            invert = st.checkbox(
                "Odwróć mapowanie grubości",
                key="litho_invert",
                help="Domyślnie czarny oznacza grubiej, biały — cieniej.",
            )
            flip_horizontal = st.checkbox("Odbicie poziome", key="litho_flip_horizontal")
            flip_vertical = st.checkbox("Odbicie pionowe", key="litho_flip_vertical")
            max_samples = st.number_input(
                "Maksymalna liczba próbek geometrii",
                min_value=10_000,
                max_value=500_000,
                value=200_000,
                step=10_000,
                key="litho_max_samples",
                help="Limit chroni pamięć i rozmiar siatki przy dużych zdjęciach.",
            )

        settings = LithophaneSettings(
            width_mm=float(width_mm),
            height_mm=float(height_mm),
            min_thickness_mm=float(min_thickness),
            max_thickness_mm=float(max_thickness),
            border_mm=float(border_mm),
            resolution_mm=float(resolution_mm),
            invert=invert,
        )

        aspect_mismatch = abs(
            (width_mm / height_mm) - (source_image.width / source_image.height)
        ) / (source_image.width / source_image.height)
        distortion_confirmed = True
        if not preserve_ratio and aspect_mismatch > 0.01:
            st.warning(
                "Podane wymiary mają inne proporcje niż zdjęcie. Wygenerowanie "
                "modelu rozciągnie obraz i może zniekształcić fotografowany obiekt."
            )
            distortion_confirmed = st.checkbox(
                "Potwierdzam rozciągnięcie zdjęcia do wybranych wymiarów",
                key="litho_confirm_distortion",
            )

        selected_array = np.asarray(source_image.convert("L"), dtype=np.uint8)
        if flip_horizontal:
            selected_array = np.fliplr(selected_array)
        if flip_vertical:
            selected_array = np.flipud(selected_array)
        selected_image = Image.fromarray(np.ascontiguousarray(selected_array))

        generation_key = _result_key(selected_image, settings, int(max_samples))
        generation_allowed = distortion_confirmed
        if st.button(
            "Generuj litofanię 3D",
            type="primary",
            width="stretch",
            disabled=not generation_allowed,
        ):
            progress_bar = st.progress(0, text="Rozpoczynanie generowania…")

            def update_progress(progress: float, message: str) -> None:
                progress_bar.progress(progress, text=message)

            try:
                result = generate_lithophane(
                    selected_image,
                    settings,
                    max_samples=int(max_samples),
                    progress_callback=update_progress,
                )
                st.session_state["litho_mesh"] = result.mesh
                st.session_state["litho_result"] = result
                st.session_state["litho_mesh_key"] = generation_key
                st.session_state["litho_stl_bytes"] = export_stl(result.mesh)
                st.session_state["litho_export_error"] = None
            except (ValueError, RuntimeError) as exc:
                st.session_state.pop("litho_mesh", None)
                st.session_state.pop("litho_result", None)
                st.session_state.pop("litho_stl_bytes", None)
                st.session_state["litho_export_error"] = str(exc)
            if st.session_state.get("litho_export_error"):
                st.error(st.session_state["litho_export_error"])
            else:
                progress_bar.progress(1.0, text="Litofania gotowa")

    with right:
        mesh = st.session_state.get("litho_mesh")
        result: LithophaneResult | None = st.session_state.get("litho_result")
        mesh_matches_current_settings = (
            mesh is not None
            and result is not None
            and st.session_state.get("litho_mesh_key") == generation_key
        )
        if not mesh_matches_current_settings:
            if mesh is not None:
                st.info("Ustawienia uległy zmianie. Wygeneruj model ponownie.")
            else:
                st.info("Ustaw parametry i wygeneruj litofanię, aby zobaczyć model 3D.")
        else:
            st.subheader("Podgląd modelu 3D")
            preview_mesh = create_preview_mesh(result, settings)
            st.plotly_chart(
                _model_figure(preview_mesh),
                width="stretch",
                config={"displaylogo": False, "responsive": True},
            )
            if len(preview_mesh.faces) < len(mesh.faces):
                st.caption(
                    "Podgląd używa uproszczonej siatki dla płynniejszego obracania. "
                    "Pobierany STL zawiera pełną geometrię."
                )

            report = mesh_report(mesh)
            quality = analyze_lithophane_quality(
                selected_image,
                settings,
                geometry_spacing_mm=result.sample_spacing_mm,
                sample_count=result.sample_count,
            )
            metric_columns = st.columns(3)
            metric_columns[0].metric(
                "Wymiary modelu",
                f"{report.dimensions_mm[0]:.1f} × {report.dimensions_mm[1]:.1f} × {report.dimensions_mm[2]:.2f} mm",
            )
            metric_columns[1].metric("Wierzchołki", f"{report.vertex_count:,}")
            metric_columns[2].metric("Trójkąty", f"{report.triangle_count:,}")
            metric_columns[0].metric(
                "Zakres grubości",
                f"{float(result.height_map.min()):.2f}–{float(result.height_map.max()):.2f} mm",
            )
            metric_columns[1].metric("Próbki mapy", f"{result.sample_count:,}")
            st.success(
                "Siatka jest zamknięta, ma poprawną orientację ścian i dodatnią objętość."
            )
            st.caption(
                f"Szacowany rozmiar binarnego STL: "
                f"{len(st.session_state['litho_stl_bytes']) / 1024:.1f} KB."
            )

            for warning in (*result.warnings, *quality.warnings):
                st.warning(warning)
            st.caption(quality.disclaimer)
            st.download_button(
                "Pobierz STL",
                data=st.session_state["litho_stl_bytes"],
                file_name=_download_name(source_name, settings),
                mime="model/stl",
                width="stretch",
            )

