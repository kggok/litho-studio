"""Plotly camera positioning and display helpers for lithophane meshes."""

from __future__ import annotations

from typing import Final

import numpy as np
import plotly.graph_objects as go
import trimesh


CAMERA_DIRECTIONS: Final[
    dict[str, tuple[tuple[float, float, float], tuple[float, float, float]]]
] = {
    "Przód": ((0.0, 0.0, 1.0), (0.0, 1.0, 0.0)),
    "Tył": ((0.0, 0.0, -1.0), (0.0, 1.0, 0.0)),
    "Lewo": ((-1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
    "Prawo": ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
    "Góra": ((0.0, -1.0, 0.0), (0.0, 0.0, 1.0)),
    "Izometryczny": ((1.0, -1.0, 1.0), (0.0, 0.0, 1.0)),
}

_CAMERA_DISTANCE = 2.5


def camera_for_view(mesh: trimesh.Trimesh, view: str) -> dict[str, dict[str, float]]:
    """Return a camera on the requested side of this mesh's XYZ bounds.

    Plotly camera coordinates are normalized per scene axis. Convert the
    requested world-space direction from the mesh bounds into that coordinate
    system so front/back always mean the high/low Z sides of this geometry.
    """
    if view not in CAMERA_DIRECTIONS:
        raise ValueError(f"Nieznany widok podglądu: {view}")

    bounds = np.asarray(mesh.bounds, dtype=np.float64)
    if bounds.shape != (2, 3) or not np.isfinite(bounds).all():
        raise ValueError("Nie można ustawić kamery dla pustej lub nieprawidłowej siatki.")
    extents = bounds[1] - bounds[0]
    if np.any(extents <= 0):
        raise ValueError("Nie można ustawić kamery dla siatki bez wymiarów 3D.")

    direction, up = CAMERA_DIRECTIONS[view]
    center = (bounds[0] + bounds[1]) / 2.0
    world_eye = center + np.asarray(direction, dtype=np.float64) * extents * _CAMERA_DISTANCE
    normalized_eye = (world_eye - center) / extents
    return {
        "eye": dict(zip(("x", "y", "z"), normalized_eye.tolist())),
        "up": dict(zip(("x", "y", "z"), up)),
    }


def build_mesh_figure(
    mesh: trimesh.Trimesh,
    initial_view: str = "Przód",
    *,
    min_thickness_mm: float = 0.8,
    max_thickness_mm: float = 3.0,
    invert_mapping: bool = False,
) -> go.Figure:
    """Create a responsive, correctly oriented preview without changing the mesh."""
    camera = camera_for_view(mesh, initial_view)
    if max_thickness_mm <= min_thickness_mm:
        raise ValueError("Maksymalna grubość musi być większa od minimalnej.")
    extents = np.asarray(mesh.extents, dtype=np.float64)
    max_extent = float(extents.max())
    aspect_ratio = {
        axis: float(extent / max_extent)
        for axis, extent in zip(("x", "y", "z"), extents)
    }
    grayscale_ramp = (
        [[0.0, "#252525"], [1.0, "#f2f2f2"]]
        if invert_mapping
        else [[0.0, "#f2f2f2"], [1.0, "#252525"]]
    )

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
                intensity=vertices[:, 2],
                intensitymode="vertex",
                colorscale=grayscale_ramp,
                cmin=min_thickness_mm,
                cmax=max_thickness_mm,
                showscale=False,
                flatshading=False,
                lighting={
                    "ambient": 0.48,
                    "diffuse": 0.86,
                    "specular": 0.05,
                    "roughness": 0.92,
                    "fresnel": 0.05,
                },
                lightposition={"x": -150, "y": 220, "z": 350},
                hovertemplate=(
                    "X: %{x:.2f} mm<br>Y: %{y:.2f} mm<br>"
                    "Z: %{z:.2f} mm<extra></extra>"
                ),
            )
        ]
    )
    figure.update_layout(
        template="plotly_dark",
        autosize=True,
        height=560,
        margin={"l": 0, "r": 0, "t": 20, "b": 0},
        annotations=[
            {
                "text": f"Widok: {initial_view}",
                "xref": "paper",
                "yref": "paper",
                "x": 0.99,
                "y": 0.015,
                "xanchor": "right",
                "yanchor": "bottom",
                "showarrow": False,
                "bgcolor": "rgba(25, 29, 36, 0.85)",
                "font": {"color": "#e8ebf0", "size": 12},
            }
        ],
        scene={
            "xaxis": {"title": "X (mm)", "autorange": True},
            "yaxis": {"title": "Y (mm)", "autorange": "reversed"},
            "zaxis": {"title": "Z (mm)", "autorange": True},
            "aspectmode": "manual",
            "aspectratio": aspect_ratio,
            "camera": camera,
        },
    )
    return figure
