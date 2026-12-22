import numpy as np
import pytest

from core.geometry import build_solid_heightmap_mesh, validate_mesh


def test_heightmap_mesh_is_closed_oriented_and_dimensionally_correct():
    height_map = np.array(
        [
            [3.0, 2.0, 1.0],
            [2.5, 1.5, 0.8],
            [3.0, 2.0, 1.0],
        ],
        dtype=np.float32,
    )

    mesh = build_solid_heightmap_mesh(height_map, 12.0, 8.0)
    report = validate_mesh(mesh, expected_width_mm=12.0, expected_height_mm=8.0)

    assert report.is_watertight
    assert report.winding_consistent
    assert report.positive_volume
    assert report.dimensions_mm == pytest.approx((12.0, 8.0, 3.0))
    assert mesh.is_winding_consistent
    assert np.all(np.isfinite(mesh.face_normals))


def test_mesh_rejects_degenerate_height_map():
    with pytest.raises(ValueError, match="większe od zera"):
        build_solid_heightmap_mesh(np.zeros((2, 2)), 10.0, 10.0)


def test_mesh_rejects_mismatched_expected_dimensions():
    mesh = build_solid_heightmap_mesh(np.ones((3, 3)), 10.0, 8.0)

    with pytest.raises(ValueError, match="nie zgadzają się"):
        validate_mesh(mesh, expected_width_mm=9.0)
