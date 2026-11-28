"""Smoke test: the report figure generator runs with the declared deps."""

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))

from report_figures import element_pattern  # noqa: E402


def test_element_pattern_writes(tmp_path):
    out = tmp_path / "element.png"
    element_pattern(out)
    assert out.exists() and out.stat().st_size > 1000
