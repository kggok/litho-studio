from io import BytesIO

import numpy as np
import pytest
from PIL import Image

from core.image_loader import load_image
from core.image_processing import ProcessingSettings, crop_to_aspect, process_image


def encoded_image(image: Image.Image, format_name: str = "PNG") -> bytes:
    output = BytesIO()
    image.save(output, format=format_name)
    return output.getvalue()


def test_load_image_returns_rgb_copy_and_metadata():
    source = Image.new("RGB", (12, 8), (20, 40, 60))

    loaded, metadata = load_image(encoded_image(source))

    assert loaded.mode == "RGB"
    assert loaded.size == (12, 8)
    assert metadata.format == "PNG"
    assert metadata.file_size > 0


def test_load_image_rejects_empty_and_unsupported_data():
    with pytest.raises(ValueError, match="empty"):
        load_image(b"")
    with pytest.raises(ValueError, match="could not be decoded"):
        load_image(b"not an image")


def test_gamma_and_contrast_change_pixels_without_modifying_source():
    source = Image.new("RGB", (2, 1))
    source.putdata([(64, 64, 64), (192, 192, 192)])
    original_pixels = np.asarray(source).copy()

    changed = process_image(
        source, ProcessingSettings(gamma=2.0, contrast=1.5)
    )

    assert np.asarray(changed).flatten().tolist() != [64, 192]
    np.testing.assert_array_equal(np.asarray(source), original_pixels)


def test_grayscale_modes_and_negative():
    source = Image.new("RGB", (1, 1), (255, 0, 0))
    average = process_image(source, ProcessingSettings(grayscale_mode="Average"))
    custom = process_image(
        source,
        ProcessingSettings(
            grayscale_mode="Custom", custom_weights=(1.0, 0.0, 0.0), negative=True
        ),
    )

    assert average.getpixel((0, 0)) == 85
    assert custom.getpixel((0, 0)) == 0


def test_crop_to_aspect_ratio_returns_expected_center_crop():
    source = Image.new("RGB", (100, 50))

    cropped = crop_to_aspect(source, aspect_ratio=1.0)

    assert cropped.size == (50, 50)


def test_full_width_crop_preserves_original_width_and_dimensions():
    source = Image.new("RGB", (100, 70))

    cropped = crop_to_aspect(source, aspect_ratio=100 / 70, width_fraction=1.0)

    assert cropped.size == source.size


def test_crop_width_fraction_scales_dimensions_and_rejects_invalid_values():
    source = Image.new("RGB", (100, 50))

    cropped = crop_to_aspect(
        source, aspect_ratio=2.0, width_fraction=0.65
    )

    assert cropped.width == 65
    for invalid_width in (0, 1.01):
        with pytest.raises(ValueError, match="Crop width"):
            crop_to_aspect(source, aspect_ratio=2.0, width_fraction=invalid_width)


@pytest.mark.parametrize(
    ("width_percent", "expected_width"),
    [(25, 25), (50, 50), (100, 100)],
)
def test_crop_percentages_map_to_the_expected_image_width(
    width_percent: int, expected_width: int
):
    source = Image.new("RGB", (100, 50))

    cropped = crop_to_aspect(
        source, aspect_ratio=2.0, width_fraction=width_percent / 100
    )

    assert cropped.width == expected_width


def test_invalid_gamma_and_custom_weights_are_reported():
    source = Image.new("RGB", (2, 2))
    with pytest.raises(ValueError, match="Gamma"):
        process_image(source, ProcessingSettings(gamma=0))
    with pytest.raises(ValueError, match="weights"):
        process_image(
            source,
            ProcessingSettings(
                grayscale_mode="Custom", custom_weights=(0.0, 0.0, 0.0)
            ),
        )
