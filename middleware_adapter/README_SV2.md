# HƯỚNG DẪN NHIỆM VỤ & BÀN GIAO KỸ THUẬT CHO SINH VIÊN 2
**Vai trò:** Kỹ sư Tích hợp – Middleware (RabbitMQ), Integration Adapter & Phiên bản B (Loose Coupling)  
**Học phần:** Nhập môn Tích hợp Hệ thống – Chủ đề 10

---

## 1. Tổng quan Vai trò và Mục tiêu của Sinh viên 2

Trong nhóm 3 thành viên, **Sinh viên 2** chịu trách nhiệm xây dựng toàn bộ **Phiên bản B (Loose Coupling)** chạy song song với Phiên bản A (do Sinh viên 1 đã hoàn thiện) trên cùng hai dịch vụ lõi `Academic Service` và `Finance Service`.

Mục tiêu kỹ thuật cốt lõi của bạn là **tháo gỡ có chủ đích cả 5 chiều phụ thuộc** mà Phiên bản A đang mắc phải:
1. **Gỡ Location Coupling:** Không gắn cứng bất kỳ địa chỉ IP/Port nào trong code; đọc toàn bộ cấu hình kết nối RabbitMQ và URL của Finance từ tệp `.env`.
2. **Gỡ Temporal Coupling:** Sử dụng **RabbitMQ** với hàng đợi bền vững (`durable=True`) và thông điệp lưu đĩa (`delivery_mode=2`) để khi Finance bị trễ 10s hoặc tắt hẳn, Academic vẫn tiếp nhận đăng ký bình thường trong vài mili-giây và không mất dữ liệu.
3. **Gỡ Interface & Data Format Coupling:** Thiết lập **Hợp đồng thông điệp chuẩn (Canonical Data Model)** trên Broker và xây dựng lớp **Integration Adapter** làm nhiệm vụ ánh xạ (mapping) từ chuẩn chung sang định dạng riêng mà Finance yêu cầu (`so_tin` hoặc `total_credits`).
4. **Gỡ Business Logic Coupling:** Academic chỉ phát sự kiện gốc chứa số tín chỉ (`credits`); Adapter **không tính học phí** mà để Finance Service tự tra cứu đơn giá chuẩn và tính tổng công nợ.

---

## 2. Những Phần Sinh viên 1 (Nhóm trưởng) Đã Chuẩn bị Sẵn cho Bạn

Để bạn không phải sửa vào mã nguồn lõi của hai dịch vụ và tránh xung đột Git, **Sinh viên 1** đã thiết kế sẵn toàn bộ điểm nối:

| Thành phần có sẵn | Đường dẫn tệp | Hỗ trợ đã tích hợp sẵn cho Phiên bản B |
| :--- | :--- | :--- |
| **API Đăng ký Bản B tại Academic** | `services/academic_service/app.py` | Endpoint `POST /api/v1/version-b/register` đã nhận request, sinh `event_id` (UUID), đóng gói Canonical JSON, gọi hàm `publish_course_registered_event(...)`, lưu trạng thái `QUEUED` vào `academic.db` và trả mã `202 Accepted`. |
| **Điểm chờ Publisher** | `services/academic_service/version_b_publisher.py` | Đã viết sẵn hàm `build_canonical_course_registered_event(...)`. Bạn chỉ cần cài đặt thân hàm `publish_course_registered_event(canonical_event)`. |
| **API Tạo công nợ tại Finance** | `services/finance_service/app.py` | Endpoint `POST /api/v1/create-fee` đã hỗ trợ sẵn:<br/>• **Idempotency:** Nếu truyền `ma_giao_dich` (lấy từ `event_id`), Finance tự chống cộng trùng học phí khi tin nhắn bị gửi lặp (`200 OK`, `idempotent_replay=True`).<br/>• **Tự tính học phí:** Khi payload **không có trường `hoc_phi`**, Finance tự tra bảng `CauHinhHocPhi` để nhân đơn giá chuẩn! |
| **Mẫu biến môi trường** | `middleware_adapter/.env.example` | Đã định nghĩa sẵn tên biến cho RabbitMQ, `FINANCE_TARGET_URL` và `FINANCE_CREDITS_FIELD_NAME`. |
| **JSON Schema chuẩn** | `middleware_adapter/canonical_contract.json` | Khung hợp đồng thông điệp chuẩn đã thống nhất ở Giai đoạn 1. |
| **Khung Adapter** | `middleware_adapter/adapter_skeleton.py` | Đã có hàm mẫu `map_canonical_to_finance_payload(...)` để bạn phát triển thành worker hoàn chỉnh. |

---

## 3. Chi tiết 5 Nhiệm vụ Cần Làm của Sinh viên 2 (Từ A → Z)

### Nhiệm vụ 1: Cài đặt & Cấu hình Hạ tầng RabbitMQ + Biến môi trường (`.env`)
1. **Thêm thư viện RabbitMQ cho Python:**
   - Bỏ dấu `#` ở dòng `pika>=1.3.2` trong tệp `requirements.txt` ở thư mục gốc và chạy:
     ```powershell
     .\.venv\Scripts\python.exe -m pip install -r requirements.txt
     ```
2. **Tạo tệp khởi chạy RabbitMQ (`middleware_adapter/docker-compose.yml`):**
   - Khuyến nghị dùng image `rabbitmq:3-management` để có giao diện quản trị Web tại `http://127.0.0.1:15672` (tài khoản `guest` / `guest`). Giao diện này rất quan trọng để chụp ảnh minh chứng tin nhắn nằm chờ trong hàng đợi khi tắt Finance ở Kịch bản 4!
   - Mở 2 cổng: `5672:5672` (AMQP) và `15672:15672` (Management UI), gắn volume lưu dữ liệu bền vững.
3. **Thiết lập tệp `.env`:**
   - Sao chép `middleware_adapter/.env.example` thành tệp `.env` đặt ở thư mục gốc dự án (`BTL_THHT/.env`).
   - Kiểm tra các tham số:
     - `RABBITMQ_HOST=127.0.0.1`, `RABBITMQ_PORT=5672`
     - `RABBITMQ_EXCHANGE=academic.events`
     - `RABBITMQ_ROUTING_KEY=course.registered`
     - `RABBITMQ_QUEUE=finance.tuition.queue`
     - `FINANCE_TARGET_URL=http://127.0.0.1:5001/api/v1/create-fee`
     - `FINANCE_CREDITS_FIELD_NAME=so_tin`

---

### Nhiệm vụ 2: Hoàn thiện RabbitMQ Producer trong `services/academic_service/version_b_publisher.py`
Mở tệp `services/academic_service/version_b_publisher.py` và cài đặt hàm `publish_course_registered_event(canonical_event: dict[str, Any]) -> dict[str, Any]`:

- **Yêu cầu kỹ thuật bắt buộc:**
  1. Đọc toàn bộ thông tin kết nối (`RABBITMQ_HOST`, `RABBITMQ_PORT`, `RABBITMQ_USER`, `RABBITMQ_PASS`, `RABBITMQ_EXCHANGE`, `RABBITMQ_ROUTING_KEY`, `RABBITMQ_QUEUE`) từ `os.getenv(...)` (dùng `dotenv.load_dotenv()`). **Tuyệt đối không hardcode địa chỉ IP/Port!**
  2. Khai báo Exchange bền vững (`channel.exchange_declare(exchange=..., exchange_type='direct', durable=True)`), khai báo Queue bền vững (`channel.queue_declare(queue=..., durable=True)`) và bind Queue vào Exchange với `routing_key` ngay trong Producer để kể cả khi Adapter chưa bật, tin nhắn đẩy lên vẫn được lưu giữ ngay trong Queue mà không bị rơi!
  3. Xuất bản thông điệp JSON với thuộc tính bền vững đĩa:
     ```python
     properties = pika.BasicProperties(
         delivery_mode=2,  # Bắt buộc: Persistent message (lưu xuống đĩa)
         content_type="application/json",
         message_id=canonical_event["event_id"],
         correlation_id=canonical_event["correlation_id"],
     )
     ```
  4. Đóng kết nối gọn gàng và trả về dictionary thông tin xác nhận, ví dụ:
     ```python
     return {
         "broker": f"{host}:{port}",
         "exchange": exchange_name,
         "queue": queue_name,
         "routing_key": routing_key,
         "persistent": True,
     }
     ```

---

### Nhiệm vụ 3: Xây dựng Dịch vụ `Integration Adapter` (`middleware_adapter/adapter_service.py`)
Từ khung gợi ý trong `middleware_adapter/adapter_skeleton.py`, hãy viết tiến trình worker `middleware_adapter/adapter_service.py` chạy nền độc lập thực hiện 3 vai trò: **Consumer + Data Translator + HTTP Caller**:

1. **Tiêu thụ tin nhắn an toàn (Manual ACK):**
   - Kết nối tới RabbitMQ, khai báo cùng Exchange/Queue `durable=True` và đặt `channel.basic_qos(prefetch_count=1)`.
   - Đăng ký `basic_consume(..., auto_ack=False)` (chỉ gửi `ACK` sau khi Finance đã ghi công nợ thành công!).
2. **Đọc cấu hình động & Ánh xạ hợp đồng dữ liệu (Translator):**
   - Trong mỗi lần xử lý message, gọi `load_dotenv(override=True)` để nếu quản trị viên vừa cập nhật `.env` (đổi cổng `5001 -> 5002` ở Kịch bản 1 hoặc đổi `FINANCE_CREDITS_FIELD_NAME=total_credits` ở Kịch bản 2), Adapter áp dụng được ngay lập tức hoặc chỉ cần khởi động lại nhẹ Adapter mà **không bao giờ phải đụng tới Academic Service**.
   - Kiểm tra hợp lệ gói tin theo chuẩn Canonical (`event_id`, `data.student_id`, `data.credits`...).
   - Chuyển đổi sang payload đích của Finance:
     ```json
     {
       "ma_giao_dich": "<lấy từ canonical_event.event_id>",
       "ma_sv": "<lấy từ data.student_id>",
       "ma_hoc_phan": "<lấy từ data.course_code>",
       "hoc_ky": "<lấy từ data.semester>",
       "<giá trị của FINANCE_CREDITS_FIELD_NAME>": 3,
       "nguon_tao": "VERSION_B_ADAPTER"
     }
     ```
     *(Lưu ý quan trọng: Không gửi trường `hoc_phi` để Finance tự nhân đơn giá!)*
3. **Cơ chế xử lý lỗi & Chịu lỗi (Fault Tolerance cho Kịch bản 3 & 4):**
   - Gọi `requests.post(finance_target_url, json=finance_payload, timeout=20.0)`:
     - **Khi nhận HTTP `200` hoặc `201`:** Ghi log thành công kèm `correlation_id` và gọi `ch.basic_ack(delivery_tag=method.delivery_tag)`.
     - **Khi Finance đang tắt / đổi cổng chưa cấu hình / lỗi `ConnectionError`, `Timeout`, hoặc HTTP `503`:** Ghi log cảnh báo *"Finance tạm thời không khả dụng, giữ thông điệp lại trong hàng đợi..."*, nghỉ ngắn `time.sleep(3)` để tránh vòng lặp quá nhanh rồi gọi `ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)`. Nhờ vậy ngay khi bật lại Finance Service (Kịch bản 4), toàn bộ công nợ sẽ tự động được đồng bộ đầy đủ!
     - **Khi nhận lỗi HTTP `400 Bad Request` (lỗi lệch cấu trúc Schema ở Kịch bản 2 trước khi sửa cấu hình mapping):** Ghi log chi tiết trường bị thiếu (`expected_field`), có thể giữ `requeue=True` (kèm delay) để sau khi sửa `FINANCE_CREDITS_FIELD_NAME=total_credits` trong `.env` tin nhắn được xử lý thành công luôn, hoặc cấu hình thêm Dead-Letter Queue (`finance.tuition.dlq`) để ăn điểm tối đa khi vấn đáp!

---

### Nhiệm vụ 4: Viết Tài liệu Đặc tả Canonical Data Model & Phân tích Đánh đổi (Trade-offs)
Tạo tệp tài liệu `docs/04_canonical_and_tradeoffs_sv2.md` (khoảng 2–3 trang để ghép vào Báo cáo Word tổng hợp của nhóm) gồm 2 nội dung:
1. **Đặc tả Hợp đồng Thông điệp Chuẩn (Canonical Data Model):**
   - Giải thích ý nghĩa từng trường trong `canonical_contract.json` (`event_id`, `event_type`, `schema_version`, `timestamp`, `correlation_id`, `data`).
   - Giải thích tại sao khi có thêm hệ thống thứ 3, thứ 4 (ví dụ: Thư viện, Hệ thống LMS) cùng cần biết sự kiện sinh viên đăng ký học phần, mô hình Canonical Event + Exchange giúp mở rộng mà không phải sửa Academic.
2. **Phân tích Đánh đổi Kiến trúc (Trade-offs) của Phiên bản B** *(Yêu cầu bắt buộc ở Mục 3 Đề bài)*:
   - **Độ phức tạp hạ tầng & vận hành:** Phát sinh RabbitMQ và tiến trình Adapter, chi phí giám sát hàng đợi, cấu hình retry/Dead-Letter Queue.
   - **Tính nhất quán cuối cùng (Eventual Consistency):** Độ trễ giữa lúc sinh viên nhận `202 Accepted` tại Academic và lúc công nợ xuất hiện bên Finance; tại sao cơ chế *At-least-once delivery* bắt buộc phải đi kèm **Idempotency (`ma_giao_dich`)**.
   - **Truy vết lỗi phân tán (Distributed Tracing):** Vai trò của `correlation_id` xuyên suốt log từ Academic $\rightarrow$ RabbitMQ $\rightarrow$ Adapter $\rightarrow$ Finance.

---

### Nhiệm vụ 5: Tự Kiểm tra (Self-Test Checklist) đủ 4 Kịch bản trước khi bàn giao cho SV3

Trước khi chuyển sang Giai đoạn 3 cho Sinh viên 3 kiểm thử chéo, bạn hãy mở 4 cửa sổ Terminal (RabbitMQ, Finance `:5001`, Academic `:5000`, Adapter) và kiểm tra:
- [ ] **Luồng chuẩn Bản B:** Gọi `POST http://127.0.0.1:5000/api/v1/version-b/register` với `{"ma_sv": "B24DCCC232", "ma_hoc_phan": "INT1434"}` $\rightarrow$ Academic trả `202 Accepted` trong `< 30 ms`; bên trang Finance (`http://127.0.0.1:5001`) xuất hiện bản ghi công nợ `1,500,000 đ` với nguồn `VERSION_B_ADAPTER`.
- [ ] **Kịch bản 1 (Đổi cổng Finance sang 5002):** Tắt Finance `5001`, bật Finance `--port 5002`. Gửi đăng ký Bản B $\rightarrow$ Academic vẫn báo thành công! Sửa `FINANCE_TARGET_URL=http://127.0.0.1:5002/api/v1/create-fee` trong `.env` $\rightarrow$ Adapter tự đẩy tin sang cổng `5002` thành công mà không cần chạm vào Academic.
- [ ] **Kịch bản 2 (Đổi tên trường `so_tin` → `total_credits`):** Bật chế độ `v2_total_credits` trên Dashboard Finance. Academic vẫn hoạt động bình thường; đổi `FINANCE_CREDITS_FIELD_NAME=total_credits` trong `.env` $\rightarrow$ Adapter ánh xạ sang trường mới và tạo công nợ thành công.
- [ ] **Kịch bản 3 (Chèn độ trễ 10 giây tại Finance):** Bật trễ `10s` trên Finance. Gửi đăng ký Bản B $\rightarrow$ Academic phản hồi tức thì (`~vài ms`), không bị treo 10 giây như Bản A; 10 giây sau công nợ xuất hiện bên Finance.
- [ ] **Kịch bản 4 (Tắt hẳn Finance Service):** Tắt tiến trình Finance. Gửi 3 yêu cầu đăng ký liên tiếp qua Bản B $\rightarrow$ Academic nhận đủ cả 3, trên RabbitMQ Management (`:15672`) thấy `Ready/Unacked = 3`. Bật lại Finance $\rightarrow$ cả 3 khoản công nợ tự động đồng bộ sang `finance.db` không mất 1 bản ghi nào!

---

## 4. Danh mục Sản phẩm Bàn giao & Chuẩn bị Vấn đáp của Sinh viên 2

### Sản phẩm cần nộp vào kho mã nguồn chung:
1. `middleware_adapter/docker-compose.yml` và cấu hình mẫu `.env.example` hoàn chỉnh.
2. Mã nguồn đã hoàn thiện của `services/academic_service/version_b_publisher.py`.
3. Mã nguồn dịch vụ `middleware_adapter/adapter_service.py` (kèm hướng dẫn lệnh chạy).
4. Tài liệu `docs/04_canonical_and_tradeoffs_sv2.md` để ghép vào Báo cáo Word.

### Trọng tâm chuẩn bị Vấn đáp Cá nhân (15% tổng điểm):
- Giải thích cơ chế `durable=True`, `delivery_mode=2`, `auto_ack=False` và `basic_nack(requeue=True)` giúp chống mất dữ liệu như thế nào khi Finance hoặc chính RabbitMQ khởi động lại.
- Chỉ rõ dòng code trong `Integration Adapter` giúp cô lập sự thay đổi tên trường dữ liệu của Finance khỏi Academic.
- Trình bày mạch lạc 3 đánh đổi (Trade-offs) của Phiên bản B: Độ phức tạp vận hành, *Eventual Consistency* + *Idempotency*, và *Distributed Tracing*.
- Phối hợp trả lời câu hỏi phản biện: *"Nếu dùng RabbitMQ nhưng Academic vẫn tự tính `hoc_phi` và gửi thẳng JSON nội bộ `so_tin` không qua Canonical Contract/Adapter thì hệ thống còn Loose Coupling không?"* (Trả lời: **Không!** Lúc đó chỉ lỏng về thời gian - *Temporal*, nhưng vẫn phụ thuộc chặt về cấu trúc dữ liệu - *Data* và quy tắc nghiệp vụ - *Business Logic*).
