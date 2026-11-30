# BÁO CÁO KỸ THUẬT: ĐẶC TẢ HỢP ĐỒNG THÔNG ĐIỆP CHUẨN (CANONICAL DATA MODEL) & PHÂN TÍCH ĐÁNH ĐỔI KIẾN TRÚC (TRADE-OFFS) CỦA PHIÊN BẢN B

**Học phần:** Nhập môn Tích hợp Hệ thống – Chủ đề 10  
**Thành viên thực hiện:** Sinh viên 2 (Kỹ sư Tích hợp Middleware & Phiên bản B)  
**Tài liệu tham chiếu:** `middleware_adapter/canonical_contract.json`, `middleware_adapter/README_SV2.md`

---

## 1. ĐẶC TẢ HỢP ĐỒNG THÔNG ĐIỆP CHUẨN (CANONICAL DATA MODEL)

### 1.1. Bối cảnh và Động lực Thiết kế
Trong các hệ thống tích hợp ứng dụng doanh nghiệp (Enterprise Application Integration - EAI), sự phụ thuộc chặt về định dạng dữ liệu (**Data Format / Schema Coupling**) là một trong những nguyên nhân hàng đầu dẫn đến sự "gãy đổ" dây chuyền khi một trong các dịch vụ nâng cấp phiên bản.

Ở **Phiên bản A (Tight Coupling)**:
- Academic Service phải trực tiếp biết và sử dụng cấu trúc nội bộ của Finance Service (`{"ma_sv": "...", "so_tin": 3, "hoc_phi": 1500000}`).
- Khi Finance Service đổi tên trường `so_tin` thành `total_credits` (Kịch bản 2) hoặc thay đổi công thức tính phí, Academic Service bắt buộc phải sửa đổi mã nguồn, kiểm thử lại và triển khai lại (Re-deploy).

Để triệt tiêu sự phụ thuộc này, **Phiên bản B (Loose Coupling)** áp dụng mẫu thiết kế kiến trúc chuẩn **Canonical Data Model (Enterprise Integration Patterns - EIP)**. Thay vì bắt hệ thống phát (Academic) nói "ngôn ngữ riêng" của hệ thống nhận (Finance), cả hai thống nhất giao tiếp thông qua một định dạng thông điệp trung lập, chuẩn hóa cấp doanh nghiệp: `CourseRegisteredCanonicalEvent`.

---

### 1.2. Đặc tả Chi tiết các Trường Dữ liệu trong Canonical Contract

Cấu trúc JSON Schema chuẩn được lưu trữ tại `middleware_adapter/canonical_contract.json` và được hiện thực hóa trong hàm `build_canonical_course_registered_event(...)`:

```json
{
  "event_id": "evt-7f8e3d2a-1b4c-4e5f-9a8b-0c1d2e3f4a5b",
  "event_type": "course.registered",
  "schema_version": "1.0",
  "timestamp": "2026-11-30T21:40:00.123456+07:00",
  "correlation_id": "evt-7f8e3d2a-1b4c-4e5f-9a8b-0c1d2e3f4a5b",
  "data": {
    "student_id": "B24DCCC232",
    "course_code": "INT1434",
    "semester": "2026-1",
    "credits": 3
  }
}
```

#### Phân tích ý nghĩa và vai trò của từng thuộc tính:

| Tên trường | Kiểu dữ liệu | Bắt buộc | Vai trò kỹ thuật & Ý nghĩa tích hợp |
| :--- | :--- | :---: | :--- |
| `event_id` | `string (UUID)` | **Có** | **Khóa định danh toàn cục duy nhất** của thông điệp sự kiện. Trường này đóng vai trò then chốt làm `ma_giao_dich` (Idempotency Key) tại Finance Service nhằm đảm bảo tính lũy đẳng (chống cộng trùng học phí khi tin nhắn bị gửi lại do mạng chập chờn). |
| `event_type` | `string` | **Có** | Định danh loại sự kiện nghiệp vụ (`course.registered`). Giúp Message Broker và các Consumer phân loại, định tuyến (Routing) thông điệp tới các hàng đợi xử lý chuyên biệt mà không cần phân tích sâu vào thân payload. |
| `schema_version` | `string` | **Có** | Quản lý phiên bản hợp đồng (Contract Versioning, ví dụ `1.0`, `1.1`, `2.0`). Hỗ trợ chiến lược tiến hóa schema tương thích ngược (*Backward/Forward Compatibility*), áp dụng nguyên lý *Tolerant Reader pattern*. |
| `timestamp` | `string (ISO 8601)` | **Có** | Dấu thời gian chính xác tại thời điểm sự kiện nghiệp vụ phát sinh tại hệ thống nguồn (múi giờ chuẩn VN `+07:00`). Phục vụ đối soát thứ tự phát sinh sự kiện và giải quyết tranh chấp dữ liệu khi xử lý bất đồng bộ. |
| `correlation_id` | `string (UUID)` | **Có** | **Mã truy vết xuyên dịch vụ (Distributed Tracing ID)**. Được truyền xuyên suốt qua HTTP Header, AMQP Properties và ghi vào Log của Academic $\rightarrow$ RabbitMQ $\rightarrow$ Adapter $\rightarrow$ Finance, cho phép kỹ sư vận hành xâu chuỗi toàn bộ vòng đời của một giao dịch phân tán. |
| `data` | `object` | **Có** | **Phần thân chứa dữ liệu nghiệp vụ gốc (Payload Domain Data)**. Chỉ chứa các sự kiện khách quan đã xảy ra tại Academic. |
| `data.student_id` | `string` | **Có** | Mã sinh viên đăng ký (chuẩn hóa tên trường tiếng Anh doanh nghiệp `student_id` thay vì tên trường nội bộ tiếng Việt `ma_sv`). |
| `data.course_code` | `string` | **Có** | Mã học phần được đăng ký (ví dụ `INT1434`). |
| `data.semester` | `string` | **Có** | Học kỳ phát sinh giao dịch (ví dụ `2026-1`). |
| `data.credits` | `integer` | **Có** | **Số tín chỉ thực tế của học phần.** Điểm cốt lõi: Academic **chỉ phát số tín chỉ** mà **tuyệt đối không phát trường `hoc_phi`**, trả quyền tự quyết quy tắc tính tiền cho Finance Service (Gỡ bỏ *Business Logic Coupling*). |

---

### 1.3. Khả năng Mở rộng Quy mô Tích hợp Doanh nghiệp (Extensibility Analysis)

Giả sử trong tương lai gần, nhà trường triển khai thêm 3 hệ thống mới cũng cần lắng nghe thông tin sinh viên đăng ký học phần:
1. **LMS Service (Hệ thống Học tập Trực tuyến Moodle/Canvas):** Cần tự động thêm sinh viên vào lớp học trực tuyến.
2. **Library Service (Thư viện Số):** Cần cấp quyền truy cập giáo trình số và danh mục sách tham khảo của môn học.
3. **Access Control / Dormitory Service (Ký túc xá / Thẻ sinh viên):** Cần ghi nhận thời khóa biểu để quản lý ra vào phòng thực hành.

#### Sự khác biệt giữa hai mô hình khi mở rộng hệ thống:

```mermaid
flowchart TD
    subgraph Tight["Mô hình Điểm - Nối - Điểm (Point-to-Point Coupling)"]
        Ac1["Academic Service"] -->|HTTP POST| Fi1["Finance Service"]
        Ac1 -->|HTTP POST| Lms1["LMS Service"]
        Ac1 -->|HTTP POST| Lib1["Library Service"]
        Ac1 -->|HTTP POST| Acc1["Access Control"]
        note1["Academic phải quản lý 4 địa chỉ IP/Port,<br/>4 định dạng JSON riêng biệt,<br/>độ trễ cộng dồn 4 lần!"]
    end

    subgraph Loose["Mô hình Canonical Event + Publish/Subscribe Broker"]
        Ac2["Academic Service"] -->|"1. Publish Canonical Event duy nhất"| Ex2[["Exchange: academic.events\n(RabbitMQ)"]]
        Ex2 -->|Queue 1| Ad2["Finance Adapter"] --> Fi2["Finance Service"]
        Ex2 -->|Queue 2| Lms2["LMS Worker / Consumer"]
        Ex2 -->|Queue 3| Lib2["Library Worker / Consumer"]
        Ex2 -->|Queue 4| Acc2["Access Control Consumer"]
        note2["Academic hoàn toàn không sửa đổi mã nguồn.<br/>Mỗi phân hệ tự viết Adapter nhận Schema riêng!"]
    end
```

- **Nếu dùng mô hình Tight Coupling (Bản A):**
  - Academic Service trở thành một điểm nghẽn chịu tải khổng lồ (Hub bottleneck).
  - Độ phức tạp kết nối tăng theo quy luật $O(N^2)$ (Combinatorial Explosion). Khi có thêm hệ thống mới, lập trình viên Academic phải mở code ra viết thêm lời gọi HTTP, gắn thêm URL và mapping JSON mới.
  - Nếu Library Service bị nghẽn mạng 5 giây, sinh viên bấm đăng ký học phần trên Web sẽ bị xoay tròn 5 giây dù Finance và Academic vẫn đang chạy bình thường!
- **Khi dùng Canonical Event + RabbitMQ (Bản B):**
  - Academic Service chỉ đóng gói 1 sự kiện chuẩn duy nhất và đẩy vào RabbitMQ trong `< 5ms`.
  - Nhờ cơ chế **Fanout/Topic Exchange** của RabbitMQ, việc thêm bao nhiêu hệ thống mới phía sau chỉ đơn giản là tạo thêm một Queue mới bind vào Exchange với cùng routing key `course.registered`.
  - **Academic Service được bảo vệ 100% không bị thay đổi mã nguồn**, đạt mức độ Loose Coupling tối đa về mặt tổ chức và vận hành (Organizational Decoupling).

---

## 2. PHÂN TÍCH ĐÁNH ĐỔI KIẾN TRÚC (TRADE-OFF ANALYSIS)

Không có một mẫu kiến trúc nào là hoàn hảo tuyệt đối trong mọi tình huống (*No Silver Bullet*). Mặc dù Phiên bản B giải quyết triệt để 5 chiều phụ thuộc và mang lại năng lực chịu lỗi vượt trội, nó đòi hỏi sự đánh đổi kỹ thuật ở ba khía cạnh quan trọng:

---

### 2.1. Đánh đổi 1: Độ phức tạp Hạ tầng & Chi phí Vận hành (Operational Complexity)

| Tiêu chí so sánh | Phiên bản A (Tight Coupling) | Phiên bản B (Loose Coupling) |
| :--- | :--- | :--- |
| **Số lượng thành phần tiến trình** | **2 tiến trình:** Academic (`:5000`) và Finance (`:5001`). | **4 thành phần:** Academic, Finance, RabbitMQ Broker (`:5672`/`:15672`), và tiến trình Integration Adapter. |
| **Cài đặt & Triển khai ban đầu** | Đơn giản, chỉ cần chạy script Python là hoạt động. | Phức tạp hơn: Yêu cầu hạ tầng Docker, container orchestration, phân quyền user/vhost trên Broker, cấu hình biến môi trường `.env`. |
| **Giám sát hệ thống (Monitoring)** | Chỉ giám sát trạng thái UP/DOWN của hai web server. | Phải giám sát thêm: Tỷ lệ đầy của RAM Broker, số lượng tin nhắn Unacked/Ready trong Queue, độ trễ tiêu thụ (Consumer Lag), tốc độ Publish/Ack rate. |
| **Xử lý thông điệp độc (Poison Messages)** | Lỗi trả ngay mã 400/500 về client. | Phải thiết lập cơ chế **Dead-Letter Queue (DLQ)** hoặc giới hạn số lần thử lại (Max Retry Count). Nếu thông điệp bị lỗi schema cố định mà Consumer liên tục `basic_nack(requeue=True)` mà không có backoff/DLQ, hàng đợi sẽ rơi vào vòng lặp vô tận (Infinite Requeue Loop) làm tiêu tốn CPU. |

---

### 2.2. Đánh đổi 2: Tính Nhất quán Cuối cùng (Eventual Consistency) & Nhu cầu Lũy đẳng (Idempotency)

#### A. Tính Nhất quán Cuối cùng (Eventual Consistency):
- **Ở Phiên bản A (Strong / Immediate Consistency):**
  - Giao dịch thực hiện đồng bộ trong một luồng HTTP duy nhất.
  - Ngay thời khắc sinh viên nhìn thấy màn hình báo thành công (`201 Created`), công nợ học phí $1.500.000$đ chắc chắn đã được ghi nhận vào `finance.db`.
- **Ở Phiên bản B (Eventual Consistency):**
  - Sinh viên nhận phản hồi `202 Accepted` (Hệ thống đã tiếp nhận yêu cầu, đang xử lý ngầm).
  - Tồn tại một khoảng "cửa sổ trễ" ($\Delta t$) giữa lúc Academic xác nhận đăng ký và lúc Adapter đồng bộ xong sang Finance:
    - Trong điều kiện bình thường: $\Delta t \approx 10 - 50 \text{ ms}$ (người dùng hầu như không nhận ra).
    - Trong điều kiện Finance bảo trì/tắt (Kịch bản 4): $\Delta t$ có thể kéo dài hàng phút hoặc hàng giờ. Trong khoảng thời gian này, sinh viên vào tra cứu số dư học phí sẽ thấy chưa có khoản nợ.
  - **Hệ quả thiết kế:** Giao diện người dùng (UI) cần hiển thị trạng thái `ĐANG CHỜ ĐỒNG BỘ (QUEUED)` thay vì khẳng định đã hoàn tất tài chính.

#### B. Nguy cơ trùng lặp thông điệp và Yêu cầu Bắt buộc về Tính Lũy đẳng (Idempotency):
- Trong hệ thống phân tán, cơ chế giao vận của RabbitMQ là **At-least-once delivery (Chuyển phát ít nhất một lần)**.
- Khi Adapter gọi HTTP sang Finance thành công và Finance đã ghi công nợ vào CSDL, nhưng đường truyền mạng bất ngờ bị rớt trước khi gói tin ACK từ Adapter gửi về tới RabbitMQ:
  - Broker sẽ nhận định Adapter bị ngắt kết nối đột ngột và đẩy lại thông điệp đó cho Consumer tiếp theo!
- **Giải pháp bảo đảm tính toàn vẹn:**
  - `event_id` (UUID) được phát sinh một lần duy nhất tại Academic và được truyền sang Finance làm `ma_giao_dich`.
  - Bảng `CongNoHocPhi` trong Finance thiết lập ràng buộc duy nhất `UNIQUE(ma_giao_dich)`.
  - Khi nhận thông điệp lặp lại, Finance phát hiện giao dịch đã tồn tại, lập tức trả về `200 OK` kèm cờ `"idempotent_replay": True` mà **không cộng dồn thêm tiền học phí lần thứ hai**.

---

### 2.3. Đánh đổi 3: Khó khăn trong Truy vết Lỗi Phân tán (Distributed Tracing)

- **Ở Phiên bản A:** Lời gọi hàm đi theo ngăn xếp tập trung (Single Call Stack). Nếu Finance lỗi, mã lỗi HTTP và Exception Stack Trace được trả thẳng về cho Academic, lập trình viên có thể đọc được ngay nguyên nhân lỗi tại một nơi duy nhất.
- **Ở Phiên bản B:** Luồng thực thi bị cắt đứt thành nhiều phân đoạn bất đồng bộ độc lập:
  $$\text{Academic Service} \xrightarrow{\text{AMQP}} \text{RabbitMQ Exchange} \xrightarrow{\text{Queue}} \text{Adapter Service} \xrightarrow{\text{HTTP}} \text{Finance Service}$$
  - Nếu một sinh viên thông báo "Em đã đăng ký môn nhưng 3 ngày sau vẫn chưa có học phí", lỗi có thể nằm ở:
    1. Academic chưa phát tin (chưa vào RabbitMQ);
    2. Tin nằm kẹt trong Queue chưa ai tiêu thụ;
    3. Adapter bị crash hoặc cấu hình sai URL/Port;
    4. Finance từ chối vì lỗi định dạng Schema.
  - **Giải pháp bắt buộc:** Bắt buộc phải triển khai cơ chế **Distributed Tracing** với `correlation_id` xuyên suốt. Mọi bản ghi log của Academic, Adapter và Finance đều phải in kèm `correlation_id` để kỹ sư vận hành dùng các công cụ như ELK Stack / Grafana Loki / Jaeger truy vết chính xác thông điệp đang dừng ở mắt xích nào.

---

## 3. CÂU HỎI TRỌNG TÂM PHỤC VỤ VẤN ĐÁP CÁ NHÂN (15% ĐIỂM)

### Câu hỏi 1: *"Nếu hệ thống dùng RabbitMQ nhưng Academic vẫn tự tính `hoc_phi` và gửi JSON nội bộ `so_tin` trực tiếp qua Broker không qua Adapter thì hệ thống đã đạt Loose Coupling chưa?"*
> **Trả lời:** **Chưa!** Khi đó hệ thống mới chỉ gỡ được một chiều duy nhất là **Temporal Coupling (Phụ thuộc thời gian)** nhờ tính năng hàng đợi đệm. Hệ thống vẫn mắc kẹt nghiêm trọng ở 3 chiều phụ thuộc còn lại:
> 1. **Data Format / Schema Coupling:** Khi Finance đổi tên trường thành `total_credits`, Academic vẫn bắt buộc phải sửa code.
> 2. **Business Logic Coupling:** Academic vẫn tự nhân giá $500.000$đ, vi phạm nguyên lý đơn trách nhiệm (*Single Responsibility Principle*). Khi Finance đổi biểu phí sang $650.000$đ, số tiền trên tin nhắn bị sai lệch hoàn toàn.
> 3. **Interface Coupling:** Consumer bị gắn chặt vào cấu trúc của Producer.
> $\rightarrow$ Kết luận: Sử dụng Message Queue chỉ là điều kiện cần; việc xây dựng Hợp đồng thông điệp chuẩn (Canonical Model), Integration Adapter và phân định ranh giới nghiệp vụ (High Cohesion) mới là điều kiện đủ để đạt Loose Coupling thực thụ!

### Câu hỏi 2: *"Tại sao trong hàm `publish_course_registered_event`, Producer lại chủ động khai báo Exchange và Queue (`queue_declare(durable=True)` và `queue_bind(...)`) mà không để riêng Consumer làm việc này?"*
> **Trả lời:** Đây là mẫu thiết kế đảm bảo an toàn dữ liệu (**Producer Topology Declaration**). Trong RabbitMQ, nếu Producer gửi tin nhắn vào một Exchange mà tại thời điểm đó Consumer chưa từng được bật lên và Queue chưa tồn tại, Broker sẽ âm thầm hủy bỏ (drop) tin nhắn đó! Bằng cách để Publisher tự khai báo và bind Queue bền vững ngay từ lần gửi đầu tiên, kể cả khi Adapter đang tắt hoàn toàn, toàn bộ tin nhắn đăng ký vẫn được lưu giữ chắc chắn trên đĩa cứng của hàng đợi để xử lý sau.

---
*Tài liệu được biên soạn phục vụ tổng hợp vào Báo cáo Word của nhóm và trình bày bảo vệ trước Hội đồng chấm thi.*
