"""Xuất kết quả cùng dữ liệu và cấu hình để tái lập."""
from dataclasses import asdict
from io import BytesIO
import json
from zipfile import ZIP_DEFLATED, ZipFile
import pandas as pd
import numpy as np
from utils.distance import build_distance_matrix
from utils.validation import validate_result
from utils.visualization import figure_png, plot_convergence, plot_route

def result_table(results):
    return pd.DataFrame([{"algorithm": r.algorithm, "best_distance": r.best_distance,
                          "elapsed_seconds": r.elapsed_seconds,
                          "route": " -> ".join(map(str, r.best_route))} for r in results])

def history_table(results):
    return pd.DataFrame([{"algorithm": r.algorithm, "generation": h.generation,
                          "best_distance": h.best_distance} for r in results for h in r.history])

def points_table(points):
    frame = pd.DataFrame(points, columns=["x", "y"])
    frame.insert(0, "point_id", range(len(points)))
    return frame

def csv_bytes(frame):
    return frame.to_csv(index=False).encode("utf-8-sig")

def delivery_points_table(points):
    """CSV có thể nhập lại với quy ước id,x,y."""
    return points_table(points).rename(columns={"point_id": "id"})


def route_table(points, result):
    d = build_distance_matrix(points)
    validate_result(result, d)
    route = np.asarray(result.best_route, dtype=int)
    coords = np.asarray(points, dtype=float)[route]
    legs = np.r_[0.0, d[route[:-1], route[1:]]]
    return pd.DataFrame({"step": range(len(route)), "id": route,
                         "x": coords[:, 0], "y": coords[:, 1],
                         "leg_distance": legs, "cumulative_distance": np.cumsum(legs)})


def route_filename(result):
    return f"smartroute_{result.algorithm}_route.csv"


def export_bundle(points, data_config, results, *, source_info=None):
    routes = [(r, route_table(points, r)) for r in results]
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("points.csv", csv_bytes(points_table(points)))
        archive.writestr("delivery_points.csv", csv_bytes(delivery_points_table(points)))
        archive.writestr("results.csv", csv_bytes(result_table(results)))
        archive.writestr("history.csv", csv_bytes(history_table(results)))
        archive.writestr("run.json", json.dumps(
            {"data_config": asdict(data_config) if data_config is not None else None,
             "data_source": source_info or {"kind": "random"},
             "results": [asdict(r) for r in results]},
            ensure_ascii=False, indent=2))
        archive.writestr("convergence.png", figure_png(plot_convergence(results)))
        for r, frame in routes:
            archive.writestr(route_filename(r), csv_bytes(frame))
            archive.writestr(f"route_{r.algorithm}.png", figure_png(plot_route(points, r)))
    return buffer.getvalue()
