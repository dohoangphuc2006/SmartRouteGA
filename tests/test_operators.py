import numpy as np
import pytest
from algorithms.genetic_algorithm import initialize_population
from algorithms.operators import ordered_crossover, swap_mutation, tournament_selection, select_elites

class CutRng:
    def choice(self, *args, **kwargs):
        return np.array([2, 5])

def test_ox_hand_worked_example():
    a = list(range(1, 9))
    b = [3, 7, 5, 1, 6, 8, 2, 4]
    children = ordered_crossover(a, b, CutRng())
    assert children[0] == [1, 6, 3, 4, 5, 8, 2, 7]
    assert children[1] == [3, 4, 5, 1, 6, 7, 8, 2]
    assert a == list(range(1, 9))
    assert b == [3, 7, 5, 1, 6, 8, 2, 4]

@pytest.mark.parametrize("n", [2, 3, 10, 20, 50])
def test_operators_preserve_permutations_and_inputs(n):
    rng = np.random.default_rng(21)
    population = initialize_population(n, 15, rng)
    for a, b in zip(population, population[1:]):
        originals = (a.copy(), b.copy())
        for child in ordered_crossover(a, b, rng):
            assert sorted(child) == list(range(1, n + 1))
            before = child.copy()
            mutated = swap_mutation(child, rng)
            assert sorted(mutated) == sorted(child)
            assert sum(x != y for x, y in zip(mutated, child)) == 2
            assert child == before
        assert (a, b) == originals

def test_selection_elites_ties_and_copies():
    p = [[1, 2, 3], [2, 1, 3], [3, 2, 1]]
    costs = [8, 3, 3]
    assert tournament_selection(p, costs, 3, np.random.default_rng(0)) == p[1]
    elites = select_elites(p, costs, 2)
    assert elites == [p[1], p[2]]
    elites[0][0] = 100
    assert p[1][0] == 2

def test_invalid_operators():
    with pytest.raises(ValueError):
        ordered_crossover([1, 2], [1, 1], np.random.default_rng(0))
    with pytest.raises(ValueError):
        tournament_selection([[1, 2], [2, 1]], [1, 2], 3, np.random.default_rng(0))
    with pytest.raises(ValueError):
        select_elites([[1, 2], [2, 1]], [1], 1)
