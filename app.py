"""Ứng dụng nhập cấu hình, chạy tối ưu, giải thích và xuất kết quả."""
from dataclasses import asdict
from hashlib import sha256
import streamlit as st
from algorithms.genetic_algorithm import run_ga
from models import DataConfig, GAConfig
from utils.data_generator import generate_points
from utils.distance import build_distance_matrix
from utils.csv_io import read_points_csv, SAMPLE_CSV
from utils.export import (csv_bytes, export_bundle, history_table, points_table, result_table,
                          delivery_points_table, route_table, route_filename)
from utils.validation import delivery_count, validate_result
from utils.visualization import LABELS, plot_convergence, plot_route

def main():
    st.set_page_config(page_title="SmartRoute GA", page_icon="🚚", layout="wide")
    st.title("SmartRoute GA")
    st.caption("Một kho · Một xe · Mỗi điểm giao đúng một lần · Quay về kho")
    with st.sidebar:
        st.header("Thiết lập chuyến giao")
        source = st.radio("Nguồn dữ liệu", ["Sinh ngẫu nhiên", "Tải CSV"], key="data_source")
        points, dc, source_info = None, None, None
        if source == "Sinh ngẫu nhiên":
            n = st.number_input("Số điểm giao hàng", min_value=3, max_value=100,
                                value=20, step=1, key="n_points")
            data_seed = st.number_input("Seed dữ liệu", 0, 2**31 - 1, 42, key="data_seed")
            try:
                dc = DataConfig(n_points=delivery_count(n), seed=data_seed)
                points = generate_points(dc)
                source_info = {"kind": "random", "config": asdict(dc)}
            except ValueError as exc:
                st.error(str(exc))
            st.caption("Kho cố định (50, 50). Tọa độ mô phỏng trong [0, 100).")
        else:
            st.download_button("Tải CSV mẫu", SAMPLE_CSV, "delivery_points.csv", "text/csv", key="download_sample")
            uploaded = st.file_uploader("Tải danh sách điểm (id,x,y)", type=["csv"],
                                        max_upload_size=1, key="uploaded_points")
            st.caption("UTF-8, dấu phẩy; id 0 là kho; 3–100 điểm giao hàng. Giới hạn 1 MB.")
            if uploaded is not None:
                try:
                    content = uploaded.getvalue()
                    points = read_points_csv(content)
                    source_info = {"kind": "csv", "filename": uploaded.name,
                                   "sha256": sha256(content).hexdigest(),
                                   "n_points": len(points) - 1, "depot": points[0].tolist()}
                except ValueError as exc:
                    st.error(str(exc))
        mode = st.selectbox("Phương pháp", ["So sánh GA và Hybrid GA", "GA", "Hybrid GA + 2-opt"], key="mode")
        st.subheader("Tham số GA")
        p = st.number_input("Số cá thể", 4, 500, 100, key="population_size")
        g = st.number_input("Số thế hệ", 1, 2000, 200, key="generations")
        pc = st.slider("Xác suất lai ghép", 0.0, 1.0, 0.9, 0.05, key="pc")
        pm = st.slider("Xác suất đột biến", 0.0, 1.0, 0.1, 0.01, key="pm")
        ga_seed = st.number_input("Seed thuật toán", 0, 2**31 - 1, 42, key="ga_seed")
        with st.expander("Cấu hình nâng cao"):
            k = st.number_input("Kích thước tournament", 2, 500, 3, key="tournament")
            e = st.number_input("Số cá thể elite", 1, 499, 2, key="elite")
            interval = st.number_input("Chu kỳ 2-opt (thế hệ)", 1, 2000, 10, key="interval")
            passes = st.number_input("Giới hạn lượt mỗi lần 2-opt", 1, 100, 20, key="passes")
        submitted = st.button("Chạy tối ưu", type="primary", use_container_width=True,
                              disabled=points is None, key="run_optimization")
    if points is None:
        st.info("Hãy tải CSV hợp lệ hoặc chọn Sinh ngẫu nhiên để bắt đầu. Kết quả chỉ được hiển thị khi đầu vào hợp lệ.")
        return
    st.subheader("Dữ liệu đầu vào")
    st.caption(f"{len(points) - 1} điểm giao hàng · Kho id 0: ({points[0, 0]:g}, {points[0, 1]:g})")
    with st.expander("Xem trước tọa độ", expanded=True):
        st.dataframe(delivery_points_table(points).head(10), hide_index=True, use_container_width=True)
        if len(points) > 10:
            st.caption("Hiển thị 10 dòng đầu; số điểm được tính từ toàn bộ dữ liệu.")
    config = GAConfig(population_size=p, generations=g, crossover_rate=pc, mutation_rate=pm,
                      tournament_size=k, elite_size=e, seed=ga_seed,
                      two_opt_interval=interval, two_opt_max_passes=passes)
    signature = (source_info, asdict(config), mode)
    if submitted:
        try:
            d = build_distance_matrix(points)
            algorithms = ["ga", "hybrid_ga"] if mode.startswith("So sánh") else ["ga" if mode == "GA" else "hybrid_ga"]
            with st.spinner("Đang tìm tuyến đường tốt nhất..."):
                results = [run_ga(d, config, algorithm) for algorithm in algorithms]
                for result in results:
                    validate_result(result, d)
                bundle = export_bundle(points, dc, results, source_info=source_info)
            st.session_state["completed_run"] = {
                "signature": signature, "points": points, "data_config": dc,
                "results": results, "bundle": bundle, "source_info": source_info,
            }
        except ValueError as exc:
            st.session_state.pop("completed_run", None)
            st.error(str(exc))
    saved = st.session_state.get("completed_run")
    if saved is None:
        st.info("Chọn dữ liệu, điều chỉnh tham số bên trái rồi bấm Chạy tối ưu.")
        st.scatter_chart(points_table(points), x="x", y="y")
    else:
        if saved["signature"] != signature:
            st.warning("Dữ liệu hoặc tham số đã thay đổi. Kết quả bên dưới thuộc lần chạy trước; bấm Chạy tối ưu để cập nhật.")
        results, points = saved["results"], saved["points"]
        st.subheader("Kết quả tốt nhất tìm được")
        for column, result in zip(st.columns(len(results)), results):
            with column:
                st.metric(LABELS[result.algorithm], f"{result.best_distance:,.2f} đv")
                st.caption(f"Thời gian thuật toán: {result.elapsed_seconds:.3f} giây")
        if len(results) == 2:
            baseline, hybrid = results
            if baseline.best_distance > 0:
                improvement = 100 * (baseline.best_distance - hybrid.best_distance) / baseline.best_distance
                st.info(f"Hybrid giảm {improvement:.2f}% quãng đường so với GA trong lần chạy này. "
                        "Giá trị âm nghĩa là Hybrid tìm được tuyến dài hơn.")
            else:
                st.info("GA có khoảng cách 0; không tính tỷ lệ cải thiện.")
        routes_tab, convergence_tab, steps_tab, data_tab = st.tabs(
            ["Tuyến đường", "Hội tụ", "Các bước thuật toán", "Dữ liệu và tải xuống"])
        with routes_tab:
            for column, result in zip(st.columns(len(results)), results):
                with column:
                    st.pyplot(plot_route(points, result))
                    st.write(" → ".join(map(str, result.best_route)))
        with convergence_tab:
            st.pyplot(plot_convergence(results))
            st.caption("Thế hệ 0 là quần thể ban đầu. Lịch sử đã tính các lần cải thiện bằng 2-opt.")
        with steps_tab:
            st.markdown("**Elitism:** giữ nguyên các cá thể tốt nhất qua mỗi thế hệ. "
                        "**Tournament:** chọn tuyến ngắn nhất trong một nhóm ngẫu nhiên. "
                        "**OX:** giữ một đoạn từ cha mẹ, điền các điểm còn lại theo thứ tự. "
                        "**Swap:** đổi hai điểm. **2-opt:** đảo đoạn khi tổng khoảng cách giảm.")
            for result in results:
                st.subheader(LABELS[result.algorithm])
                if not result.trace:
                    st.info("Không có bản ghi thao tác.")
                for index, step in enumerate(result.trace):
                    with st.expander(f"{index + 1}. {step.operator} · Thế hệ {step.generation}"):
                        st.write("Trước thao tác", step.before)
                        st.write("Sau thao tác", step.after)
                        st.json(step.details)
                if not any(t.operator == "mutation" for t in result.trace):
                    st.caption("Không có đột biến xảy ra trong lần chạy này.")
        with data_tab:
            st.write("Cấu hình của kết quả đang hiển thị")
            st.json({"source": saved.get("source_info"),
                     "data": asdict(saved["data_config"]) if saved["data_config"] is not None else None,
                     "ga": asdict(results[0].config)})
            st.dataframe(points_table(points), hide_index=True)
            st.dataframe(result_table(results), hide_index=True)
            st.download_button("Tải tọa độ CSV (id,x,y)", csv_bytes(delivery_points_table(points)),
                               "delivery_points.csv", "text/csv", key="download_points")
            for result in results:
                st.download_button(f"Tải tuyến {LABELS[result.algorithm]} CSV",
                                   csv_bytes(route_table(points, result)), route_filename(result),
                                   "text/csv", key=f"download_route_{result.algorithm}")
            st.download_button("Tải kết quả CSV", csv_bytes(result_table(results)),
                               "results.csv", "text/csv", key="download_results")
            st.download_button("Tải lịch sử CSV", csv_bytes(history_table(results)),
                               "history.csv", "text/csv", key="download_history")
            st.download_button("Tải toàn bộ kết quả và ảnh (ZIP)", saved["bundle"],
                               "smartroute_results.zip", "application/zip", key="download_bundle")
    st.caption("Khoảng cách Euclid theo đơn vị quy ước; chưa mô phỏng đường giao thông. "
               "GA và Hybrid GA không bảo đảm nghiệm tối ưu toàn cục.")

if __name__ == "__main__":
    main()
