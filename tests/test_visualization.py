from dataclasses import replace

import numpy as np
import pytest

from algorithms.genetic_algorithm import run_ga
from models import DataConfig, GAConfig
from utils.data_generator import generate_points
from utils.distance import build_distance_matrix, route_distance
from utils.visualization import plot_route


@pytest.mark.parametrize("algorithm", ["ga", "hybrid_ga"])
def test_plot_contains_every_tour_edge_including_return(algorithm):
    points = generate_points(DataConfig(n_points=10))
    d = build_distance_matrix(points)
    result = run_ga(d, GAConfig(population_size=8, generations=2), algorithm)
    before = result.best_route.copy()
    ax = plot_route(points, result).axes[0]
    outward, homeward = ax.lines
    plotted = np.vstack((outward.get_xydata(), homeward.get_xydata()[1:]))
    np.testing.assert_array_equal(plotted, points[result.best_route])
    assert len(plotted) - 1 == 11
    assert homeward.get_linestyle() == "--"
    np.testing.assert_array_equal(homeward.get_xydata()[-1], points[0])
    assert np.linalg.norm(np.diff(plotted, axis=0), axis=1).sum() == pytest.approx(
        route_distance(result.best_route[1:-1], d))
    assert "Tuyến đường tốt nhất tìm được bằng" in ax.get_title()
    assert "Tuyến đường giao hàng" in [text.get_text() for text in ax.get_legend().get_texts()]
    assert any(text.get_text() == "Về kho (" + str(result.best_route[-2]) + " → 0)"
               for text in ax.get_legend().get_texts())
    assert result.best_route == before


def test_plot_rejects_open_or_invalid_tour():
    points = generate_points(DataConfig(n_points=3))
    result = run_ga(build_distance_matrix(points), GAConfig(population_size=4, generations=1))
    for route in ([0, 1, 2, 3], [0, 1, 2, 3, 1], [0, 1, 1, 3, 0]):
        with pytest.raises(ValueError):
            plot_route(points, replace(result, best_route=route))
