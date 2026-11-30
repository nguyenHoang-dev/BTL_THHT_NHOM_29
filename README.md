# BTL Nhập môn Tích hợp Hệ thống – Nhóm 29
## Chủ đề 10: Đánh giá Tight Coupling và Loose Coupling trong Thiết kế Tích hợp

**Học phần:** Nhập môn Tích hợp Hệ thống  
**Nhóm thực hiện:** Nhóm 29  
**Bài toán thực nghiệm:** Thiết kế và đối chứng hai phiên bản kiến trúc tích hợp trao đổi thông tin đăng ký học phần – khởi tạo công nợ học phí giữa hai phân hệ độc lập **Academic Service (Học vụ)** và **Finance Service (Tài chính)**.

---

## 1. Mục tiêu Đề tài & Trọng tâm Nghiên cứu

Dự án tập trung phân tích lý thuyết và kiểm chứng thực nghiệm **5 chiều phụ thuộc (Dimensions of Coupling)** trong tích hợp ứng dụng doanh nghiệp:
1. **Interface Coupling (Phụ thuộc giao diện):** Gọi trực tiếp endpoint nội bộ của đích so với giao tiếp qua hợp đồng trung gian / Adapter.
2. **Data Format / Schema Coupling (Phụ thuộc cấu trúc dữ liệu):** Ràng buộc cứng vào tên trường nội bộ (`so_tin`, `hoc_phi`) so với Hợp đồng thông điệp chuẩn (*Canonical Data Model*).
3. **Location Coupling (Phụ thuộc vị trí dịch vụ):** Gắn cứng (hardcode) địa chỉ IP/Port trong mã nguồn so với tách cấu hình ngoài (`.env`) và định tuyến qua Message Broker.
4. **Temporal Coupling (Phụ thuộc thời điểm hoạt động):** Giao tiếp HTTP đồng bộ chặn luồng (*Blocking*) so với xử lý bất đồng bộ qua hàng đợi bền vững (*Durable Queue*).
5. **Business Logic Coupling (Phụ thuộc quy tắc nghiệp vụ):** Hệ thống nguồn tự tính toán công thức nghiệp vụ của hệ thống đích so với đảm bảo *High Cohesion* (mỗi phân hệ tự chủ quy tắc nghiệp vụ riêng).

> **Nguyên lý phản biện xuyên suốt đề tài:** Mức độ *Coupling* phụ thuộc vào thiết kế kiến trúc và hợp đồng tích hợp chứ không cố định theo công nghệ truyền tải — ***không kết luận phương thức HTTP luôn chặt và Message Queue luôn lỏng***.

---

## 2. Kiến trúc Tổng thể Hệ thống (Phiên bản A vs Phiên bản B)

```mermaid
flowchart LR
    Client["Sinh viên / Web UI / Postman"] --> Acad["Academic Service (:5000)\nSQLite: academic.db"]

    Acad ==>|"Phiên bản A (Tight Coupling)\nHTTP POST đồng bộ (Hardcode URL, Schema & Học phí)"| Fin["Finance Service (:5001 / :5002)\nSQLite: finance.db"]

    Acad -->|"Phiên bản B (Loose Coupling)\n1. Publish Canonical Event"| MQ[["RabbitMQ Broker (:5672)\nDurable Queue + Persistent Msg"]]
    MQ -->|"2. Consume Event"| Adapter["Integration Adapter\n(Đọc .env & Ánh xạ Schema)"]
    Adapter -->|"3. HTTP POST theo .env\n(Idempotent + Tự tính phí tại Finance)"| Fin
```

### Quy hoạch Cổng kết nối & Thành phần Hệ thống

| Thành phần | Công nghệ | Cổng mặc định | Vai trò trong kiến trúc |
| :--- | :--- | :--- | :--- |
| **Academic Service** | Python Flask + SQLite (`academic.db`) | `http://127.0.0.1:5000` | Quản lý sinh viên, học phần; cung cấp API & Dashboard đăng ký cho cả Phiên bản A và B |
| **Finance Service** | Python Flask + SQLite (`finance.db`) | `http://127.0.0.1:5001` | Quản lý đơn giá tín chỉ, sổ cái công nợ, kiểm tra *Idempotency* và giả lập 4 kịch bản biến động (đổi sang `5002` ở Kịch bản 1) |
| **RabbitMQ Broker** | RabbitMQ (`3-management`) | AMQP `5672` / UI `15672` | Hàng đợi thông điệp bền vững phục vụ tách rời phụ thuộc thời gian & vị trí cho Phiên bản B |
| **Integration Adapter** | Python Worker (`pika` + `requests` + `.env`) | Tiến trình nền (Worker) | Tiêu thụ Canonical Event, ánh xạ trường dữ liệu động và đồng bộ sang Finance Service |

---

## 3. Cấu trúc Thư mục Dự án & Phân công Nhóm

```text
BTL_THHT_NHOM_29/
├── README.md                                  # Tài liệu tổng quan và hướng dẫn vận hành toàn dự án
├── requirements.txt                           # Danh sách thư viện Python dùng chung cho cả nhóm
├── run_sv1_demo.ps1                           # Script khởi chạy nhanh 2 dịch vụ lõi trên Windows
├── data/                                      # Tự động khởi tạo 2 CSDL độc lập: academic.db & finance.db
├── docs/                                      # Tài liệu kiến trúc, giao ước dữ liệu & báo cáo tổng hợp
│   ├── 01_data_contract_and_ports.md          # Giao ước CSDL, cổng kết nối và hợp đồng JSON Giai đoạn 1
│   ├── 02_architecture_design.md              # Sơ đồ kiến trúc chi tiết A/B, Sequence Diagram & phân tích Coupling
│   └── Bao_cao_Tong_hop_Chu_de_10.docx        # Báo cáo Word tổng hợp của nhóm
├── services/                                  # Hai phân hệ nghiệp vụ lõi (Academic & Finance)
│   ├── academic_service/                      # Dịch vụ Học vụ (:5000) – Luồng A & Điểm phát sự kiện Luồng B
│   └── finance_service/                       # Dịch vụ Tài chính (:5001) – Tính công nợ, Idempotency & Fault Injection
├── middleware_adapter/                        # Hạ tầng RabbitMQ, cấu hình .env & Integration Adapter (Phiên bản B)
│   ├── .env.example                           # Mẫu cấu hình biến môi trường ngoài mã nguồn
│   ├── canonical_contract.json                # Đặc tả JSON Schema cho Hợp đồng thông điệp chuẩn
│   ├── adapter_skeleton.py                    # Khung chuyển đổi dữ liệu Canonical -> Finance Schema
│   └── README_SV2.md                          # Đặc tả nhiệm vụ chi tiết của Thành viên 2
├── tests_and_qa/                              # Bộ kịch bản kiểm thử Postman/Script & Bằng chứng thực nghiệm
│   └── README_SV3.md                          # Đặc tả nhiệm vụ kiểm thử 4 kịch bản & lý thuyết của Thành viên 3
└── scripts/                                   # Các kịch bản tiện ích kiểm tra tự động & xuất báo cáo
    ├── verify_sv1_version_a.py
    └── generate_report_docx.py
```

| Thành viên | Vai trò phụ trách | Tài liệu & Khu vực làm việc chính |
| :--- | :--- | :--- |
| **Sinh viên 1 (Nhóm trưởng)** | Kiến trúc tổng thể, 2 dịch vụ lõi Academic – Finance, Phiên bản A & Tổng hợp báo cáo | `docs/`, `services/academic_service/`, `services/finance_service/` |
| **Sinh viên 2** | Hạ tầng RabbitMQ, Hợp đồng Canonical, cấu hình ngoài `.env`, Integration Adapter & Phiên bản B | `middleware_adapter/`, `services/academic_service/version_b_publisher.py` ([Xem README_SV2.md](middleware_adapter/README_SV2.md)) |
| **Sinh viên 3** | Bộ kiểm thử 4 tình huống biến động, thu thập bằng chứng đối chứng A/B & Chuyên đề phản biện lý thuyết | `tests_and_qa/`, `docs/` ([Xem README_SV3.md](tests_and_qa/README_SV3.md)) |

---

## 4. Hướng dẫn Cài đặt & Khởi chạy Toàn Hệ thống

### Bước 1: Cài đặt môi trường Python
```powershell
git clone https://github.com/nguyenHoang-dev/BTL_THHT_NHOM_29.git
cd BTL_THHT_NHOM_29
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Bước 2: Cấu hình biến môi trường & Khởi chạy Middleware (cho Phiên bản B)
1. Sao chép tệp cấu hình mẫu ra thư mục gốc:
   ```powershell
   Copy-Item middleware_adapter\.env.example .env
   ```
2. Khởi chạy RabbitMQ Broker (qua Docker hoặc dịch vụ RabbitMQ cài sẵn trên máy):
   - AMQP lắng nghe tại `127.0.0.1:5672`
   - Giao diện quản trị RabbitMQ Management: `http://127.0.0.1:15672` (`guest` / `guest`)

### Bước 3: Khởi chạy các Dịch vụ
Mở các cửa sổ Terminal tại thư mục gốc dự án (hoặc chạy `.\run_sv1_demo.ps1` để bật nhanh 2 dịch vụ lõi):

1. **Finance Service (Port 5001):**
   ```powershell
   .\.venv\Scripts\python.exe -m services.finance_service.app --port 5001
   ```
2. **Academic Service (Port 5000):**
   ```powershell
   .\.venv\Scripts\python.exe -m services.academic_service.app --port 5000
   ```
3. **Integration Adapter Worker (Phiên bản B):**
   ```powershell
   .\.venv\Scripts\python.exe middleware_adapter\adapter_service.py
   ```

### Bước 4: Truy cập Giao diện Trực quan & API Chính
- **Academic Web Dashboard:** `http://127.0.0.1:5000`
  - API Phiên bản A: `POST /api/v1/version-a/register`
  - API Phiên bản B: `POST /api/v1/version-b/register`
- **Finance Web Dashboard & Bảng điều khiển giả lập biến động:** `http://127.0.0.1:5001`
  - API Tạo công nợ: `POST /api/v1/create-fee`
  - API Cấu hình kịch bản lỗi: `POST /api/v1/simulation/config`
  - API Cập nhật đơn giá tín chỉ: `POST /api/v1/pricing`

---

## 5. Kịch bản Thực nghiệm Đối chứng 4 Tình huống Biến động (A vs B)

Hệ thống tích hợp sẵn công cụ giả lập biến động trên **Finance Service** để kiểm chứng thực tế sự khác biệt giữa hai kiến trúc:

| Tình huống thực nghiệm | Cách kích hoạt biến động | Hành vi Phiên bản A (Tight Coupling) | Hành vi Phiên bản B (Loose Coupling) |
| :--- | :--- | :--- | :--- |
| **1. Thay đổi địa chỉ đích** | Khởi chạy lại Finance với tham số `--port 5002` | Lỗi `ConnectionRefusedError`; phải sửa trực tiếp URL gắn cứng trong code Academic và khởi động lại | Academic không bị ảnh hưởng; chỉ cập nhật `FINANCE_TARGET_URL` trong tệp `.env` của Adapter |
| **2. Đổi cấu trúc trường dữ liệu** | Bật `{"schema_mode": "v2_total_credits"}` (`so_tin` → `total_credits`) | Lỗi `400 Bad Request (KeyError: 'total_credits')`; bắt buộc sửa payload trong code Academic | Academic vẫn phát Canonical `credits`; chỉ đổi biến ánh xạ trường tại cấu hình của Adapter |
| **3. Tăng độ trễ phản hồi** | Bật `{"delay_seconds": 10}` tại Finance Service | Luồng đăng ký tại Academic bị treo đồng bộ suốt **~10.000 ms** (dễ gây nghẽn/Timeout) | Academic phản hồi `202 Accepted` trong vài mili-giây; độ trễ 10s được cô lập ở tầng xử lý nền |
| **4. Thay đổi trạng thái Finance** | Tắt hẳn Finance Service $\rightarrow$ Đăng ký $\rightarrow$ Bật lại Finance | Giao dịch thất bại, mất dữ liệu công nợ tại Finance và không tự động phục hồi | Academic vẫn tiếp nhận đăng ký; thông điệp lưu bền vững trong Queue và tự đồng bộ đủ khi Finance bật lại |
| **5. Đổi quy tắc đơn giá** *(Bổ sung)* | Đổi đơn giá tín chỉ từ `500.000đ` lên `650.000đ/TC` | Academic tự nhân giá cứng cũ (`1.500.000đ`), gây lệch công nợ so với biểu phí mới | Academic chỉ gửi số tín chỉ; Finance tự tra bảng `CauHinhHocPhi` và tính chuẩn `1.950.000đ` |

---

## 6. Quy trình Phối hợp trên Git cho Các Thành viên Nhóm 29

Nhánh tích hợp chính thức của nhóm trên GitHub là **`dev`**. Mỗi thành viên làm việc trên nhánh cá nhân riêng và tạo Pull Request về `dev`:

```powershell
# 1. Lấy code mới nhất từ nhánh dev chính
git checkout dev
git pull origin dev

# 2. Tạo nhánh cá nhân theo cú pháp Ho-Ten-MSSV (nếu chưa tạo)
git checkout -b <Ho-Ten-MSSV>

# 3. Sau khi hoàn thành nhiệm vụ và kiểm thử, commit & đẩy nhánh cá nhân lên GitHub
git add .
git commit -m "feat: mo ta ngan gon phan viec hoan thanh"
git push -u origin <Ho-Ten-MSSV>
```
Sau khi push nhánh cá nhân, tạo **Pull Request** trên GitHub từ nhánh `<Ho-Ten-MSSV>` vào nhánh **`dev`** để nhóm trưởng kiểm tra và hợp nhất.
