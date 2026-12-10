from dataclasses import replace
from itertools import permutations
import numpy as np
import pytest
from models import DataConfig, GAConfig
from utils.data_generator import generate_points
from utils.distance import build_distance_matrix, route_distance
from algorithms.genetic_algorithm import run_ga

@pytest.mark.parametrize("algorithm", ["ga", "hybrid_ga"])
@pytest.mark.parametrize("pc,pm", [(0, 0), (1, 1), (0.9, 0.1)])
def test_valid_reproducible_result_and_elitism(algorithm, pc, pm):
    d = build_distance_matrix(generate_points(DataConfig(n_points=10)))
    original = d.copy()
    c = GAConfig(population_size=9, elite_size=2, generations=13,
                 crossover_rate=pc, mutation_rate=pm, two_opt_interval=5)
    a, b = run_ga(d, c, algorithm), run_ga(d, c, algorithm)
    assert a.best_route == b.best_route
    assert a.history == b.history
    assert a.trace == b.trace
    assert a.best_route[0] == a.best_route[-1] == 0
    assert sorted(a.best_route[1:-1]) == list(range(1, 11))
    assert a.best_distance == pytest.approx(route_distance(a.best_route[1:-1], d))
    assert len(a.history) == 14
    costs = [h.best_distance for h in a.history]
    assert all(x >= y for x, y in zip(costs, costs[1:]))
    assert costs[-1] == a.best_distance
    assert a.elapsed_seconds >= 0
    np.testing.assert_array_equal(d, original)
    if pc == pm == 0 and algorithm == "ga":
        assert len(set(costs)) == 1
    if algorithm == "hybrid_ga":
        assert [t.generation for t in a.trace if t.operator == "two_opt"] == [5, 10, 13]
    for op in ["selection", "ox", "mutation", "two_opt"]:
        assert sum(t.operator == op for t in a.trace) <= 3

def test_final_two_opt_once_and_same_initial_population():
    d = build_distance_matrix(generate_points(DataConfig(n_points=10)))
    c = GAConfig(population_size=8, generations=10, two_opt_interval=5, trace_limit_per_operator=20)
    hybrid, ga = run_ga(d, c, "hybrid_ga"), run_ga(d, c)
    assert [t.generation for t in hybrid.trace if t.operator == "two_opt"] == [5, 10]
    assert hybrid.history[0] == ga.history[0]
    assert not run_ga(d, replace(c, trace_limit_per_operator=0)).trace

def test_small_instance_matches_exhaustive_optimum_and_zero_case():
    d = build_distance_matrix(np.array([[0, 0], [1, 0], [1, 1], [0, 1]]))
    optimum = min(route_distance(list(r), d) for r in permutations([1, 2, 3]))
    result = run_ga(d, GAConfig(population_size=30, generations=10), "hybrid_ga")
    assert result.best_distance == pytest.approx(optimum)
    assert run_ga(np.zeros((4, 4)), GAConfig(population_size=4, generations=2)).best_distance == 0

@pytest.mark.parametrize("change", [
    {"population_size": True}, {"population_size": 1}, {"generations": 0},
    {"mutation_rate": -0.1}, {"crossover_rate": float("nan")},
    {"tournament_size": 101}, {"elite_size": 100}, {"seed": -1},
    {"two_opt_interval": 0}, {"two_opt_max_passes": 0}, {"trace_limit_per_operator": -1},
])
def test_invalid_config(change):
    with pytest.raises(ValueError):
        run_ga(np.zeros((4, 4)), replace(GAConfig(), **change), "hybrid_ga")

def test_invalid_algorithm():
    with pytest.raises(ValueError):
        run_ga(np.zeros((4, 4)), GAConfig(), "dfs")
