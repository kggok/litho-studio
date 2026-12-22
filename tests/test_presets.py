from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image
import pytest
from streamlit.testing.v1 import AppTest

from core.image_processing import process_image
from core.presets import (
    GEOMETRY_PRESETS,
    PHOTO_PRESETS,
    apply_geometry_preset,
    apply_photo_preset,
)


def test_all_photo_presets_have_valid_processing_ranges():
    assert set(PHOTO_PRESETS) == {
        "Natural",
        "Pet / Fur",
        "Portrait",
        "Dark Photo",
        "Low Contrast",
        "Fine Details",
    }

    for preset in PHOTO_PRESETS.values():
        settings = preset.settings
        assert -100 <= settings.brightness <= 100
        assert 0 <= settings.contrast <= 3
        assert 0.2 <= settings.gamma <= 3
        assert -3 <= settings.exposure <= 3
        assert 0 <= settings.sharpness <= 3
        assert 0 <= settings.blur <= 5
        assert 0 <= settings.noise_reduction <= 20
        assert settings.grayscale_mode in {"Luminance", "Average", "Custom"}


def test_all_geometry_presets_have_valid_existing_control_values():
    assert set(GEOMETRY_PRESETS) == {"Standard", "High Contrast", "Fine Details"}

    for preset in GEOMETRY_PRESETS.values():
        assert 0.1 <= preset.min_thickness_mm <= 10
        assert preset.min_thickness_mm < preset.max_thickness_mm <= 20
        assert 0.1 <= preset.resolution_mm <= 3
        assert preset.description
        assert preset.intended_use


def test_applying_photo_presets_updates_only_processing_settings():
    state = {"litho_min_thickness": 0.7, "manual_value": "keep"}

    apply_photo_preset(state, "Dark Photo")

    assert state["photo_brightness"] == PHOTO_PRESETS["Dark Photo"].settings.brightness
    assert state["photo_gamma"] == PHOTO_PRESETS["Dark Photo"].settings.gamma
    assert state["photo_grayscale_mode"] == "Luminance"
    assert state["litho_min_thickness"] == 0.7
    assert state["manual_value"] == "keep"


def test_manual_photo_overrides_remain_until_another_preset_is_selected():
    state: dict[str, object] = {}
    apply_photo_preset(state, "Natural")
    state["photo_brightness"] = 17
    state["photo_sharpness"] = 0.8

    assert state["photo_brightness"] == 17
    assert state["photo_sharpness"] == 0.8

    apply_photo_preset(state, "Fine Details")

    assert state["photo_brightness"] == PHOTO_PRESETS["Fine Details"].settings.brightness
    assert state["photo_sharpness"] == PHOTO_PRESETS["Fine Details"].settings.sharpness


def test_switching_geometry_presets_updates_only_geometry_values():
    state: dict[str, object] = {"photo_contrast": 1.7, "litho_border_mm": 4.0}

    apply_geometry_preset(state, "High Contrast")
    high_contrast = GEOMETRY_PRESETS["High Contrast"]
    assert state["litho_min_thickness"] == high_contrast.min_thickness_mm
    assert state["litho_max_thickness"] == high_contrast.max_thickness_mm
    assert state["litho_resolution_mm"] == high_contrast.resolution_mm

    state["litho_resolution_mm"] = 0.6
    apply_geometry_preset(state, "Fine Details")
    fine_details = GEOMETRY_PRESETS["Fine Details"]
    assert state["litho_resolution_mm"] == fine_details.resolution_mm
    assert state["photo_contrast"] == 1.7
    assert state["litho_border_mm"] == 4.0


def test_processing_presets_never_modify_the_original_image():
    source = Image.new("RGB", (4, 3))
    source.putdata(
        [(index * 15, 255 - index * 10, index * 7) for index in range(12)]
    )
    original_pixels = np.asarray(source).copy()

    for preset in PHOTO_PRESETS.values():
        process_image(source, preset.settings)
        np.testing.assert_array_equal(np.asarray(source), original_pixels)


def test_invalid_preset_name_is_reported():
    with pytest.raises(ValueError, match="Nieznany preset zdjęcia"):
        apply_photo_preset({}, "not a preset")

    with pytest.raises(ValueError, match="Nieznany preset geometrii"):
        apply_geometry_preset({}, "not a preset")


def test_streamlit_preset_switches_manual_edits_and_reset_without_state_conflicts():
    image = Image.new("RGB", (12, 8), (90, 120, 150))
    buffer = BytesIO()
    image.save(buffer, format="PNG")

    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(app_path), default_timeout=20).run()
    app.get("file_uploader")[0].set_value(
        [("sample.png", buffer.getvalue(), "image/png")]
    )
    app.run()

    app.selectbox(key="photo_preset").select("Dark Photo").run()
    assert app.session_state["photo_brightness"] == 5
    app.slider(key="photo_brightness").set_value(21).run()
    assert app.session_state["photo_brightness"] == 21

    app.selectbox(key="litho_geometry_preset").select("Fine Details").run()
    assert app.session_state["litho_resolution_mm"] == 0.25
    assert app.session_state["photo_brightness"] == 21

    app.button("photo_reset_original").click().run()
    assert app.session_state["photo_preset"] == "Natural"
    assert app.session_state["photo_brightness"] == 0
    assert app.session_state["crop_width_percent"] == 100
    assert not app.exception, [str(error.value) for error in app.exception]
