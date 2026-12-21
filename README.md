# SmartRoute GA

Đồ án **Ứng dụng thuật toán di truyền kết hợp 2-opt trong tối ưu hóa tuyến đường giao hàng**.
Một xe rời kho, ghé mỗi điểm đúng một lần rồi trở về kho. Dữ liệu là tọa độ 2D mô phỏng, dùng khoảng cách Euclid theo đơn vị quy ước. Kết quả là tuyến tốt nhất tìm được, không bảo đảm tối ưu toàn cục.

## Trạng thái dự án và kết quả

Sản phẩm SmartRoute GA đã hoàn thành các chức năng chính và có thể chạy trên Streamlit. Ứng dụng hỗ trợ GA cơ bản, Hybrid GA kết hợp 2-opt, sinh dữ liệu ngẫu nhiên hoặc nhập CSV, kiểm tra tính hợp lệ của tuyến, so sánh kết quả, trực quan hóa hội tụ và xuất dữ liệu. Dự án có bộ kiểm thử tự động và kết quả thực nghiệm trên các bộ 10, 20 và 50 điểm giao hàng.

- [Dữ liệu đầu vào mẫu](docs/examples/delivery_points.csv).
- [Tuyến đường GA xuất mẫu](docs/examples/smartroute_ga_route.csv).
- [Số liệu tổng hợp](experiments/results/summary.csv), [so sánh từng cặp](experiments/results/paired_comparison.csv), [biểu đồ tổng hợp](experiments/results/summary.png).

## Chạy ứng dụng

Chuẩn bị Git và Python 3.12 (dự án đã được kiểm thử với Python 3.12.10).

### 1. Tải mã nguồn

```powershell
git clone https://github.com/dohoangphuc2006/SmartRouteGA.git
cd SmartRouteGA
```

Nếu đã tải mã nguồn về máy, mở terminal tại thư mục chứa `app.py`.

### 2. Tạo môi trường và cài đặt thư viện

Trên Windows, chạy các lệnh sau trong PowerShell:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -X utf8 -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -X utf8 -m pip check
```

Nếu cần chạy kiểm thử, cài thêm thư viện từ `requirements-dev.txt`:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pip install -r requirements-dev.txt
```

### 3. Khởi động Streamlit

```powershell
.\.venv\Scripts\python.exe -X utf8 -m streamlit run app.py
```

Mở địa chỉ hiển thị trong terminal, thường là `http://localhost:8501`. Dừng ứng dụng bằng `Ctrl+C`.

Các lần chạy tiếp theo chỉ cần thực hiện bước 3 nếu môi trường và thư viện đã được cài đặt. Các lệnh gọi trực tiếp Python trong `.venv` có thể chạy mà không cần kích hoạt môi trường ảo.

Trên macOS/Linux, sử dụng `python3 -m venv .venv` và thay đường dẫn `.\.venv\Scripts\python.exe` trong các lệnh trên bằng `.venv/bin/python`.

## Cách sử dụng

1. Chọn **Nguồn dữ liệu**: **Sinh ngẫu nhiên** hoặc **Tải CSV**. Với ngẫu nhiên, nhập **3–100** điểm (nút **− / +**, bước 1) và seed dữ liệu; mặc định 20 điểm chưa tính kho. Với CSV, tải [file mẫu](docs/examples/delivery_points.csv) hoặc bấm **Tải CSV mẫu** rồi chọn file; số điểm và tọa độ kho được lấy trực tiếp từ CSV.
2. Chọn GA, Hybrid GA + 2-opt hoặc so sánh cả hai.
3. Nhập số cá thể, số thế hệ, xác suất lai ghép/đột biến và seed thuật toán.
4. Mở cấu hình nâng cao nếu muốn đổi tournament, elite hoặc lịch 2-opt.
5. Bấm **Chạy tối ưu**. Xem tổng khoảng cách, thời gian, thứ tự giao hàng và hình tuyến.
6. Xem tab **Hội tụ** và **Các bước thuật toán** để giải thích quá trình tìm kiếm.
7. Trong tab **Dữ liệu và tải xuống**, tải CSV tuyến riêng cho GA/Hybrid hoặc ZIP gồm tọa độ, cấu hình, tuyến, lịch sử, trace và ảnh PNG. CSV tuyến chứa `step,id,x,y,leg_distance,cumulative_distance`, có kho ở cả đầu và cuối, đã tính chặng quay về kho.

CSV đầu vào dùng UTF-8 hoặc UTF-8 BOM, dấu phẩy, có ba cột `id,x,y`; tối đa 1 MB. ID phải liên tiếp từ 0 đến n, duy nhất; 0 là kho, có 3–100 điểm giao. Tọa độ là số thực hữu hạn; các điểm có thể trùng tọa độ. Có thể đổi thứ tự các dòng/cột; chương trình sắp lại theo ID. Không dùng kinh độ/vĩ độ để suy ra quãng đường giao thông.

CSV lỗi sẽ hiện nguyên nhân bằng tiếng Việt và khóa nút chạy. Kết quả từng thuật toán được kiểm tra đủ điểm, không lặp, xuất phát/quay về kho và khớp tổng khoảng cách trước khi hiển thị hoặc xuất file. CSV tọa độ `delivery_points.csv` có thể nhập lại; CSV tuyến có kho lặp ở cuối nên chỉ dùng để xem kết quả.

Hình tuyến dùng tiêu đề “Tuyến đường tốt nhất tìm được bằng …”, kèm tổng khoảng cách bên dưới. Cạnh từ điểm cuối về kho được vẽ nét đứt xanh đậm có mũi tên và chú thích “Về kho”; nhãn là mã điểm giao hàng, không phải thứ tự ghé thăm. Khi cập nhật giao diện, bấm **Chạy tối ưu** lại để tạo gói ảnh tải xuống mới.

Cấu hình không hợp lệ (ví dụ tournament lớn hơn quần thể) hiển thị lỗi để sửa. Khi đổi tham số sau một lần chạy, ứng dụng giữ kết quả cũ và cảnh báo rõ; cần bấm chạy lại để cập nhật. Cấu hình lưu trong tab tải xuống luôn thuộc kết quả đang hiển thị.

## Quy ước thuật toán

- `n_points` không tính kho. Chế độ ngẫu nhiên dùng kho mã 0 ở (50, 50), điểm giao sinh trong [0, 100); chế độ CSV lấy tọa độ kho và các điểm từ file.
- Cá thể là hoán vị 1..n; đầu ra là [0, *hoán_vị, 0].
- Tournament chọn theo khoảng cách nhỏ nhất; OX giữ hoán vị; swap đổi hai vị trí; elites được sao chép.
- Mặc định P=100, G=200, pc=0.9, pm=0.1, tournament=3, elites=2.
- Seed dữ liệu và seed thuật toán độc lập, mặc định cùng 42. RNG cục bộ, không thay trạng thái NumPy toàn cục.
- Hybrid cải thiện một cá thể tốt nhất mỗi 10 thế hệ và ở thế hệ cuối; mỗi lần tối đa 20 lượt first improvement.
- Lịch sử có G+1 bản ghi, từ thế hệ 0, đã tính 2-opt; best distance không tăng.
- Thời gian gồm khởi tạo, GA và 2-opt; không gồm sinh tọa độ, lập ma trận, vẽ và xuất file.
- Hai phương pháp chạy với cùng tọa độ, seed GA và cấu hình GA trong chế độ so sánh.
- Hàm có tiền tố `_` là đường xử lý nội bộ cho dữ liệu đã kiểm tra; API công khai kiểm tra đầu vào.

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest -q
```

Đã đạt **118 test** ngày 13/11/2026, gồm 47 ca bổ sung cho CSV/xác thực. Bao phủ ví dụ tính tay, nghiệm chính xác cho bài toán nhỏ, seed tái lập, toán tử và lịch 2-opt, xuất file/benchmark, biểu đồ, các chế độ giao diện, CSV hợp lệ/sai, chuyển nguồn dữ liệu, 3/100 điểm và từ chối nghiệm sai. Đã chạy thử CSV mẫu trên trình duyệt và tải lại CSV tuyến. Có thể xem [tuyến GA xuất từ lần chạy thử](docs/examples/smartroute_ga_route.csv).

Streamlit AppTest cần kết nối socket nội bộ. Trong môi trường Codex hạn chế mạng, các test giao diện được chạy ngoài sandbox; terminal thông thường trên máy dùng lệnh trên.

## Chạy lại thực nghiệm

```powershell
.\.venv\Scripts\python.exe -X utf8 -m experiments.benchmark
```

Mặc định chạy 30 lượt (3 kích thước × 5 seed GA × 2 phương pháp), ghi vào `experiments/results`. Lệnh này ghi đè các file kết quả cùng tên. Để giữ bộ kết quả đang có:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m experiments.benchmark --output experiments/results_new
```

Có thể dùng `--population` và `--generations` để đổi cấu hình. File environment.json ghi phiên bản môi trường; từng dòng runs.csv ghi cấu hình thực tế. Không kỳ vọng thời gian giống hệt giữa các lần chạy. Biểu đồ tuyến/hội tụ lưu cho seed thuật toán đầu tiên (0), không nhất thiết là seed tốt nhất.

## Cấu trúc dự án

```text
README.md                      Hướng dẫn chạy và kiểm thử
requirements.txt               Thư viện chạy
requirements-dev.txt           Thư viện kiểm thử
app.py                         Giao diện Streamlit
models.py                      Cấu hình, lịch sử, trace và kết quả
algorithms/
    genetic_algorithm.py       Khởi tạo và vòng lặp GA/Hybrid
    operators.py               Tournament, OX, swap, elitism
    two_opt.py                 First improvement 2-opt
utils/
    validation.py              Kiểm tra đầu vào và nghiệm kết quả
    csv_io.py                  Đọc CSV UTF-8/BOM, kiểm tra ID/tọa độ
    data_generator.py          Sinh tọa độ có seed
    distance.py                Khoảng cách và đánh giá tuyến
    visualization.py           Hình tuyến, hội tụ và tổng hợp
    export.py                  CSV/ZIP/JSON/PNG
experiments/
    benchmark.py               Thực nghiệm theo cặp, tổng hợp
    results/                   Số liệu thật và hình
tests/                         Kiểm thử tự động
docs/
    SmartRoute-GA-TASKS.md      Kế hoạch và checklist
    PHAN_1_THIET_KE.md          Mô hình và thiết kế
    PHAN_2_3_KET_QUA.md         Kết quả và hướng dẫn kiểm tra
    CSV_VALIDATION.md          Hướng dẫn CSV và nghiệm thu bổ sung
    examples/                 CSV đầu vào mẫu và tuyến xuất thực tế
    reports/figures/           Báo cáo cuối và hình minh họa
```

`.venv`, `.tmp` và cache được loại khỏi Git.

Đã sắp xếp lại ngày 13/11/2026: tài liệu và báo cáo tập trung trong docs; số liệu thực nghiệm nằm trong experiments/results. Sau khi sắp xếp, 65 test đều đạt và mã băm của 41 file mã nguồn/kiểm thử/thư viện/kết quả khớp trước khi sắp xếp. Các liên kết tài liệu đã được kiểm tra. Cache và file tạm có thể được Python hoặc pytest tự tạo lại khi chạy.
