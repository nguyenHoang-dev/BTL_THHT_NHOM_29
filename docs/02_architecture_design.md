# THIẾT KẾ KIẾN TRÚC TỔNG THỂ & PHÂN TÍCH PHỤ THUỘC (A vs B)
**Học phần:** Nhập môn Tích hợp Hệ thống  
**Chủ đề 10:** Đánh giá Tight Coupling và Loose Coupling trong thiết kế tích hợp  
**Người thiết kế:** Sinh viên 1 (Nhóm trưởng – Kiến trúc & Phiên bản A)

---

## 1. Tổng quan Bài toán Nghiệp vụ
Hệ thống đại học gồm hai phân hệ độc lập về mặt quản trị và cơ sở dữ liệu:
- **Academic Service (Hệ thống Học vụ - Port 5000):** Quản lý sinh viên, danh mục học phần và tiếp nhận yêu cầu đăng ký tín chỉ của sinh viên.
- **Finance Service (Hệ thống Tài chính - Port 5001):** Quản lý biểu phí (đơn giá tín chỉ theo từng học kỳ) và ghi nhận công nợ học phí tương ứng với số tín chỉ sinh viên đã đăng ký.

**Bài toán tích hợp:** Khi sinh viên đăng ký học phần thành công tại **Academic**, thông tin đăng ký cần được trao đổi sang **Finance** để khởi tạo khoản thu công nợ học phí. Dự án xây dựng song song hai phiên bản kiến trúc **Phiên bản A (Tight Coupling)** và **Phiên bản B (Loose Coupling)** trên cùng một bài toán để thực nghiệm đối chứng.

---

## 2. Sơ đồ Kiến trúc Tổng thể (Phiên bản A & Phiên bản B)

```mermaid
flowchart TB
    subgraph ClientLayer["Lớp Người dùng / Kiểm thử (SV3)"]
        User["Sinh viên / Web UI / Postman"]
    end

    subgraph AcademicDomain["Miền Học vụ (Academic Domain - Port 5000)"]
        AcadAPI["Academic Service API"]
        AcadDB[("SQLite: academic.db\n(SinhVien, HocPhan, DangKyHocPhan)")]
        VerAClient["Module Phiên bản A\n(Hardcode URL, Schema & Công thức tính phí)"]
        VerBPub["Module Phiên bản B Publisher\n(Canonical Event Producer)"]
        AcadAPI --> AcadDB
        AcadAPI -->|"Luồng A (Đồng bộ)"| VerAClient
        AcadAPI -->|"Luồng B (Bất đồng bộ)"| VerBPub
    end

    subgraph MiddlewareLayer["Lớp Trung gian Tích hợp - Phiên bản B (SV2)"]
        ConfigEnv[("Cấu hình ngoài (.env)\nBroker URL, Finance URL, Field Mapping")]
        MQ[["RabbitMQ Message Broker\nExchange: academic.events\nQueue: finance.tuition.queue (Durable)"]]
        Adapter["Integration Adapter / Translator\n(Ánh xạ Canonical -> Finance Schema)"]
        VerBPub -->|"1. Publish Canonical JSON\n(delivery_mode=2)"| MQ
        MQ -->|"2. Consume Message"| Adapter
        ConfigEnv -.->|"Đọc cấu hình động"| VerBPub
        ConfigEnv -.->|"Đọc địa chỉ & Mapping"| Adapter
    end

    subgraph FinanceDomain["Miền Tài chính (Finance Domain - Port 5001/5002)"]
        FinAPI["Finance Service API\nPOST /api/v1/create-fee"]
        PricingEngine["Bộ quy tắc tính học phí\n& Kiểm tra Idempotency"]
        FinDB[("SQLite: finance.db\n(CauHinhHocPhi, CongNoHocPhi)")]
        FinAPI --> PricingEngine --> FinDB
    end

    User -->|"Đăng ký học phần"| AcadAPI
    VerAClient ==>|"HTTP POST trực tiếp (Blocking)\nhttp://127.0.0.1:5001/api/v1/create-fee\n{ma_sv, so_tin, hoc_phi}"| FinAPI
    Adapter -->|"3. HTTP POST qua cấu hình .env\n{ma_giao_dich, ma_sv, so_tin/total_credits}"| FinAPI
```

---

## 3. Sơ đồ Luồng dữ liệu Tuần tự (Sequence Diagrams)

### 3.1. Luồng dữ liệu Phiên bản A – Thiết kế Phụ thuộc chặt (Tight Coupling)

```mermaid
sequenceDiagram
    autonumber
    actor SV as Sinh viên
    participant Acad as Academic Service (Port 5000)
    participant AcadDB as academic.db
    participant Fin as Finance Service (Port 5001)
    participant FinDB as finance.db

    SV->>Acad: POST /api/v1/version-a/register {ma_sv, ma_hoc_phan}
    activate Acad
    Note over Acad: [Business Coupling]<br/>Tự lấy đơn giá cứng 500.000đ * so_tin<br/>tính ra hoc_phi = 1.500.000đ
    Note over Acad: [Location & Data Coupling]<br/>Hardcode URL 127.0.0.1:5001/api/v1/create-fee<br/>Đóng gói JSON nội bộ {ma_sv, so_tin, hoc_phi}
    Acad->>Fin: HTTP POST /api/v1/create-fee (Đồng bộ - Chờ phản hồi)
    activate Fin
    Note over Acad,Fin: [Temporal Coupling]<br/>Nếu Finance trễ 10s -> Academic treo 10s<br/>Nếu Finance tắt -> Văng lỗi ConnectionError ngay
    Fin->>FinDB: INSERT INTO CongNoHocPhi
    FinDB-->>Fin: OK
    Fin-->>Acad: 201 Created {cong_no_id, tong_hoc_phi}
    deactivate Fin
    Acad->>AcadDB: INSERT INTO DangKyHocPhan (trang_thai='SYNCED')
    Acad-->>SV: 200 OK (Tổng thời gian = T_Academic + T_Finance)
    deactivate Acad
```

### 3.2. Luồng dữ liệu Phiên bản B – Thiết kế Phụ thuộc lỏng (Loose Coupling)

```mermaid
sequenceDiagram
    autonumber
    actor SV as Sinh viên
    participant Acad as Academic Service (Port 5000)
    participant AcadDB as academic.db
    participant MQ as RabbitMQ (Durable Queue)
    participant Adp as Integration Adapter (.env)
    participant Fin as Finance Service (Port 5001/5002)
    participant FinDB as finance.db

    SV->>Acad: POST /api/v1/version-b/register {ma_sv, ma_hoc_phan}
    activate Acad
    Acad->>AcadDB: INSERT INTO DangKyHocPhan (trang_thai='QUEUED')
    Note over Acad: Chỉ phát sự kiện gốc Canonical:<br/>{event_id, student_id, credits}<br/>Không tự tính học phí!
    Acad->>MQ: Publish event "course.registered" (persistent)
    MQ-->>Acad: Broker ACK (~vài ms)
    Acad-->>SV: 202 Accepted (Phản hồi tức thì cho sinh viên)
    deactivate Acad

    Note over MQ,Fin: Xử lý bất đồng bộ (Tách rời thời gian hoạt động)
    MQ->>Adp: Deliver Canonical Message
    activate Adp
    Note over Adp: Đọc .env lấy Finance URL & Field Mapping<br/>Ánh xạ student_id -> ma_sv,<br/>credits -> so_tin (hoặc total_credits)
    Adp->>Fin: HTTP POST /api/v1/create-fee {ma_giao_dich, ma_sv, so_tin}
    alt Finance đang hoạt động
        activate Fin
        Note over Fin: Kiểm tra Idempotency (ma_giao_dich)<br/>Tra cứu CauHinhHocPhi & tự tính học phí
        Fin->>FinDB: INSERT INTO CongNoHocPhi
        Fin-->>Adp: 201 Created
        deactivate Fin
        Adp->>MQ: basic_ack (Xóa tin khỏi hàng đợi)
    else Finance đang bảo trì / Offline
        Adp->>MQ: basic_nack / requeue=True (Giữ an toàn trong Queue chờ Finance bật lại)
    end
    deactivate Adp
```

---

## 4. Phân tích Đối chiếu 5 Chiều Phụ thuộc (Dimensions of Coupling)

| Chiều phụ thuộc | Thiết kế ở Phiên bản A (Tight Coupling) | Hệ lụy khi Bảo trì & Mở rộng ở Bản A | Cách tháo gỡ ở Phiên bản B (Loose Coupling) |
| :--- | :--- | :--- | :--- |
| **1. Giao diện (Interface Coupling)** | Academic gọi trực tiếp URI nội bộ `/api/v1/create-fee` và phụ thuộc chặt vào ngữ nghĩa REST của Finance. | Khi Finance tách/đổi đường dẫn API hoặc nâng cấp giao thức, phải sửa code Academic. | Academic chỉ giao tiếp với giao diện phát sự kiện trung lập; **Integration Adapter** che giấu API cụ thể của Finance. |
| **2. Cấu trúc dữ liệu (Data / Schema Coupling)** | Academic gửi payload theo đúng tên trường nội bộ của Finance (`ma_sv`, `so_tin`, `hoc_phi`). | Finance đổi `so_tin` thành `total_credits` làm Academic gãy luồng (`400 Bad Request`). | Áp dụng **Canonical Data Model** ổn định trên Broker; mọi biến động tên trường đích được hấp thụ tại tầng ánh xạ của Adapter. |
| **3. Vị trí dịch vụ (Location Coupling)** | Địa chỉ `http://127.0.0.1:5001` bị gắn cứng (hardcode) trong mã nguồn `version_a_client.py`. | Đổi IP/Port sang máy chủ mới hoặc đổi cổng sang `5002` buộc phải sửa code và redeploy Academic. | Tách hoàn toàn địa chỉ kết nối ra cấu hình ngoài (`.env`); Academic chỉ biết địa chỉ Broker qua cấu hình. |
| **4. Thời điểm hoạt động (Temporal Coupling)** | Gọi HTTP đồng bộ (`Blocking I/O`). Cả Academic và Finance bắt buộc cùng online tại thời điểm đăng ký. | Finance chậm 10s kéo Academic treo 10s; Finance bảo trì lúc cao điểm đăng ký tín chỉ khiến toàn trường không đăng ký được môn. | Giao tiếp bất đồng bộ qua **Durable Queue** của RabbitMQ; Academic vẫn tiếp nhận đăng ký ngay cả khi Finance tắt. |
| **5. Quy tắc nghiệp vụ (Business Logic Coupling)** | Academic tự nhúng đơn giá `500.000đ/tín chỉ` và nhân tổng tiền học phí thay cho Finance (vi phạm **High Cohesion**). | Khi phòng Tài chính đổi biểu phí lên `600.000đ/tín chỉ` hoặc áp dụng miễn giảm, phải sửa code của hệ thống Học vụ, gây sai lệch dữ liệu công nợ. | Academic chỉ công bố dữ liệu sự kiện gốc (`credits = 3`); toàn bộ quy tắc tính phí nằm gọn trong Finance Service (**High Cohesion**). |

---

## 5. Phản biện Kiến trúc: "Không kết luận HTTP luôn chặt và Message Queue luôn lỏng"

1. **HTTP vẫn có thể đạt Loose Coupling (ở nhiều chiều) khi:**
   - Đặt sau **API Gateway / Service Discovery / Cấu hình ngoài** $\rightarrow$ Gỡ bỏ *Location Coupling*.
   - Thiết kế **API Versioning (`/v1`, `/v2`) + Hợp đồng OpenAPI chuẩn hóa, cho phép bỏ qua trường lạ (Tolerant Reader)** và chỉ truyền dữ liệu gốc nghiệp vụ $\rightarrow$ Giảm *Interface, Data & Business Coupling*.
   - Áp dụng mô hình **Asynchronous HTTP (`202 Accepted` + Webhook/Callback hoặc Polling trạng thái + Outbox Retry)** $\rightarrow$ Giảm *Temporal Coupling*.
2. **Message Queue vẫn rơi vào Tight Coupling khi:**
   - Producer hardcode địa chỉ IP của Broker trong code $\rightarrow$ Vẫn bị *Location Coupling* với Broker.
   - Producer đóng gói thẳng JSON nội bộ của Consumer (`so_tin`, `hoc_phi` tự nhân sẵn) đẩy vào Queue mà không có Canonical Contract hay Adapter $\rightarrow$ Dù giải quyết được *Temporal Coupling*, hệ thống **vẫn phụ thuộc chặt về Cấu trúc dữ liệu (Data Coupling) và Quy tắc nghiệp vụ (Business Coupling)**: khi Finance đổi tên trường hoặc đổi cách tính học phí, Producer vẫn bị lỗi hoặc tính sai tiền!
3. **Đánh đổi (Trade-offs) của Phiên bản B:**
   - **Tăng độ phức tạp hạ tầng & vận hành:** Phải triển khai, giám sát thêm RabbitMQ và tiến trình Integration Adapter, quản lý Dead-Letter Queue (DLQ) khi tin nhắn lỗi lặp lại, và gắn `correlation_id` để truy vết xuyên dịch vụ (Distributed Tracing).
   - **Tính nhất quán cuối cùng (Eventual Consistency):** Ngay sau khi sinh viên nhận thông báo đăng ký môn thành công (`202 Accepted`), công nợ bên Finance có thể chưa xuất hiện tức thì (độ trễ vài chục ms đến vài phút nếu Finance đang bảo trì). Do đó, Finance bắt buộc phải cài đặt cơ chế **Lũy đẳng (Idempotency)** dựa trên `ma_giao_dich` (`event_id`) để đảm bảo theo mô hình *At-least-once delivery* không bị cộng đúp học phí của sinh viên.
