import numpy as np
import pytest
from models import DataConfig
from utils.data_generator import generate_points
from utils.distance import build_distance_matrix, route_distance
from algorithms.two_opt import two_opt

def test_uncross_square_and_preserve_original():
    d = build_distance_matrix(np.array([[0, 0], [1, 0], [1, 1], [0, 1]]))
    original = [2, 1, 3]
    result = two_opt(original, d)
    assert route_distance(result, d) == pytest.approx(4)
    assert original == [2, 1, 3]
    assert two_opt(result, d) == result

@pytest.mark.parametrize("n", [2, 10, 20, 50])
def test_non_worsening_for_random_routes(n):
    d = build_distance_matrix(generate_points(DataConfig(n_points=n)))
    rng = np.random.default_rng(10)
    for _ in range(8):
        route = rng.permutation(np.arange(1, n+1)).tolist()
        for passes in [1, 20]:
            result = two_opt(route, d, max_passes=passes)
            assert sorted(result) == sorted(route)
            assert route_distance(result, d) <= route_distance(route, d)

@pytest.mark.parametrize("passes,epsilon", [(0, 1e-9), (True, 1e-9), (1, 0), (1, float("nan"))])
def test_invalid_limits(passes, epsilon):
    with pytest.raises(ValueError):
        two_opt([1, 2], np.zeros((3, 3)), passes, epsilon)
