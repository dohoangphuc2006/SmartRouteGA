"""Đọc CSV UTF-8/BOM; hàng được sắp theo ID để khớp chỉ số ma trận."""
import csv
from decimal import Decimal, InvalidOperation
from io import StringIO

import numpy as np

from utils.validation import delivery_count

MAX_CSV_BYTES = 1024 * 1024
SAMPLE_CSV = b"id,x,y\n0,50,50\n1,20,35\n2,65,80\n3,85,45\n4,30,70\n"


def read_points_csv(content: bytes) -> np.ndarray:
    if len(content) > MAX_CSV_BYTES:
        raise ValueError("File CSV vượt giới hạn 1 MB.")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("File CSV phải được lưu bằng UTF-8 hoặc UTF-8 BOM.") from exc
    reader = csv.reader(StringIO(text, newline=""), delimiter=",", strict=True)
    try:
        header = next(reader, None)
        if header is None:
            raise ValueError("File CSV trống. Cần hàng tiêu đề id,x,y.")
        header = [name.strip() for name in header]
        if len(set(header)) != len(header) or any(not name for name in header):
            raise ValueError("Tên cột CSV bị trùng hoặc để trống.")
        missing = [name for name in ("id", "x", "y") if name not in header]
        if missing:
            raise ValueError(f"CSV thiếu cột bắt buộc: {', '.join(missing)}. Dùng dấu phẩy để ngăn cột.")
        positions = [header.index(name) for name in ("id", "x", "y")]
        records = {}
        row_count = 0
        for row in reader:
            line = reader.line_num
            row_count += 1
            if row_count > 101:
                raise ValueError("CSV chỉ hỗ trợ 3–100 điểm giao hàng (4–101 dòng, gồm kho).")
            if len(row) != len(header):
                raise ValueError(f"Dòng {line}: số cột không khớp tiêu đề hoặc dòng trống.")
            values = [row[i].strip() for i in positions]
            for name, value in zip(("id", "x", "y"), values):
                if not value:
                    raise ValueError(f"Dòng {line}: thiếu giá trị {name}.")
            try:
                number = Decimal(values[0])
                if not number.is_finite() or number < 0 or number > 100 or number != number.to_integral_value():
                    raise ValueError
                point_id = int(number)
            except (InvalidOperation, ValueError):
                raise ValueError(f"Dòng {line}: id phải là số nguyên từ 0 đến 100.") from None
            if point_id in records:
                raise ValueError(f"Dòng {line}: id {point_id} bị trùng; mỗi ID chỉ được xuất hiện một lần.")
            try:
                x, y = map(float, values[1:])
            except ValueError:
                raise ValueError(f"Dòng {line}: x, y phải là số thực hữu hạn.") from None
            if not np.isfinite([x, y]).all():
                raise ValueError(f"Dòng {line}: tọa độ x, y không được là NaN hoặc Infinity.")
            records[point_id] = (x, y)
    except csv.Error as exc:
        raise ValueError(f"CSV không đọc được gần dòng {reader.line_num}: dấu nháy hoặc cấu trúc không hợp lệ.") from exc
    if 0 not in records:
        raise ValueError("CSV thiếu kho hàng id = 0.")
    delivery_count(len(records) - 1)
    if set(records) != set(range(len(records))):
        raise ValueError("ID phải liên tiếp từ 0 đến n, không bỏ sót điểm.")
    return np.asarray([records[i] for i in range(len(records))], dtype=np.float64)
