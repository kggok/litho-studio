from hashlib import sha256
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image
from streamlit.testing.v1 import AppTest


def _encoded_image(
    size: tuple[int, int], color: tuple[int, int, int]
) -> bytes:
    output = BytesIO()
    Image.new("RGB", size, color).save(output, format="PNG")
    return output.getvalue()


def _upload_entry(
    name: str, size: tuple[int, int], color: tuple[int, int, int]
) -> tuple[tuple[str, bytes, str], str]:
    contents = _encoded_image(size, color)
    return (name, contents, "image/png"), sha256(contents).hexdigest()


def _new_app() -> AppTest:
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    return AppTest.from_file(str(app_path), default_timeout=20).run()


def _set_uploads(app: AppTest, *entries: tuple[str, bytes, str]) -> None:
    app.get("file_uploader")[0].set_value(list(entries))
    app.run()


def test_adding_an_image_initializes_its_crop_to_full_width():
    app = _new_app()
    first, first_id = _upload_entry("first.png", (100, 50), (255, 0, 0))
    second, second_id = _upload_entry("second.png", (40, 40), (0, 255, 0))

    _set_uploads(app, first)
    _set_uploads(app, first, second)

    assert app.session_state["active_image_id"] == second_id
    assert app.session_state["crop_width_percent"] == 100
    assert app.session_state["crop_horizontal_position"] == 50
    assert app.session_state["crop_vertical_position"] == 50
    assert app.session_state["crop_aspect"] == "Oryginalne"
    assert app.session_state["crop_states_by_image"][first_id][
        "crop_width_percent"
    ] == 100


def test_new_image_does_not_inherit_previous_crop_settings():
    app = _new_app()
    first, first_id = _upload_entry("first.png", (100, 50), (255, 0, 0))
    second, second_id = _upload_entry("second.png", (40, 40), (0, 255, 0))

    _set_uploads(app, first)
    app.slider(key="crop_width_percent").set_value(65).run()
    app.slider(key="crop_horizontal_position").set_value(20).run()
    app.selectbox(key="crop_aspect").select("1:1").run()

    _set_uploads(app, first, second)

    assert app.session_state["active_image_id"] == second_id
    assert app.session_state["crop_width_percent"] == 100
    assert app.session_state["crop_horizontal_position"] == 50
    assert app.session_state["crop_vertical_position"] == 50
    assert app.session_state["crop_aspect"] == "Oryginalne"
    first_crop = app.session_state["crop_states_by_image"][first_id]
    assert first_crop["crop_width_percent"] == 65
    assert first_crop["crop_horizontal_position"] == 20
    assert first_crop["crop_aspect"] == "1:1"


def test_switching_images_restores_each_crop_and_recalculates_dimensions():
    app = _new_app()
    first, first_id = _upload_entry("first.png", (100, 50), (255, 0, 0))
    second, second_id = _upload_entry("second.png", (40, 40), (0, 255, 0))

    _set_uploads(app, first, second)
    app.slider(key="crop_width_percent").set_value(65).run()
    app.selectbox(key="crop_aspect").select("1:1").run()
    assert app.session_state["litho_height_mm"] == 125.0

    app.selectbox(key="active_image_id").select(second_id).run()
    assert app.session_state["crop_width_percent"] == 100
    assert app.session_state["litho_height_mm"] == 125.0

    app.slider(key="crop_width_percent").set_value(50).run()
    app.selectbox(key="crop_aspect").select("4:3").run()
    app.selectbox(key="active_image_id").select(first_id).run()
    assert app.session_state["crop_width_percent"] == 65
    assert app.session_state["crop_aspect"] == "1:1"
    assert app.session_state["litho_height_mm"] == 125.0

    app.selectbox(key="active_image_id").select(second_id).run()
    assert app.session_state["crop_width_percent"] == 50
    assert app.session_state["crop_aspect"] == "4:3"
    assert app.session_state["litho_height_mm"] == 93.8


def test_same_filename_with_different_contents_gets_distinct_image_states():
    app = _new_app()
    first, first_id = _upload_entry("same.png", (100, 50), (255, 0, 0))
    second, second_id = _upload_entry("same.png", (100, 50), (0, 0, 255))

    _set_uploads(app, first, second)

    assert first_id != second_id
    assert app.session_state["uploaded_image_ids"] == [first_id, second_id]
    assert app.session_state["active_image_id"] == first_id
    assert len(app.session_state["crop_states_by_image"]) == 1
    app.selectbox(key="active_image_id").select(second_id).run()
    assert app.session_state["crop_width_percent"] == 100
    assert app.session_state["active_image_id"] == second_id


def test_generating_after_switch_uses_active_image_crop_dimensions():
    app = _new_app()
    first, first_id = _upload_entry("first.png", (100, 50), (255, 0, 0))
    second, second_id = _upload_entry("second.png", (40, 40), (0, 255, 0))

    _set_uploads(app, first)
    app.slider(key="crop_width_percent").set_value(65).run()
    _set_uploads(app, first, second)
    app.selectbox(key="active_image_id").select(first_id).run()

    app.number_input(key="litho_width_mm").set_value(20.0).run()
    app.number_input(key="litho_border_mm").set_value(0.5).run()
    app.number_input(key="litho_resolution_mm").set_value(1.0).run()
    expected_height = round(20.0 * 32 / 65, 1)
    assert app.session_state["litho_height_mm"] == expected_height

    app.button[0].click().run()

    mesh = app.session_state["litho_result"].mesh
    np.testing.assert_allclose(mesh.extents[:2], (20.0, expected_height))
    assert not app.exception, [str(error.value) for error in app.exception]
