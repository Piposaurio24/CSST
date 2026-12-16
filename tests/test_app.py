"""Runs the Streamlit app headless against the local data (skipped when there is none)."""

import pytest
from streamlit.testing.v1 import AppTest

from csst.config import ROOT
from csst.pipeline import TIDY_DIR

pytestmark = pytest.mark.skipif(
    not (TIDY_DIR / "normals.csv").exists(), reason="no local data: run scripts/update_data.py first"
)


def test_app_renders_every_basin_without_errors():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
    assert not at.exception
    assert [s.value for s in at.subheader] == ["Clear Creek", "Big Thompson", "South Platte"]
    assert len(at.metric) == 6
    assert at.button[0].label == "Refresh data"
