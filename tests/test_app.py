"""Kiểm tra hành trình nhập -> chạy -> xem kết quả, cần socket nội bộ."""
import pytest
from pathlib import Path
from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"

def test_point_count_increment_decrement_and_bounds():
    app = AppTest.from_file(APP_PATH).run(timeout=30)
    field = app.number_input(key="n_points")
    assert field.value == 20
    assert (field.min, field.max, field.step) == (3, 100, 1)
    field.increment().run()
    assert app.number_input(key="n_points").value == 21
    app.number_input(key="n_points").decrement().run()
    assert app.number_input(key="n_points").value == 20
    app.number_input(key="n_points").set_value(3).decrement().run()
    assert app.number_input(key="n_points").value == 3
    app.number_input(key="n_points").set_value(100).increment().run()
    assert app.number_input(key="n_points").value == 100
    assert not app.exception

@pytest.mark.parametrize("mode,n,count", [
    ("GA", 10, 1), ("Hybrid GA + 2-opt", 20, 1), ("So sánh GA và Hybrid GA", 50, 2),
    ("So sánh GA và Hybrid GA", 3, 2), ("So sánh GA và Hybrid GA", 100, 2),
])
def test_run_modes_and_sizes(mode, n, count):
    app = AppTest.from_file(APP_PATH).run(timeout=30)
    app.number_input(key="n_points").set_value(n)
    app.selectbox(key="mode").select(mode)
    app.number_input(key="population_size").set_value(8)
    app.number_input(key="generations").set_value(3)
    app.button[0].click().run(timeout=30)
    assert not app.exception
    saved = app.session_state["completed_run"]
    assert len(saved["results"]) == count
    assert len(saved["results"][0].best_route) == n + 2
    assert len(app.metric) == count
    app.number_input(key="ga_seed").set_value(99).run()
    assert app.warning
    assert app.session_state["completed_run"]["results"][0].config.seed == 42

def test_invalid_inputs_can_be_corrected():
    app = AppTest.from_file(APP_PATH).run(timeout=30)
    app.number_input(key="population_size").set_value(4)
    app.number_input(key="tournament").set_value(8)
    app.button[0].click().run()
    assert app.error and not app.exception
    app.number_input(key="tournament").set_value(3)
    app.number_input(key="generations").set_value(2)
    app.button[0].click().run(timeout=30)
    assert not app.error and not app.exception
    assert len(app.metric) == 2
