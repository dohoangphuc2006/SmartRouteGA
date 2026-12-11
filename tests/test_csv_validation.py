from dataclasses import replace
from io import BytesIO
import json
from zipfile import ZipFile

import numpy as np
import pandas as pd
import pytest

from algorithms.genetic_algorithm import run_ga
from models import GAConfig
from utils.csv_io import read_points_csv, SAMPLE_CSV, MAX_CSV_BYTES
from utils.distance import build_distance_matrix
from utils.export import route_table, csv_bytes, delivery_points_table, export_bundle, route_filename
from utils.validation import delivery_count, validate_result


def csv_for_n(n):
    return ("id,x,y\n" + "\n".join(f"{i},{i},0" for i in range(n + 1))).encode()


def test_sample_bom_unsorted_columns_and_roundtrip():
    expected = [[50, 50], [20, 35], [65, 80], [85, 45], [30, 70]]
    points = read_points_csv(SAMPLE_CSV)
    np.testing.assert_array_equal(points, expected)
    np.testing.assert_array_equal(read_points_csv(b"\xef\xbb\xbf" + SAMPLE_CSV), expected)
    source = b"y,id,x,note\r\n70,4,30,end\r\n50,0,50,kho\r\n45,3,85,c\r\n35,1,20,a\r\n80,2,65,b\r\n"
    np.testing.assert_array_equal(read_points_csv(source), expected)
    np.testing.assert_array_equal(read_points_csv(csv_bytes(delivery_points_table(points))), points)


@pytest.mark.parametrize("payload,message", [
    (b"", "trống"), (b"id,x\n0,1", "thiếu cột"),
    (b"id;x;y\n0;1;2", "thiếu cột"), (b"id,x,x,y\n0,1,1,2", "trùng"),
    (SAMPLE_CSV.replace(b"4,30,70", b"1,30,70"), "trùng"),
    (SAMPLE_CSV.replace(b"0,50,50\n", b""), "thiếu kho"),
    (SAMPLE_CSV.replace(b"4,30,70", b"5,30,70"), "liên tiếp"),
    (SAMPLE_CSV.replace(b"4,30,70", b"4.5,30,70"), "số nguyên"),
    (SAMPLE_CSV.replace(b"4,30,70", b"NaN,30,70"), "số nguyên"),
    (SAMPLE_CSV.replace(b"4,30,70", b"-1,30,70"), "số nguyên"),
    (SAMPLE_CSV.replace(b"4,30,70", b",30,70"), "thiếu giá trị id"),
    (SAMPLE_CSV.replace(b"4,30,70", b"4,,70"), "thiếu giá trị x"),
    (SAMPLE_CSV.replace(b"4,30,70", b"4,30,"), "thiếu giá trị y"),
    (SAMPLE_CSV.replace(b"4,30,70", b"4,abc,70"), "số thực"),
    (SAMPLE_CSV.replace(b"4,30,70", b"4,NaN,70"), "NaN"),
    (SAMPLE_CSV.replace(b"4,30,70", b"4,inf,70"), "Infinity"),
    (SAMPLE_CSV.replace(b"4,30,70", b"4,30,-Infinity"), "Infinity"),
    (SAMPLE_CSV.replace(b"4,30,70", b"4,1e999,70"), "Infinity"),
    (SAMPLE_CSV.replace(b"4,30,70", b"4,30,70,80"), "số cột"),
    (SAMPLE_CSV.replace(b"4,30,70", b'4,"30,70'), "không đọc được"),
    (SAMPLE_CSV + b"\n", "dòng trống"), (b"\xff\xfeid,x,y", "UTF-8"),
    (b"x" * (MAX_CSV_BYTES + 1), "1 MB"),
    (csv_for_n(2), "Số điểm"), (csv_for_n(101), "3–100"),
])
def test_bad_csv(payload, message):
    with pytest.raises(ValueError, match=message):
        read_points_csv(payload)


@pytest.mark.parametrize("n", [3, 100])
@pytest.mark.parametrize("method", ["ga", "hybrid_ga"])
def test_limits_and_export_have_closed_tour(n, method):
    points = read_points_csv(csv_for_n(n))
    d = build_distance_matrix(points)
    result = run_ga(d, GAConfig(population_size=8, generations=3), method)
    validate_result(result, d)
    frame = pd.read_csv(BytesIO(csv_bytes(route_table(points, result))))
    assert list(frame.columns) == ["step", "id", "x", "y", "leg_distance", "cumulative_distance"]
    assert frame.step.tolist() == list(range(n + 2))
    assert frame.id.tolist() == result.best_route
    assert frame.iloc[0].leg_distance == 0
    assert frame.iloc[0].id == frame.iloc[-1].id == 0
    assert sorted(frame.id.iloc[1:-1]) == list(range(1, n + 1))
    assert frame.leg_distance.sum() == pytest.approx(result.best_distance)
    assert frame.cumulative_distance.iloc[-1] == pytest.approx(result.best_distance)
    xy = frame[["x", "y"]].to_numpy()
    np.testing.assert_allclose(frame.leg_distance.iloc[1:], np.linalg.norm(np.diff(xy, axis=0), axis=1))


def test_duplicate_coordinates_are_valid():
    points = read_points_csv(b"id,x,y\n0,7,9\n1,7,9\n2,7,9\n3,7,9\n")
    for method in ("ga", "hybrid_ga"):
        r = run_ga(build_distance_matrix(points), GAConfig(population_size=4, generations=2), method)
        assert route_table(points, r).leg_distance.sum() == 0


@pytest.mark.parametrize("method", ["ga", "hybrid_ga"])
def test_invalid_results_rejected_before_export(method):
    points = read_points_csv(SAMPLE_CSV)
    d = build_distance_matrix(points)
    result = run_ga(d, GAConfig(population_size=8, generations=3), method)
    invalid = [replace(result, best_route=r) for r in
               ([0, 1, 2, 3, 0], [0, 1, 1, 3, 4, 0], [0, 1, 2, 3, 5, 0],
                [0, 1, 2, 3, 4, 1], [1, 1, 2, 3, 4, 0], [False, 1, 2, 3, 4, 0])]
    invalid += [replace(result, best_distance=v) for v in
                (float("nan"), float("inf"), -1, result.best_distance - d[result.best_route[-2], 0])]
    for bad in invalid:
        with pytest.raises(ValueError):
            validate_result(bad, d)
        with pytest.raises(ValueError):
            route_table(points, bad)
        with pytest.raises(ValueError):
            export_bundle(points, None, [bad])


def test_csv_bundle_metadata_and_separate_routes():
    points = read_points_csv(SAMPLE_CSV)
    d = build_distance_matrix(points)
    results = [run_ga(d, GAConfig(population_size=8, generations=3), method) for method in ("ga", "hybrid_ga")]
    source = {"kind": "csv", "filename": "demo.csv", "n_points": 4, "depot": [50, 50]}
    with ZipFile(BytesIO(export_bundle(points, None, results, source_info=source))) as z:
        meta = json.loads(z.read("run.json"))
        assert meta["data_config"] is None and meta["data_source"] == source
        np.testing.assert_array_equal(read_points_csv(z.read("delivery_points.csv")), points)
        for result in results:
            frame = pd.read_csv(BytesIO(z.read(route_filename(result))))
            assert frame.id.tolist() == result.best_route
            assert frame.leg_distance.sum() == pytest.approx(result.best_distance)


@pytest.mark.parametrize("n", [2, 101, True, 4.5])
def test_manual_count_validation(n):
    with pytest.raises(ValueError):
        delivery_count(n)
