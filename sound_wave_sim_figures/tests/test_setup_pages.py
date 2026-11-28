"""The concave viewer must use the same projected drive as the study."""

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))

import setup_pages as SP  # noqa: E402


def test_concave_uses_projected_drive():
    assert SP.phase_law_for("06_concave3") == "projected_xy"
    assert SP.phase_law_for("07_concave3") == "projected_xy"


def test_other_layouts_use_xyz_drive():
    assert SP.phase_law_for("01_coplanar") == "xyz"
