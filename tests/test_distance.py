from dataclasses import replace
import numpy as np
import pytest
from models import DataConfig
from utils.data_generator import generate_points
from utils.distance import build_distance_matrix, route_distance

def test_triangle_and_closed_tour():
    points = np.array([[0, 0], [3, 0], [3, 4]])
    d = build_distance_matrix(points)
    np.testing.assert_array_equal(d, [[0, 3, 5], [3, 0, 4], [5, 4, 0]])
    assert route_distance([1, 2], d) == 12
    assert route_distance([2, 1], d) == 12

def test_seed_shape_and_local_rng():
    np.random.seed(7)
    expected = np.random.random()
    np.random.seed(7)
    c = DataConfig(n_points=10)
    a, b = generate_points(c), generate_points(c)
    np.testing.assert_array_equal(a, b)
    assert np.random.random() == expected
    assert a.shape == (11, 2)
    np.testing.assert_array_equal(a[0], [50, 50])
    assert ((a[1:] >= 0) & (a[1:] < 100)).all()
    assert not np.array_equal(a, generate_points(replace(c, seed=43)))

@pytest.mark.parametrize("change", [
    {"n_points": True}, {"n_points": 1}, {"seed": -1}, {"low": 100},
    {"high": float("inf")}, {"depot": (1,)}, {"depot": (1, float("nan"))},
])
def test_invalid_data_config(change):
    with pytest.raises(ValueError):
        generate_points(replace(DataConfig(), **change))

@pytest.mark.parametrize("route", [[0, 1], [1, 1], [1, 3], [1.0, 2], [True, 2], []])
def test_invalid_route(route):
    with pytest.raises(ValueError):
        route_distance(route, np.zeros((3, 3)))

@pytest.mark.parametrize("d", [np.zeros((2, 2)), np.zeros((3, 2)), np.eye(3),
                             np.full((3, 3), np.nan), np.full((3, 3), -1),
                             [[0, 1, 2], [3, 0, 1], [2, 1, 0]]])
def test_invalid_matrix(d):
    with pytest.raises(ValueError):
        route_distance([1, 2], d)

def test_coincident_points():
    d = build_distance_matrix(np.ones((4, 2)))
    assert route_distance([3, 1, 2], d) == 0
