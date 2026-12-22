import numpy as np
from PIL import Image

from core.lithophane_generator import LithophaneSettings, generate_lithophane
from ui.preview import CAMERA_DIRECTIONS, build_mesh_figure, camera_for_view


def test_front_camera_faces_relief_and_displays_photo_without_mirroring():
    image = Image.fromarray(
        np.array([[0, 255], [128, 64]], dtype=np.uint8)
    )
    settings = LithophaneSettings(
        width_mm=2.0,
        height_mm=2.0,
        min_thickness_mm=0.8,
        max_thickness_mm=3.0,
        border_mm=0.0,
        resolution_mm=1.0,
    )
    mesh = generate_lithophane(image, settings).mesh
    original_vertices = mesh.vertices.copy()
    original_faces = mesh.faces.copy()

    figure = build_mesh_figure(mesh)
    camera = figure.layout.scene.camera

    assert camera.eye.z > 0
    assert figure.layout.scene.xaxis.autorange is True
    assert figure.layout.scene.yaxis.autorange == "reversed"
    assert figure.layout.annotations[0].text == "Widok: Przód"
    front_count = mesh.vertices.shape[0] // 2
    assert np.ptp(mesh.vertices[:front_count, 2]) > 0
    np.testing.assert_array_equal(mesh.vertices[front_count:, 2], 0.0)
    np.testing.assert_allclose(mesh.vertices[0, :2], (0.0, 0.0))
    np.testing.assert_allclose(mesh.vertices[2, :2], (2.0, 0.0))
    assert mesh.vertices[0, 2] > mesh.vertices[2, 2]
    np.testing.assert_array_equal(mesh.vertices, original_vertices)
    np.testing.assert_array_equal(mesh.faces, original_faces)
    np.testing.assert_array_equal(figure.data[0].x, mesh.vertices[:, 0])
    np.testing.assert_array_equal(figure.data[0].y, mesh.vertices[:, 1])
    np.testing.assert_array_equal(figure.data[0].z, mesh.vertices[:, 2])
    np.testing.assert_array_equal(
        np.column_stack((figure.data[0].i, figure.data[0].j, figure.data[0].k)),
        mesh.faces,
    )


def test_camera_presets_cover_all_sides_with_front_and_back_on_correct_z():
    assert tuple(CAMERA_DIRECTIONS) == (
        "Przód",
        "Tył",
        "Lewo",
        "Prawo",
        "Góra",
        "Izometryczny",
    )
    mesh = generate_lithophane(
        Image.new("L", (4, 3), 128),
        LithophaneSettings(width_mm=4, height_mm=3, border_mm=0),
    ).mesh
    cameras = {
        view: camera_for_view(mesh, view)
        for view in CAMERA_DIRECTIONS
    }

    assert cameras["Przód"]["eye"]["z"] > 0
    assert cameras["Tył"]["eye"]["z"] < 0
    assert cameras["Lewo"]["eye"]["x"] < 0
    assert cameras["Prawo"]["eye"]["x"] > 0
    assert cameras["Góra"]["eye"]["y"] < 0
    assert all(value != 0 for value in cameras["Izometryczny"]["eye"].values())


def test_selected_view_updates_camera_and_visible_indicator():
    mesh = generate_lithophane(
        Image.new("L", (4, 3), 128),
        LithophaneSettings(width_mm=4, height_mm=3, border_mm=0),
    ).mesh

    figure = build_mesh_figure(mesh, "Tył")

    assert figure.layout.annotations[0].text == "Widok: Tył"
    assert figure.layout.scene.camera.eye.z < 0
    assert figure.layout.autosize is True
    assert figure.layout.scene.aspectmode == "manual"
    assert (
        figure.layout.scene.aspectratio.x / figure.layout.scene.aspectratio.y
        == mesh.extents[0] / mesh.extents[1]
    )


def test_preview_shades_each_vertex_from_actual_thickness_in_neutral_grayscale():
    mesh = generate_lithophane(
        Image.new("L", (4, 3), 128),
        LithophaneSettings(width_mm=4, height_mm=3, border_mm=0),
    ).mesh

    surface = build_mesh_figure(
        mesh,
        min_thickness_mm=0.8,
        max_thickness_mm=3.0,
    ).data[0]

    np.testing.assert_array_equal(surface.intensity, mesh.vertices[:, 2])
    assert surface.intensitymode == "vertex"
    assert surface.cmin == 0.8
    assert surface.cmax == 3.0
    assert surface.colorscale[0][1] == "#f2f2f2"
    assert surface.colorscale[-1][1] == "#252525"
    assert 0.3 <= surface.lighting.ambient <= 0.6
    assert surface.lighting.diffuse >= 0.8
    assert surface.lighting.specular < 0.1


def test_inverted_thickness_mapping_reverses_preview_grayscale_only():
    mesh = generate_lithophane(
        Image.new("L", (4, 3), 128),
        LithophaneSettings(width_mm=4, height_mm=3, border_mm=0),
    ).mesh
    original_vertices = mesh.vertices.copy()

    surface = build_mesh_figure(mesh, invert_mapping=True).data[0]

    assert surface.colorscale[0][1] == "#252525"
    assert surface.colorscale[-1][1] == "#f2f2f2"
    np.testing.assert_array_equal(mesh.vertices, original_vertices)
