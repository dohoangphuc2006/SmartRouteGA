"""Chạy cặp GA/Hybrid trên cùng dữ liệu, lưu số liệu thật và hình."""
import argparse
from dataclasses import asdict, replace
from datetime import datetime, timezone
import importlib.metadata as metadata
import json
from pathlib import Path
import platform
import numpy as np
import pandas as pd
from algorithms.genetic_algorithm import run_ga
from models import DataConfig, GAConfig
from utils.data_generator import generate_points
from utils.distance import build_distance_matrix
from utils.export import history_table, points_table
from utils.visualization import figure_png, plot_convergence, plot_route, plot_benchmark

def run_benchmark(output_dir, sizes=(10, 20, 50), seeds=(0, 1, 2, 3, 4),
                  data_seed=42, config=None):
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    config = replace(config or GAConfig(), trace_limit_per_operator=0)
    rows, histories = [], []
    for n in sizes:
        dc = DataConfig(n_points=n, seed=data_seed)
        points = generate_points(dc)
        d = build_distance_matrix(points)
        points_table(points).to_csv(output / f"points_{n}.csv", index=False)
        for run_index, seed in enumerate(seeds):
            cfg = replace(config, seed=seed)
            # Đảo thứ tự phương pháp giữa các cặp để giảm ảnh hưởng thứ tự chạy.
            order = ["ga", "hybrid_ga"] if run_index % 2 == 0 else ["hybrid_ga", "ga"]
            results = [run_ga(d, cfg, method) for method in order]
            for result in results:
                rows.append({"n_points": n, "data_seed": data_seed, "algorithm_seed": seed,
                             "algorithm": result.algorithm, **asdict(cfg),
                             "best_distance": result.best_distance, "elapsed_seconds": result.elapsed_seconds,
                             "best_route": json.dumps(result.best_route)})
            history = history_table(results)
            history["n_points"], history["data_seed"], history["algorithm_seed"] = n, data_seed, seed
            histories.append(history)
            if run_index == 0:
                (output / f"convergence_{n}.png").write_bytes(figure_png(plot_convergence(results)))
                for result in results:
                    (output / f"route_{n}_{result.algorithm}.png").write_bytes(figure_png(plot_route(points, result)))
            print(f"Completed n={n}, algorithm_seed={seed}", flush=True)
    raw = pd.DataFrame(rows)
    summary = raw.groupby(["n_points", "algorithm"], as_index=False).agg(
        runs=("best_distance", "size"), best_distance=("best_distance", "min"),
        mean_distance=("best_distance", "mean"), std_distance=("best_distance", "std"),
        mean_seconds=("elapsed_seconds", "mean"))
    paired = raw.pivot(index=["n_points", "data_seed", "algorithm_seed"],
                       columns="algorithm", values=["best_distance", "elapsed_seconds"])
    comparison = paired["best_distance"].copy()
    comparison["improvement_percent"] = 100 * (comparison["ga"] - comparison["hybrid_ga"]) / comparison["ga"].replace(0, np.nan)
    comparison["ga_seconds"] = paired["elapsed_seconds"]["ga"]
    comparison["hybrid_seconds"] = paired["elapsed_seconds"]["hybrid_ga"]
    comparison = comparison.reset_index()
    raw.to_csv(output / "runs.csv", index=False)
    summary.to_csv(output / "summary.csv", index=False)
    (output / "summary.png").write_bytes(figure_png(plot_benchmark(summary)))
    comparison.to_csv(output / "paired_comparison.csv", index=False)
    pd.concat(histories, ignore_index=True).to_csv(output / "history.csv", index=False)
    (output / "environment.json").write_text(json.dumps({
        "created_utc": datetime.now(timezone.utc).isoformat(), "python": platform.python_version(),
        "platform": platform.platform(), "packages": {name: metadata.version(name) for name in
        ("numpy", "pandas", "matplotlib", "streamlit")}, "sizes": list(sizes), "algorithm_seeds": list(seeds),
        "data_seed": data_seed, "config": asdict(config),
        "timing": "Initialization through final history, including 2-opt; excludes data, matrices, plots and export.",
        "std": "Sample standard deviation, ddof=1", "trace_enabled": False,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    return raw, summary, comparison

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("experiments/results"))
    parser.add_argument("--generations", type=int, default=200)
    parser.add_argument("--population", type=int, default=100)
    args = parser.parse_args()
    run_benchmark(args.output, config=GAConfig(population_size=args.population, generations=args.generations))

if __name__ == "__main__":
    main()
