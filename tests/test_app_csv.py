from dataclasses import replace
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from algorithms.genetic_algorithm import run_ga
from models import GAConfig
from utils.csv_io import SAMPLE_CSV, read_points_csv
from utils.distance import build_distance_matrix

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def csv_app(payload=SAMPLE_CSV):
    app = AppTest.from_file(APP_PATH, default_timeout=30).run()
    app.number_input(key="n_points").set_value(100)
    app.radio(key="data_source").set_value("Tải CSV").run()
    assert app.button(key="run_optimization").disabled
    app.file_uploader(key="uploaded_points").set_value(("demo.csv", payload, "text/csv")).run()
    return app


@pytest.mark.parametrize("mode,count", [("GA", 1), ("Hybrid GA + 2-opt", 1), ("So sánh GA và Hybrid GA", 2)])
def test_import_run_and_export(mode, count):
    payload = SAMPLE_CSV.replace(b"0,50,50", b"0,7,9")
    points = read_points_csv(payload)
    app = csv_app(payload)
    assert not app.exception and not app.error
    assert not app.button(key="run_optimization").disabled
    assert len(app.number_input) == 7  # CSV không có số điểm/seed dữ liệu ngẫu nhiên.
    assert any("4 điểm giao hàng" in c.value and "(7, 9)" in c.value for c in app.caption)
    app.selectbox(key="mode").select(mode)
    app.number_input(key="population_size").set_value(8)
    app.number_input(key="generations").set_value(3)
    with patch("algorithms.genetic_algorithm.run_ga", wraps=run_ga) as solve:
        app.button(key="run_optimization").click().run()
    assert not app.exception and not app.error
    assert solve.call_count == count
    for call in solve.call_args_list:
        np.testing.assert_array_equal(call.args[0], build_distance_matrix(points))
    saved = app.session_state["completed_run"]
    assert saved["data_config"] is None
    assert saved["source_info"]["kind"] == "csv"
    np.testing.assert_array_equal(saved["points"], points)
    assert len(app.metric) == count
    with ZipFile(BytesIO(saved["bundle"])) as z:
        for result in saved["results"]:
            frame = pd.read_csv(BytesIO(z.read(f"smartroute_{result.algorithm}_route.csv")))
            assert frame.id.tolist() == result.best_route
            assert frame.leg_distance.sum() == pytest.approx(result.best_distance)


@pytest.mark.parametrize("payload", [b"id,x\n0,1", SAMPLE_CSV.replace(b"4,30,70", b"1,30,70"),
                                     SAMPLE_CSV.replace(b"4,30,70", b"4,NaN,70")])
def test_invalid_file_blocks_optimization(payload):
    with patch("algorithms.genetic_algorithm.run_ga") as solve:
        app = csv_app(payload)
        assert app.error and not app.exception
        assert app.button(key="run_optimization").disabled
        assert not app.metric
        solve.assert_not_called()


def test_changed_csv_and_switch_back_to_random():
    app = csv_app()
    app.number_input(key="population_size").set_value(8)
    app.number_input(key="generations").set_value(2)
    app.button(key="run_optimization").click().run()
    old_points = app.session_state["completed_run"]["points"].copy()
    changed = SAMPLE_CSV.replace(b"0,50,50", b"0,7,9")
    app.file_uploader(key="uploaded_points").set_value(("demo.csv", changed, "text/csv")).run()
    assert app.warning
    np.testing.assert_array_equal(app.session_state["completed_run"]["points"], old_points)
    app.file_uploader(key="uploaded_points").clear().run()
    assert app.button(key="run_optimization").disabled and not app.metric
    app.radio(key="data_source").set_value("Sinh ngẫu nhiên").run()
    app.number_input(key="n_points").set_value(3)
    app.button(key="run_optimization").click().run()
    assert not app.exception and not app.error
    saved = app.session_state["completed_run"]
    assert saved["source_info"]["kind"] == "random"
    np.testing.assert_array_equal(saved["points"][0], [50, 50])
    assert saved["points"].shape == (4, 2)


@pytest.mark.parametrize("mode", ["GA", "Hybrid GA + 2-opt"])
def test_invalid_output_is_not_shown(mode):
    points = read_points_csv(SAMPLE_CSV)
    bad = replace(run_ga(build_distance_matrix(points), GAConfig(population_size=8, generations=2)),
                  best_route=[0, 1, 1, 3, 4, 0])
    app = csv_app()
    app.selectbox(key="mode").select(mode)
    with patch("algorithms.genetic_algorithm.run_ga", return_value=bad):
        app.button(key="run_optimization").click().run()
    assert app.error and not app.exception
    assert not app.metric and "completed_run" not in app.session_state
