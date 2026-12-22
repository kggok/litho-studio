import numpy as np
import pytest
from PIL import Image

from core.lithophane_generator import (
    LithophaneSettings,
    generate_lithophane,
    map_grayscale_to_thickness,
)


def settings(**overrides) -> LithophaneSettings:
    values = {
        "width_mm": 20.0,
        "height_mm": 10.0,
        "min_thickness_mm": 0.8,
        "max_thickness_mm": 3.0,
        "border_mm": 0.0,
        "resolution_mm": 1.0,
    }
    values.update(overrides)
    return LithophaneSettings(**values)


def test_black_white_and_inverted_thickness_mapping():
    gray = np.array([0, 64, 128, 192, 255], dtype=np.uint8)

    thickness = map_grayscale_to_thickness(gray, 0.8, 3.0)
    inverted = map_grayscale_to_thickness(gray, 0.8, 3.0, invert=True)

    assert thickness[0] == pytest.approx(3.0)
    assert thickness[-1] == pytest.approx(0.8)
    assert np.all(np.diff(thickness) < 0)
    assert np.all(np.diff(inverted) > 0)


@pytest.mark.parametrize(
    ("gray_value", "expected_thickness"),
    [(0, 3.0), (255, 0.8)],
)
def test_uniform_image_produces_flat_front(gray_value, expected_thickness):
    image = Image.new("L", (8, 5), gray_value)

    result = generate_lithophane(image, settings())

    assert np.allclose(result.height_map, expected_thickness)
    assert result.mesh.is_watertight
    assert result.mesh.volume > 0
    assert result.mesh.extents == pytest.approx(
        [20.0, 10.0, expected_thickness]
    )


def test_horizontal_gradient_maps_black_thicker_than_white():
    image = Image.fromarray(
        np.tile(np.linspace(0, 255, 11, dtype=np.uint8), (6, 1))
    )

    result = generate_lithophane(image, settings())

    assert np.all(np.diff(result.height_map[2]) < 0)


def test_vertical_gradient_preserves_monotonic_mapping():
    image = Image.fromarray(
        np.tile(np.linspace(0, 255, 11, dtype=np.uint8)[:, None], (1, 21))
    )
    custom = settings(width_mm=20.0, height_mm=10.0, resolution_mm=1.0)

    result = generate_lithophane(image, custom)

    assert np.all(np.diff(result.height_map[:, 5]) < 0)


def test_high_contrast_and_small_photograph_generate_solid_mesh():
    image = Image.fromarray(
        np.array([[0, 255], [255, 0]], dtype=np.uint8)
    )

    result = generate_lithophane(image, settings(resolution_mm=2.0))

    assert result.mesh.is_watertight
    assert result.mesh.volume > 0
    assert result.height_map.min() == pytest.approx(0.8)
    assert result.height_map.max() == pytest.approx(3.0)


def test_large_photo_is_resampled_to_configured_sample_limit():
    image = Image.fromarray(np.full((1000, 1000), 127, dtype=np.uint8))

    result = generate_lithophane(
        image,
        settings(width_mm=50.0, height_mm=50.0, resolution_mm=0.1),
        max_samples=5_000,
    )

    assert result.sample_count <= 5_000
    assert any("Ograniczono liczbę próbek" in warning for warning in result.warnings)
    assert result.mesh.extents[:2] == pytest.approx([50.0, 50.0])


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"width_mm": 0}, "Szerokość"),
        ({"height_mm": -1}, "Wysokość"),
        ({"resolution_mm": 0}, "Rozdzielczość"),
        ({"min_thickness_mm": 0}, "Minimalna grubość"),
        ({"max_thickness_mm": 0.5}, "Maksymalna grubość"),
        ({"border_mm": 6.0}, "Obramowanie"),
    ],
)
def test_invalid_geometry_parameters_are_rejected(overrides, message):
    with pytest.raises(ValueError, match=message):
        generate_lithophane(Image.new("L", (4, 4), 128), settings(**overrides))


def test_excessive_border_for_sampling_resolution_is_reported():
    with pytest.raises(ValueError, match="Rozdzielczość geometrii"):
        generate_lithophane(
            Image.new("L", (8, 8), 128),
            settings(width_mm=4.0, height_mm=4.0, border_mm=1.9, resolution_mm=2.0),
        )
