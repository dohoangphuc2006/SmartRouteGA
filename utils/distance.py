"""Tính khoảng cách Euclid và chu trình khép kín."""
import numpy as np
from models import Coordinates, DistanceMatrix, Permutation
from utils.validation import coordinates, matrix, permutation

def build_distance_matrix(points: Coordinates) -> DistanceMatrix:
    # MA TRẬN KHOẢNG CÁCH: d[i,j] = sqrt((xi-xj)^2 + (yi-yj)^2).
    # Chỉ số 0 là kho; các chỉ số 1..n là điểm giao hàng.
    p = coordinates(points)
    with np.errstate(over="ignore", invalid="ignore"):
        delta = p[:, None, :] - p[None, :, :]
        d = np.hypot(delta[:, :, 0], delta[:, :, 1])
    return matrix(d)

def _route_distance(route, d):
    # HÀM MỤC TIÊU: tổng quãng đường, càng nhỏ càng tốt.
    # Ví dụ route=[2,1,3] được tính theo hành trình 0 -> 2 -> 1 -> 3 -> 0.
    closed = np.asarray([0, *route, 0], dtype=int)
    # Cộng khoảng cách mọi cặp liên tiếp, gồm chặng cuối về kho.
    cost = float(d[closed[:-1], closed[1:]].sum())
    if not np.isfinite(cost):
        raise ValueError("Tổng khoảng cách vượt giới hạn số thực.")
    return cost

def route_distance(route: Permutation, distance_matrix: DistanceMatrix) -> float:
    d = matrix(distance_matrix)
    return _route_distance(permutation(route, len(d) - 1), d)

def _population_distances(population, d):
    # ĐÁNH GIÁ QUẦN THỂ: tính cùng hàm mục tiêu cho nhiều tuyến bằng NumPy.
    # Thêm kho 0 vào đầu/cuối từng hàng; mỗi hàng là một cá thể.
    closed = np.pad(np.asarray(population, dtype=int), ((0, 0), (1, 1)), constant_values=0)
    costs = d[closed[:, :-1], closed[:, 1:]].sum(axis=1)
    if not np.isfinite(costs).all():
        raise ValueError("Tổng khoảng cách vượt giới hạn số thực.")
    return costs
