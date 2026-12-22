from io import BytesIO

import numpy as np
import trimesh

from core.export import export_stl
from core.lithophane_generator import LithophaneSettings, generate_lithophane


def test_binary_stl_export_reimports_as_watertight_mesh():
    image = np.array(
        [
            [0, 64, 128, 192, 255],
            [255, 192, 128, 64, 0],
            [0, 64, 128, 192, 255],
        ],
        dtype=np.uint8,
    )
    settings = LithophaneSettings(
        width_mm=20.0,
        height_mm=10.0,
        min_thickness_mm=0.8,
        max_thickness_mm=3.0,
        border_mm=0.0,
        resolution_mm=1.0,
    )
    source_mesh = generate_lithophane(image, settings).mesh

    stl_data = export_stl(source_mesh)
    imported = trimesh.load(
        BytesIO(stl_data), file_type="stl", force="mesh"
    )

    assert len(stl_data) == 84 + 50 * len(source_mesh.faces)
    assert imported.is_watertight
    assert imported.volume > 0
    np.testing.assert_allclose(imported.extents, source_mesh.extents)
