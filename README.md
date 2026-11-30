# Chủ đề 10: Đánh giá Tight Coupling và Loose Coupling trong Thiết kế Tích hợp

**Học phần:** Nhập môn Tích hợp Hệ thống  
**Bài toán thực nghiệm:** Trao đổi thông tin đăng ký học phần & khởi tạo công nợ học phí giữa hai hệ thống độc lập **Academic Service** ↔ **Finance Service** theo hai kiến trúc đối chứng **Phiên bản A (Tight Coupling)** và **Phiên bản B (Loose Coupling)**.

---

## 1. Cấu trúc Dự án & Phân công Nhóm 3 Sinh viên

```text
BTL_THHT/
├── README.md                                  # [SV1] Hướng dẫn cài đặt và chạy lại Demo
├── run_sv1_demo.ps1                           # [SV1] Script bật nhanh cả 2 dịch vụ trên Windows
├── requirements.txt                           # Danh sách thư viện Python
├── data/                                      # Tự động sinh 2 CSDL độc lập: academic.db & finance.db
├── docs/
│   ├── 01_data_contract_and_ports.md          # [SV1] Giao ước dữ liệu Giai đoạn 1 (DB, Port, JSON A & B)
│   ├── 02_architecture_design.md              # [SV1] Sơ đồ kiến trúc Mermaid & Phân tích 5 chiều phụ thuộc
│   ├── 03_sv1_van_dap_notes.md                # [SV1] Cẩm nang câu hỏi & trả lời vấn đáp cá nhân SV1
│   └── Bao_cao_Tong_hop_Chu_de_10.docx        # [SV1] Báo cáo Word tổng hợp toàn bộ đề tài
├── services/
│   ├── academic_service/                      # [SV1] Dịch vụ Học vụ (Port 5000) + Luồng Phiên bản A
│   │   ├── app.py                             # REST API & Web Dashboard đăng ký học phần
│   │   ├── db.py                              # Quản lý SQLite academic.db (SinhVien, HocPhan, DangKyHocPhan)
│   │   ├── version_a_client.py                # [SV1] Luồng Phiên bản A gắn cứng 5 chiều phụ thuộc
│   │   └── version_b_publisher.py             # [Hook cho SV2] Đóng gói Canonical Event & đẩy RabbitMQ
│   └── finance_service/                       # [SV1] Dịch vụ Tài chính (Port 5001) + Bộ giả lập biến động
│       ├── app.py                             # API /api/v1/create-fee + điều khiển giả lập 4 kịch bản lỗi
│       └── db.py                              # Quản lý SQLite finance.db (CauHinhHocPhi, CongNoHocPhi)
├── middleware_adapter/                        # [Khu vực của Sinh viên 2]
│   ├── .env.example                           # Cấu hình ngoài cho RabbitMQ & Finance URL / Field Mapping
│   ├── canonical_contract.json                # JSON Schema hợp đồng thông điệp chuẩn
│   ├── adapter_skeleton.py                    # Khung Integration Adapter cho SV2 phát triển
│   └── README_SV2.md                          # Hướng dẫn ghép nối dành cho SV2
├── tests_and_qa/                              # [Khu vực của Sinh viên 3]
│   └── README_SV3.md                          # Đặc tả API giả lập lỗi để SV3 viết Postman / Test Script
└── scripts/
    ├── verify_sv1_version_a.py                # [SV1] Kiểm thử tự động toàn bộ dịch vụ lõi & Phiên bản A
    └── generate_report_docx.py                # [SV1] Script xuất file Báo cáo Word (.docx)
```

---

## 2. Hướng dẫn Cài đặt & Khởi chạy Nhanh (Demo Phiên bản A – SV1)

### Bước 1: Cài đặt môi trường ảo Python
Mở PowerShell tại thư mục gốc dự án `BTL_THHT`:
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Bước 2: Khởi chạy hai dịch vụ Academic và Finance
**Cách 1 – Khởi chạy tự động bằng 1 lệnh trên Windows:**
```powershell
.\run_sv1_demo.ps1
```

**Cách 2 – Mở 2 cửa sổ Terminal riêng biệt (khuyên dùng khi trình diễn để quan sát log trực tiếp):**
- **Terminal 1 (Finance Service – Port 5001):**
  ```powershell
  .\.venv\Scripts\python.exe -m services.finance_service.app --port 5001
  ```
- **Terminal 2 (Academic Service – Port 5000):**
  ```powershell
  .\.venv\Scripts\python.exe -m services.academic_service.app --port 5000
  ```

### Bước 3: Mở giao diện Web trực quan
- **Hệ thống Học vụ (Academic):** `http://127.0.0.1:5000`
- **Hệ thống Tài chính (Finance & Bảng giả lập lỗi):** `http://127.0.0.1:5001`

---

## 3. Hướng dẫn Chạy Thực nghiệm 4 Tình huống Biến động trên Phiên bản A

Sau khi kiểm tra luồng chuẩn (chọn sinh viên `B24DCCC232`, môn `INT1434 - 3 tín chỉ`, bấm **Gửi theo Phiên bản A** $\rightarrow$ tạo công nợ `1,500,000 VNĐ` thành công trong ~15 ms):

1. **Tình huống 1 – Thay đổi địa chỉ đích (Location Coupling):**
   - Tắt cửa sổ Terminal của Finance Service (`Ctrl + C`) và khởi chạy lại ở cổng `5002`:
     ```powershell
     .\.venv\Scripts\python.exe -m services.finance_service.app --port 5002
     ```
   - Quay lại Academic (`http://127.0.0.1:5000`) bấm đăng ký $\rightarrow$ Lỗi `ConnectionRefusedError` ngay lập tức vì `http://127.0.0.1:5001/api/v1/create-fee` bị gắn cứng trong `services/academic_service/version_a_client.py`.

2. **Tình huống 2 – Đổi cấu trúc một trường dữ liệu (Data Format / Schema Coupling):**
   - Chạy lại Finance ở cổng `5001`. Trên Dashboard Finance (`http://127.0.0.1:5001`), bấm nút **"KB2: Đổi 'so_tin' → 'total_credits'"** (hoặc gọi `POST /api/v1/simulation/config` với `{"schema_mode": "v2_total_credits"}`).
   - Bấm đăng ký tại Academic $\rightarrow$ Gãy luồng với lỗi `[HTTP 400] KeyError: 'total_credits'`.

3. **Tình huống 3 – Tăng độ trễ phản hồi (Temporal Coupling):**
   - Khôi phục schema về `'so_tin'`, sau đó bấm **"KB3: Bật trễ 10 giây"** trên Dashboard Finance (`{"delay_seconds": 10}`).
   - Bấm đăng ký tại Academic $\rightarrow$ Giao diện và luồng xử lý của Academic bị **treo đồng bộ suốt ~10,000 ms** mới trả kết quả cho sinh viên.

4. **Tình huống 4 – Thay đổi trạng thái Finance (Temporal Coupling & Fault Tolerance):**
   - Tắt hẳn Finance Service (hoặc bấm **"KB4: Giả lập Finance Offline"**).
   - Bấm đăng ký tại Academic $\rightarrow$ Giao dịch báo `FAILED`, dữ liệu công nợ tại Finance bị mất hoàn toàn và **không tự phục hồi** khi bật lại Finance.

5. **Kiểm chứng bổ sung – Phụ thuộc Quy tắc Nghiệp vụ (Business Logic Coupling):**
   - Trên Dashboard Finance, đổi đơn giá tín chỉ từ `500,000` lên `650,000` VNĐ/TC.
   - Bấm đăng ký môn 3 tín chỉ ở Phiên bản A $\rightarrow$ Academic vẫn tự nhân đơn giá cứng cũ (`1,500,000đ` thay vì `1,950,000đ`), Finance phát hiện và gắn nhãn cảnh báo sai lệch quy tắc nghiệp vụ ngay trên sổ cái!

---

## 4. Chạy Kiểm thử Tự động Toàn bộ Phần việc Sinh viên 1

```powershell
.\.venv\Scripts\python.exe scripts\verify_sv1_version_a.py
```
Script sẽ tự động bật các dịch vụ, chạy kiểm chứng luồng chuẩn + 5 chiều phụ thuộc + tính lũy đẳng (Idempotency) của Finance API và dọn sạch dữ liệu sau khi hoàn tất.
