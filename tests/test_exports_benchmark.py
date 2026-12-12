from io import BytesIO
import json
from zipfile import ZipFile
import numpy as np
import pandas as pd
from models import DataConfig, GAConfig
from algorithms.genetic_algorithm import run_ga
from utils.data_generator import generate_points
from utils.distance import build_distance_matrix
from utils.export import export_bundle
from experiments.benchmark import run_benchmark

def test_export_bundle():
    c = DataConfig(n_points=3)
    points = generate_points(c)
    result = run_ga(build_distance_matrix(points), GAConfig(population_size=6, generations=2))
    with ZipFile(BytesIO(export_bundle(points, c, [result]))) as z:
        assert set(z.namelist()) == {"points.csv", "delivery_points.csv", "results.csv", "history.csv",
                                    "run.json", "route_ga.png", "convergence.png", "smartroute_ga_route.csv"}
        assert z.read("route_ga.png").startswith(b"\x89PNG")
        doc = json.loads(z.read("run.json"))
        assert doc["results"][0]["best_route"] == result.best_route
        frame = pd.read_csv(BytesIO(z.read("history.csv")))
        assert len(frame) == 3 and frame.iloc[-1]["best_distance"] == result.best_distance

def test_benchmark_pairing_and_summary(tmp_path):
    raw, summary, pairs = run_benchmark(tmp_path, sizes=(3,), seeds=(0, 1),
        config=GAConfig(population_size=6, generations=2))
    assert len(raw) == 4 and len(pairs) == 2
    for _, group in raw.groupby("algorithm"):
        row = summary[summary.algorithm == group.iloc[0].algorithm].iloc[0]
        assert row.mean_distance == np.mean(group.best_distance)
        assert np.isclose(row.std_distance, np.std(group.best_distance, ddof=1))
    history = pd.read_csv(tmp_path / "history.csv")
    for _, group in history[history.generation == 0].groupby("algorithm_seed"):
        assert group.best_distance.nunique() == 1
    assert (tmp_path / "environment.json").exists()
