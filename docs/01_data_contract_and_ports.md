# GIAO ƯỚC DỮ LIỆU & CỔNG KẾT NỐI – GIAI ĐOẠN 1
**Học phần:** Nhập môn Tích hợp Hệ thống  
**Chủ đề 10:** Đánh giá Tight Coupling và Loose Coupling trong thiết kế tích hợp  
**Người lập:** Sinh viên 1 (Nhóm trưởng – Kiến trúc & Phiên bản A)

---

## 1. Mục đích tài liệu
Tài liệu này chốt các giao ước kỹ thuật nền tảng ở **Giai đoạn 1** cho cả nhóm 3 thành viên trước khi lập trình độc lập:
1. Quy hoạch cổng mạng (Port) cho toàn bộ dịch vụ.
2. Thiết kế cơ sở dữ liệu phân tán độc lập cho **Academic Service** và **Finance Service** (không chia sẻ chung Database để phản ánh đúng bài toán tích hợp ứng dụng doanh nghiệp - EAI).
3. Quy ước cấu trúc gói tin JSON của **Phiên bản A (Tight Coupling)** và Hợp đồng thông điệp chuẩn **Canonical Data Model của Phiên bản B (Loose Coupling)**.
4. Các tham số giả lập biến động (Fault/Change Injection) phục vụ thực nghiệm đối chứng 4 kịch bản.

---

## 2. Quy hoạch Cổng kết nối (Port Allocation)

| Thành phần | Công nghệ | Địa chỉ / Port mặc định | Ghi chú thực nghiệm |
| :--- | :--- | :--- | :--- |
| **Academic Service** | Python Flask + SQLite | `http://127.0.0.1:5000` | Cung cấp Web UI & REST API đăng ký học phần cho cả Phiên bản A và B |
| **Finance Service** | Python Flask + SQLite | `http://127.0.0.1:5001` | Khi chạy **Kịch bản 1 (Đổi địa chỉ đích)** sẽ đổi sang Port `5002` |
| **RabbitMQ Broker** *(SV2)* | RabbitMQ (Docker/Local) | AMQP: `5672` / UI: `15672` | Dùng hàng đợi bền vững (`durable=True`) cho Phiên bản B |
| **Integration Adapter** *(SV2)* | Python Worker (`pika` + `requests`) | Chạy nền (Background Consumer) | Đọc từ RabbitMQ, ánh xạ dữ liệu và gọi sang Finance Service |

---

## 3. Thiết kế Cơ sở dữ liệu (Database Schema)

Theo nguyên lý tự trị dữ liệu (Data Autonomy) trong tích hợp hệ thống, mỗi dịch vụ sở hữu tệp SQLite riêng biệt trong thư mục `data/`:

### 3.1. Cơ sở dữ liệu Học vụ (`data/academic.db` – thuộc Academic Service)

1. **Bảng `SinhVien`** (Danh mục sinh viên):
   - `ma_sv` (`TEXT PRIMARY KEY`) – Ví dụ: `B24DCCC232`
   - `ho_ten` (`TEXT NOT NULL`)
   - `lop` (`TEXT NOT NULL`)
   - `nganh` (`TEXT NOT NULL`)

2. **Bảng `HocPhan`** (Danh mục môn học/học phần):
   - `ma_hoc_phan` (`TEXT PRIMARY KEY`) – Ví dụ: `INT1434`
   - `ten_hoc_phan` (`TEXT NOT NULL`) – Ví dụ: `Nhập môn Tích hợp Hệ thống`
   - `so_tin_chi` (`INTEGER NOT NULL`) – Ví dụ: `3`

3. **Bảng `DangKyHocPhan`** (Lịch sử giao dịch đăng ký học phần):
   - `id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
   - `ma_giao_dich` (`TEXT UNIQUE NOT NULL`) – Mã định danh/Correlation ID (UUID)
   - `ma_sv` (`TEXT NOT NULL`)
   - `ma_hoc_phan` (`TEXT NOT NULL`)
   - `hoc_ky` (`TEXT NOT NULL`) – Ví dụ: `2026-1`
   - `so_tin_chi` (`INTEGER NOT NULL`)
   - `phien_ban` (`TEXT NOT NULL`) – `'A'` hoặc `'B'`
   - `trang_thai_dong_bo` (`TEXT NOT NULL`) – `'SYNCED'`, `'QUEUED'`, hoặc `'FAILED'`
   - `thoi_gian_phan_hoi_ms` (`REAL NOT NULL`) – Đo thời gian phản hồi thực tế tại Academic
   - `ghi_chu` (`TEXT`) – Lưu thông báo kết quả hoặc thông điệp lỗi chi tiết
   - `created_at` (`TEXT NOT NULL`)

### 3.2. Cơ sở dữ liệu Tài chính (`data/finance.db` – thuộc Finance Service)

1. **Bảng `CauHinhHocPhi`** (Quy tắc nghiệp vụ đơn giá tín chỉ do Finance nắm giữ):
   - `hoc_ky` (`TEXT PRIMARY KEY`) – Ví dụ: `2026-1`
   - `don_gia_tin_chi` (`INTEGER NOT NULL`) – Mặc định: `500000` (VNĐ/tín chỉ)
   - `updated_at` (`TEXT NOT NULL`)

2. **Bảng `CongNoHocPhi`** (Bản ghi công nợ học phí sinh viên):
   - `id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
   - `ma_giao_dich` (`TEXT UNIQUE`) – Phục vụ kiểm tra **Idempotency** (chống cộng trùng công nợ ở Phiên bản B)
   - `ma_sv` (`TEXT NOT NULL`)
   - `ma_hoc_phan` (`TEXT`)
   - `hoc_ky` (`TEXT NOT NULL`)
   - `so_tin_chi` (`INTEGER NOT NULL`)
   - `don_gia_ap_dung` (`INTEGER NOT NULL`)
   - `tong_hoc_phi` (`INTEGER NOT NULL`)
   - `nguon_tao` (`TEXT NOT NULL`) – `'VERSION_A_DIRECT'` hoặc `'VERSION_B_ADAPTER'`
   - `created_at` (`TEXT NOT NULL`)

---

## 4. Đặc tả Giao thức & Cấu trúc Gói tin (JSON Contracts)

### 4.1. Phiên bản A – Phụ thuộc chặt (SV1 triển khai hoàn chỉnh)
- **Phương thức gọi:** `Academic Service` gọi đồng bộ trực tiếp `HTTP POST http://127.0.0.1:5001/api/v1/create-fee` (hardcode cứng trong mã nguồn `version_a_client.py`).
- **Quy tắc tính toán:** Academic tự gắn cứng đơn giá `500,000 VNĐ/tín chỉ` và nhân sẵn `hoc_phi = so_tin * 500000`.
- **Payload gửi từ Academic sang Finance (Internal Finance Schema):**
```json
{
  "ma_sv": "B24DCCC232",
  "ma_hoc_phan": "INT1434",
  "hoc_ky": "2026-1",
  "so_tin": 3,
  "hoc_phi": 1500000,
  "nguon_tao": "VERSION_A_DIRECT"
}
```

### 4.2. Phiên bản B – Phụ thuộc lỏng (Giao ước cho SV2 triển khai)
- **Bước 1 – Academic phát sự kiện chuẩn (Canonical Event) lên RabbitMQ:**
  - Exchange: `academic.events` (type `direct` hoặc `topic`, `durable=True`)
  - Routing Key: `course.registered`
  - Queue: `finance.tuition.queue` (`durable=True`, `delivery_mode=2`)
  - **Canonical Message Payload** (Không chứa địa chỉ đích, không chứa công thức tính tiền học phí, không phụ thuộc tên trường nội bộ tiếng Việt của Finance):
```json
{
  "event_id": "evt-9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
  "event_type": "course.registered",
  "schema_version": "1.0",
  "timestamp": "2026-11-30T20:00:00+07:00",
  "correlation_id": "corr-9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
  "data": {
    "student_id": "B24DCCC232",
    "course_code": "INT1434",
    "semester": "2026-1",
    "credits": 3
  }
}
```
- **Bước 2 – Integration Adapter (SV2) chuyển đổi & gọi Finance:**
  - Đọc cấu hình URL của Finance và tên trường ánh xạ từ file `.env` / cấu hình mapping.
  - Chuyển đổi `student_id -> ma_sv`, `credits -> so_tin` (hoặc `total_credits` khi Finance đổi schema ở Kịch bản 2), truyền `event_id -> ma_giao_dich`, **không truyền `hoc_phi`** để Finance tự tra cứu bảng `CauHinhHocPhi` và tính toán đúng thẩm quyền nghiệp vụ.

---

## 5. Giao diện Điều khiển Giả lập Biến động trên Finance Service (Hỗ trợ SV3 Kiểm thử)

Để phục vụ **Sinh viên 3** chạy tự động hoặc bán tự động 4 kịch bản biến động, `Finance Service` cung cấp sẵn cả biến môi trường khởi động lẫn API cấu hình runtime:

| Kịch bản | Tham số / Cách kích hoạt tại Finance Service | Hành vi của Finance Service |
| :--- | :--- | :--- |
| **1. Đổi địa chỉ đích** | Khởi động Finance với `--port 5002` (hoặc `FINANCE_PORT=5002`) | Lắng nghe ở cổng `5002` thay vì `5001` |
| **2. Đổi cấu trúc dữ liệu** | `POST /api/v1/simulation/config` với `{"schema_mode": "v2_total_credits"}` | Bắt buộc trường `total_credits` thay cho `so_tin`; trả `400 Bad Request` nếu gửi `so_tin` |
| **3. Tăng độ trễ phản hồi** | `POST /api/v1/simulation/config` với `{"delay_seconds": 10}` | Thực thi `time.sleep(10)` trước khi xử lý tạo công nợ |
| **4. Thay đổi trạng thái Finance** | Tắt tiến trình Finance Service (Ctrl+C) hoặc bật `{"simulate_down": true}` | Ngừng tiếp nhận xử lý giao dịch; kiểm chứng khả năng chịu lỗi và phục hồi |
