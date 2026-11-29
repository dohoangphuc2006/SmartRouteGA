"""Kiểm tra đầu vào dùng chung."""
from numbers import Integral, Real
import numpy as np
from models import DataConfig, GAConfig, OptimizationResult


def delivery_count(value):
    """Giới hạn dữ liệu ứng dụng/CSV; lõi vẫn hỗ trợ bài toán nhỏ để kiểm thử."""
    n = integer(value, "Số điểm giao hàng", 3)
    if n > 100:
        raise ValueError("Số điểm giao hàng phải nằm trong khoảng 3–100, chưa tính kho.")
    return n


def validate_result(result, distance_matrix):
    """Xác thực hành trình đầy đủ và khoảng cách trước khi trình bày/xuất."""
    from utils.distance import route_distance

    d = matrix(distance_matrix)
    if not isinstance(result, OptimizationResult):
        raise ValueError("Kết quả thuật toán không đúng định dạng.")
    try:
        route = list(result.best_route)
    except TypeError as exc:
        raise ValueError("Kết quả cần có danh sách thứ tự ghé thăm.") from exc
    if len(route) != len(d) + 1:
        raise ValueError("Tuyến kết quả thiếu hoặc thừa điểm; cần đủ điểm giao hàng và kho ở hai đầu.")
    if any(isinstance(x, (bool, np.bool_)) or not isinstance(x, Integral) for x in route):
        raise ValueError("ID trong tuyến kết quả phải là số nguyên.")
    if route[0] != 0 or route[-1] != 0:
        raise ValueError("Tuyến kết quả phải xuất phát và quay lại kho 0.")
    permutation(route[1:-1], len(d) - 1)
    actual = route_distance(route[1:-1], d)
    reported = real(result.best_distance, "Tổng khoảng cách kết quả", 0)
    if not np.isclose(reported, actual, rtol=1e-9, atol=1e-9):
        raise ValueError("Tổng khoảng cách kết quả không khớp tuyến đường đã tính cả chặng quay về kho.")
    return actual

def integer(v, name, minimum=0):
    if isinstance(v, (bool, np.bool_)) or not isinstance(v, Integral) or v < minimum:
        raise ValueError(f"{name} phải là số nguyên >= {minimum}.")
    return int(v)

def real(v, name, low=None, high=None):
    if isinstance(v, (bool, np.bool_)) or not isinstance(v, Real) or not np.isfinite(v):
        raise ValueError(f"{name} phải là số hữu hạn.")
    if (low is not None and v < low) or (high is not None and v > high):
        raise ValueError(f"{name} nằm ngoài khoảng cho phép.")
    return float(v)

def coordinates(points):
    try:
        p = np.asarray(points, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise ValueError("Tọa độ phải là mảng số.") from exc
    if p.ndim != 2 or p.shape[1] != 2 or len(p) < 3 or not np.isfinite(p).all():
        raise ValueError("Tọa độ cần shape (n+1, 2), n >= 2, không NaN/vô cực.")
    return p

def matrix(value):
    try:
        d = np.asarray(value, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise ValueError("Ma trận phải chứa số.") from exc
    if d.ndim != 2 or d.shape[0] != d.shape[1] or len(d) < 3:
        raise ValueError("Ma trận phải vuông và có ít nhất 3 hàng.")
    if not np.isfinite(d).all() or (d < 0).any():
        raise ValueError("Khoảng cách phải hữu hạn và không âm.")
    if not np.allclose(d, d.T, atol=1e-9, rtol=0) or not np.allclose(np.diag(d), 0, atol=1e-9, rtol=0):
        raise ValueError("Ma trận phải đối xứng và đường chéo bằng 0.")
    return d

def permutation(route, n=None):
    try:
        route = list(route)
    except TypeError as exc:
        raise ValueError("Tuyến phải là hoán vị.") from exc
    n = len(route) if n is None else n
    if n < 2 or len(route) != n or any(isinstance(x, (bool, np.bool_)) or not isinstance(x, Integral) for x in route):
        raise ValueError("Tuyến cần ít nhất 2 mã điểm nguyên, không chứa kho.")
    if sorted(route) != list(range(1, n + 1)):
        raise ValueError("Tuyến phải chứa đúng mã 1..n, không trùng hoặc thiếu.")
    return [int(x) for x in route]

def population_data(population, distances):
    if len(population) < 2:
        raise ValueError("Quần thể cần ít nhất 2 cá thể.")
    routes = [permutation(r, len(population[0])) for r in population]
    costs = np.asarray(distances, dtype=float)
    if costs.shape != (len(routes),) or not np.isfinite(costs).all() or (costs < 0).any():
        raise ValueError("Khoảng cách không khớp quần thể hoặc không hợp lệ.")
    return routes, costs

def data_config(c):
    if not isinstance(c, DataConfig):
        raise ValueError("Cần DataConfig.")
    integer(c.n_points, "Số điểm", 2)
    integer(c.seed, "Seed dữ liệu")
    low, high = real(c.low, "Cận dưới"), real(c.high, "Cận trên")
    if low >= high or not np.isfinite(high - low):
        raise ValueError("Cần cận dưới < cận trên, khoảng sinh hữu hạn.")
    try:
        depot = np.asarray(c.depot, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("Kho cần hai tọa độ hữu hạn.") from exc
    if depot.shape != (2,) or not np.isfinite(depot).all():
        raise ValueError("Kho cần hai tọa độ hữu hạn.")

def two_opt_config(passes, epsilon):
    integer(passes, "Giới hạn lượt 2-opt", 1)
    if real(epsilon, "Ngưỡng cải thiện", 0) == 0:
        raise ValueError("Ngưỡng cải thiện phải > 0.")

def ga_config(c, algorithm):
    if not isinstance(c, GAConfig):
        raise ValueError("Cần GAConfig.")
    if algorithm not in ("ga", "hybrid_ga"):
        raise ValueError("Thuật toán phải là ga hoặc hybrid_ga.")
    p = integer(c.population_size, "Số cá thể", 2)
    integer(c.generations, "Số thế hệ", 1)
    real(c.crossover_rate, "Xác suất lai ghép", 0, 1)
    real(c.mutation_rate, "Xác suất đột biến", 0, 1)
    k = integer(c.tournament_size, "Tournament", 2)
    e = integer(c.elite_size, "Số elite", 1)
    if k > p or e >= p:
        raise ValueError("Cần tournament <= số cá thể và elite < số cá thể.")
    integer(c.seed, "Seed GA")
    integer(c.trace_limit_per_operator, "Giới hạn ví dụ")
    if algorithm == "hybrid_ga":
        two_opt_config(c.two_opt_max_passes, c.improvement_epsilon)
        integer(c.two_opt_interval, "Chu kỳ 2-opt", 1)
