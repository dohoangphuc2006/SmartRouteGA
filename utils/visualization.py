"""Biểu đồ độc lập với Streamlit; dùng Figure để không giữ figure toàn cục."""
from io import BytesIO
import numpy as np
from matplotlib.figure import Figure
from models import Coordinates, OptimizationResult
from utils.validation import coordinates, permutation

LABELS = {"ga": "GA", "hybrid_ga": "Hybrid GA + 2-opt"}
COLORS = {"ga": "#2563eb", "hybrid_ga": "#059669"}
BACKGROUND = "#EDF8EF"

def _style_figure(fig):
    """Nền xanh pastel đồng bộ với giao diện, áp dụng riêng từng hình."""
    fig.set_facecolor(BACKGROUND)
    for ax in fig.axes:
        ax.set_facecolor(BACKGROUND)
        legend = ax.get_legend()
        if legend is not None:
            legend.get_frame().set_facecolor(BACKGROUND)
    return fig

def _label_points(ax, points, route):
    """Chọn vị trí nhãn cách điểm và tránh các cạnh/nhãn đã đặt."""
    # Quy về cùng tỷ lệ để ước lượng khoảng cách bằng điểm in (points).
    scale = 360 / max(float(np.ptp(points, axis=0).max()), 1)
    positions = points * scale
    starts, ends = positions[route[:-1]], positions[route[1:]]
    segments = ends - starts
    lengths_sq = (segments ** 2).sum(axis=1)
    offsets = [(12, 12), (-12, 12), (12, -12), (-12, -12),
               (0, 17), (17, 0), (0, -17), (-17, 0)]
    placed = []
    for index, point in enumerate(positions):
        half_width, half_height = len(str(index)) * 3 + 3, 6
        candidates = []
        for dx, dy in offsets:
            center = point + [dx, dy]
            t = np.clip(((center - starts) * segments).sum(axis=1) /
                        np.maximum(lengths_sq, 1e-12), 0, 1)
            edge_clearance = np.linalg.norm(center - (starts + t[:, None] * segments), axis=1).min()
            point_clearance = np.linalg.norm(positions - center, axis=1).min()
            overlaps = sum(abs(center[0] - old[0]) < half_width + width and
                           abs(center[1] - old[1]) < half_height + height
                           for old, width, height in placed)
            candidates.append((min(edge_clearance, point_clearance) - 100 * overlaps, dx, dy, center))
        _, dx, dy, center = max(candidates, key=lambda item: item[0])
        placed.append((center, half_width, half_height))
        ax.annotate(str(index), points[index], xytext=(dx, dy), textcoords="offset points",
                    ha="center", va="center", fontsize=8, zorder=6,
                    bbox=dict(boxstyle="round,pad=0.15", facecolor=BACKGROUND,
                              edgecolor="none", alpha=0.95))


def plot_route(points: Coordinates, result: OptimizationResult) -> Figure:
    points = coordinates(points)
    route = result.best_route
    if len(route) != len(points) + 1 or route[0] != 0 or route[-1] != 0:
        raise ValueError("Tuyến vẽ phải bắt đầu và kết thúc ở kho 0.")
    permutation(route[1:-1], len(points) - 1)
    fig = Figure(figsize=(7, 6), layout="constrained")
    ax = fig.subplots()
    ax.plot(points[route[:-1], 0], points[route[:-1], 1], "-o", color=COLORS[result.algorithm],
            linewidth=1.4, markersize=4, alpha=0.8, label="Tuyến đường giao hàng")
    # Cạnh cuối được vẽ riêng để nhận ra ngay hướng quay về kho.
    last, depot = points[route[-2]], points[0]
    ax.plot([last[0], depot[0]], [last[1], depot[1]], "--", color="#14532D",
            linewidth=2, label=f"Về kho ({route[-2]} → 0)", zorder=3)
    ax.annotate("", xy=last + 0.72 * (depot - last), xytext=last + 0.44 * (depot - last),
                arrowprops=dict(arrowstyle="-|>", color="#14532D", lw=1.8, mutation_scale=14),
                zorder=4)
    ax.scatter(*points[0], marker="*", s=230, color="#167044", edgecolor="black", zorder=4, label="Kho (0)")
    _label_points(ax, points, route)
    ax.set_title(f"Tuyến đường tốt nhất tìm được bằng {LABELS[result.algorithm]}\n"
                 f"{len(points) - 1} điểm giao hàng · Tổng khoảng cách: {result.best_distance:.2f} đv",
                 fontsize=11, pad=12)
    ax.set(xlabel="X (đơn vị quy ước)", ylabel="Y (đơn vị quy ước)")
    ax.set_aspect("equal", adjustable="box")
    ax.margins(0.12)
    ax.grid(alpha=0.18)
    ax.legend()
    return _style_figure(fig)

def plot_convergence(results: list[OptimizationResult]) -> Figure:
    fig = Figure(figsize=(9, 4), layout="constrained")
    ax = fig.subplots()
    for result in results:
        ax.plot([h.generation for h in result.history], [h.best_distance for h in result.history],
                label=LABELS[result.algorithm], color=COLORS[result.algorithm], linewidth=1.7)
    ax.set(xlabel="Thế hệ", ylabel="Khoảng cách tốt nhất đến hiện tại", title="Quá trình hội tụ")
    ax.grid(alpha=0.18)
    ax.legend()
    return _style_figure(fig)

def figure_png(figure: Figure) -> bytes:
    buffer = BytesIO()
    figure.savefig(buffer, format="png", dpi=160)
    return buffer.getvalue()

def plot_benchmark(summary) -> Figure:
    """So sánh trung bình khoảng cách (kèm SD mẫu) và thời gian."""
    import numpy as np
    fig = Figure(figsize=(11, 4), layout="constrained")
    axes = fig.subplots(1, 2)
    sizes = sorted(summary.n_points.unique())
    x = np.arange(len(sizes))
    for offset, method in [(-0.18, "ga"), (0.18, "hybrid_ga")]:
        data = summary[summary.algorithm == method].set_index("n_points").loc[sizes]
        axes[0].bar(x + offset, data.mean_distance, 0.36, yerr=data.std_distance.fillna(0),
                    capsize=4, color=COLORS[method], label=LABELS[method])
        axes[1].bar(x + offset, data.mean_seconds, 0.36,
                    color=COLORS[method], label=LABELS[method])
    for ax, title, ylabel in zip(axes, ["Khoảng cách trung bình ± SD", "Thời gian trung bình"],
                                ["Đơn vị quy ước", "Giây"]):
        ax.set(xticks=x, xticklabels=sizes, xlabel="Số điểm giao hàng", title=title, ylabel=ylabel)
        ax.grid(axis="y", alpha=0.18)
        ax.legend()
    return _style_figure(fig)
