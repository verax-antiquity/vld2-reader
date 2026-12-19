"""Run with VLD2_SAMPLE=/path/to/file.vld2 (and optionally VLD2_STL=matching published STL)."""
import os

import numpy as np
import pytest

import vld2

F = os.environ.get("VLD2_SAMPLE")
pytestmark = pytest.mark.skipif(not F, reason="set VLD2_SAMPLE to a .vld2 file")


def test_mesh_shapes():
    d = vld2.load(F)
    assert d.vertices.shape[1] == 3 and d.faces.max() < len(d.vertices)
    assert len(d.statuses) == len(d.vertices)
    assert d.intrinsic is not None and d.intrinsic[0, 0] > 0


def test_matches_published_stl(tmp_path):
    s = os.environ.get("VLD2_STL")
    if not s:
        pytest.skip("set VLD2_STL")
    import trimesh
    d = vld2.load(F)
    m = trimesh.load(s)
    a = np.unique(np.round(d.vertices, 3), axis=0)
    b = np.unique(np.round(m.vertices, 3), axis=0)
    assert len(a) == len(b) and np.allclose(a, b, atol=1e-3)
