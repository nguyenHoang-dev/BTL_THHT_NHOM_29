# HƯỚNG DẪN NHIỆM VỤ & BÀN GIAO KỸ THUẬT CHO SINH VIÊN 3
**Vai trò:** Kỹ sư Kiểm thử (QA), Thực nghiệm Đối chứng A/B & Phân tích Phản biện Lý thuyết  
**Học phần:** Nhập môn Tích hợp Hệ thống – Chủ đề 10

---

## 1. Tổng quan Vai trò và Mục tiêu của Sinh viên 3

Trong nhóm 3 thành viên, **Sinh viên 3** nắm giữ hai mảng trọng yếu quyết định tính thuyết phục của đề tài trước hội đồng chấm:
1. **Thực nghiệm đối chứng A vs B & Kiểm thử phá hoại (Chaos / Change Testing):** Xây dựng bộ kịch bản kiểm thử (Postman Collection & Python Script) cho đủ **4 tình huống biến động** theo yêu cầu đề tài, trực tiếp đo đạc số liệu (mã lỗi, thời gian phản hồi `ms`, khả năng tiếp nhận yêu cầu, thành phần phải sửa), chụp ảnh bằng chứng và trình diễn trực tiếp khi bảo vệ.
2. **Cơ sở lý thuyết & Chuyên đề phản biện kiến trúc:** Biên soạn phần lý thuyết chuyên sâu về *Coupling*, *Cohesion*, *5 chiều phụ thuộc*, và đặc biệt là lập luận phản biện sắc bén cho yêu cầu cốt lõi của đề bài: ***"Không kết luận phương thức HTTP luôn chặt và Message Queue luôn lỏng"***.

> **Lưu ý tiến độ:** **Sinh viên 1** đã hoàn thiện 100% `Academic Service`, `Finance Service`, `Phiên bản A` và tích hợp sẵn **Bộ điều khiển giả lập biến động bằng API**. Bạn có thể bắt tay vào viết script kiểm thử và thu thập toàn bộ số liệu của **Phiên bản A ngay lập tức**, đồng thời viết sẵn hàm gọi cho **Phiên bản B** để ngay khi Sinh viên 2 hoàn thành RabbitMQ & Adapter là chạy xuất bảng đối chứng hoàn chỉnh!

---

## 2. Đặc tả Toàn bộ API Đã Trang bị Sẵn để Bạn Viết Kịch bản Kiểm thử

### 2.1. Các API trên Academic Service (`http://127.0.0.1:5000`)

| Phương thức & Endpoint | Payload JSON mẫu | Kết quả trả về & Ý nghĩa kiểm thử |
| :--- | :--- | :--- |
| `POST /api/v1/version-a/register` | `{"ma_sv": "B24DCCC232", "ma_hoc_phan": "INT1434"}` *hoặc* `{"ma_sv": "B24DCCC232", "so_tin": 3}` | Thực thi **Phiên bản A (Tight Coupling)**. Trả về `latency_ms` thực tế, `sent_payload` và chi tiết lỗi (`502` kèm `error_type`, `error_message`) khi Finance gặp sự cố. |
| `POST /api/v1/version-b/register` | `{"ma_sv": "B24DCCC232", "ma_hoc_phan": "INT1434"}` *hoặc* `{"ma_sv": "B24DCCC232", "so_tin": 3}` | Thực thi **Phiên bản B (Loose Coupling - sau khi SV2 hoàn tất)**. Trả về `202 Accepted`, `latency_ms` đẩy tin vào RabbitMQ và `canonical_event`. |
| `GET /api/v1/registrations` | *(Không có body)* | Lấy danh sách lịch sử đăng ký trong `academic.db` (`SYNCED`, `QUEUED`, `FAILED` và cột `thoi_gian_phan_hoi_ms`). |
| `POST /api/v1/admin/reset` | `{}` | Xóa sạch bảng lịch sử `DangKyHocPhan` để chuẩn bị cho lượt chạy kịch bản mới. |

### 2.2. Các API trên Finance Service (`http://127.0.0.1:5001` hoặc `:5002`)

| Phương thức & Endpoint | Payload JSON mẫu | Kết quả trả về & Ý nghĩa kiểm thử |
| :--- | :--- | :--- |
| `GET /api/v1/fees` | *(Không có body)* | Lấy toàn bộ sổ cái công nợ `CongNoHocPhi` trong `finance.db` (để kiểm chứng công nợ đã sang Finance chưa, có bị cộng trùng hay sai lệch số tiền không). |
| `GET /api/v1/simulation/config` | *(Không có body)* | Kiểm tra trạng thái giả lập lỗi hiện hành tại Finance. |
| `POST /api/v1/simulation/config` | Xem bảng cấu hình 4 kịch bản bên dưới | Bật/tắt nóng (runtime) kịch bản đổi tên trường dữ liệu, chèn độ trễ `10s`, hoặc giả lập ngắt dịch vụ mà không cần sửa code Finance! |
| `POST /api/v1/pricing` | `{"don_gia_tin_chi": 650000}` | Thay đổi đơn giá tín chỉ chuẩn của Finance để kiểm chứng **Business Logic Coupling** giữa Bản A và Bản B. |
| `POST /api/v1/admin/reset` | `{}` | Đặt lại toàn bộ bảng công nợ `CongNoHocPhi`, trả đơn giá về `500,000đ/TC` và tắt mọi chế độ giả lập lỗi. |

---

## 3. Chi tiết 5 Nhiệm vụ Cần Làm của Sinh viên 3 (Từ A → Z)

### Nhiệm vụ 1: Xây dựng Bộ Kịch bản Kiểm thử (Postman Collection + Python Script)
Bạn hãy tạo trong thư mục `tests_and_qa/` hai công cụ kiểm thử bổ trợ nhau:
1. **`tests_and_qa/Chu_de_10_Postman_Collection.json`:** Chia thành các thư mục rõ ràng (*0. Reset & Baseline*, *1. Đổi địa chỉ Port*, *2. Đổi Schema dữ liệu*, *3. Tăng độ trễ 10s*, *4. Tắt/Bật Finance*, *5. Đổi quy tắc đơn giá*) kèm Postman Tests (`pm.test(...)`) để bấm trình diễn trực quan trước giảng viên.
2. **`tests_and_qa/run_ab_benchmark.py`:** Script Python tự động gọi tuần tự cả Phiên bản A và Phiên bản B trên từng kịch bản, đo thời gian phản hồi thực tế bằng mili-giây và in ra bảng tổng hợp kết quả.

#### Quy trình chi tiết cho từng kịch bản bạn cần cài đặt:

- **Kịch bản chuẩn (Baseline – Điều kiện bình thường):**
  - Gọi `/api/v1/admin/reset` ở cả Academic (`:5000`) và Finance (`:5001`).
  - Gửi đăng ký cho `B24DCCC232` (môn `INT1434`, 3 tín chỉ) ở cả Bản A và Bản B.
  - Đối chiếu `GET /api/v1/fees`: Cả hai đều tạo công nợ `1,500,000 VNĐ`, ghi nhận thời gian phản hồi cơ sở (`ms`).

- **Tình huống 1 – Thay đổi địa chỉ đích (Kiểm chứng Location & Interface Coupling):**
  - *Thao tác:* Tắt Finance ở cổng `5001`, khởi chạy lại Finance ở cổng `5002`:
    ```powershell
    .\.venv\Scripts\python.exe -m services.finance_service.app --port 5002
    ```
  - *Kiểm tra Bản A:* Gọi `POST /api/v1/version-a/register` $\rightarrow$ Xác nhận lỗi `502`, `error_type = "ConnectionRefusedError / ConnectionError"`. Ghi nhận: bắt buộc phải sửa dòng `HARDCODED_FINANCE_API_URL` trong code `version_a_client.py` và khởi động lại Academic.
  - *Kiểm tra Bản B:* Gọi `POST /api/v1/version-b/register` $\rightarrow$ Xác nhận Academic vẫn trả `202 Accepted` bình thường; chỉ cần sửa `FINANCE_TARGET_URL` sang cổng `5002` trong file `.env` của Adapter là công nợ đồng bộ thành công.

- **Tình huống 2 – Đổi cấu trúc một trường dữ liệu (Kiểm chứng Data Format / Schema Coupling):**
  - *Thao tác:* Chạy Finance ở cổng `5001`, kích hoạt đổi tên trường nhận từ `so_tin` sang `total_credits`:
    ```http
    POST http://127.0.0.1:5001/api/v1/simulation/config
    {"schema_mode": "v2_total_credits"}
    ```
  - *Kiểm tra Bản A:* Gọi đăng ký Bản A $\rightarrow$ Xác nhận lỗi `[HTTP 400] KeyError: 'total_credits'`. Ghi nhận: bắt buộc sửa code Academic.
  - *Kiểm tra Bản B:* Academic không bị ảnh hưởng (vẫn gửi Canonical `credits`); cập nhật `FINANCE_CREDITS_FIELD_NAME=total_credits` tại cấu hình `.env` của Adapter $\rightarrow$ Giao dịch thành công.

- **Tình huống 3 – Tăng độ trễ phản hồi (Kiểm chứng Temporal Coupling về Hiệu năng):**
  - *Thao tác:* Khôi phục `schema_mode: "v1_so_tin"` và chèn độ trễ `10 giây` tại Finance:
    ```http
    POST http://127.0.0.1:5001/api/v1/simulation/config
    {"schema_mode": "v1_so_tin", "delay_seconds": 10}
    ```
  - *Kiểm tra đối chứng:* Đo và so sánh trực tiếp `latency_ms` tại Academic:
    - **Phiên bản A:** Treo cứng luồng xử lý suốt **~10,000 ms** (nếu tăng lên `> 15s` sẽ văng lỗi `ReadTimeout`!).
    - **Phiên bản B:** Phản hồi cho sinh viên chỉ trong **vài mili-giây** ngay khi đẩy tin vào RabbitMQ; độ trễ 10s được cô lập hoàn toàn ở tầng tiêu thụ nền của Adapter.

- **Tình huống 4 – Thay đổi trạng thái Finance (Kiểm chứng Temporal Coupling & Khả năng Chịu lỗi):**
  - *Thao tác:* Tắt hoàn toàn tiến trình `Finance Service` (`Ctrl + C`).
  - *Bước 1 (Khi Finance đang tắt):* Gửi 2 yêu cầu đăng ký ở Bản A và 2 yêu cầu đăng ký ở Bản B.
    - Xác nhận Bản A báo `FAILED` ngay lập tức.
    - Xác nhận Bản B vẫn trả `202 Accepted`, mở RabbitMQ Management (`http://127.0.0.1:15672`) chụp ảnh 2 thông điệp đang nằm chờ an toàn trong hàng đợi `finance.tuition.queue`.
  - *Bước 2 (Khi bật lại Finance Service):* Khởi động lại Finance ở cổng `5001`, chờ 3–5 giây rồi gọi `GET /api/v1/fees`:
    - Xác nhận 2 giao dịch của **Bản A bị mất hoàn toàn** bên sổ cái Finance (không tự phục hồi).
    - Xác nhận 2 giao dịch của **Bản B đã tự động đồng bộ đầy đủ** sang sổ cái Finance!

- **Kịch bản bổ sung ăn điểm tối đa – Kiểm chứng Business Logic Coupling & Idempotency:**
  - Gọi `POST http://127.0.0.1:5001/api/v1/pricing` với `{"don_gia_tin_chi": 650000}`.
  - Gửi đăng ký môn 3 tín chỉ ở cả Bản A và Bản B $\rightarrow$ Chứng minh Bản A bị ghi công nợ sai (`1,500,000đ` kèm nhãn cảnh báo lệch nghiệp vụ trên Finance), trong khi Bản B tính chuẩn xác `1,950,000đ`.

---

### Nhiệm vụ 2: Thu thập Bộ Ảnh Minh chứng & Log Thực nghiệm (`tests_and_qa/evidence/`)
Tạo thư mục `tests_and_qa/evidence/` và chụp đầy đủ bộ ảnh minh chứng thực tế (đặt tên rõ ràng theo từng kịch bản `kb1_...png`, `kb2_...png`, `kb3_...png`, `kb4_...png`) gồm:
1. Ảnh kết quả Postman / Terminal đo `latency_ms` và mã lỗi đối chứng A vs B ở cả 4 tình huống.
2. Ảnh giao diện Web `Academic Dashboard (:5000)` hiển thị các dòng `SYNCED`, `QUEUED`, `FAILED` kèm thời gian phản hồi thực tế.
3. Ảnh giao diện `RabbitMQ Management (:15672)` chứng minh thông điệp được lưu bền vững khi Finance tắt ở Tình huống 4.
4. Ảnh giao diện `Finance Dashboard (:5001)` hiển thị sổ cái công nợ sau khi Finance bật lại và cảnh báo lệch đơn giá nghiệp vụ của Bản A.

---

### Nhiệm vụ 3: Lập Bảng Ma trận Đánh giá Kết quả Thực nghiệm (`tests_and_qa/bang_danh_gia_ket_qua.md`)
Theo đúng **Yêu cầu Mục 3 của Đề tài**, bạn cần hoàn thiện bảng tổng hợp số liệu thực nghiệm thực tế gồm đầy đủ các cột:
- **Tình huống kiểm thử & Thao tác thực hiện**
- **Loại phụ thuộc thực tế bị kiểm chứng** (*Location, Interface, Data/Schema, Temporal, Business Logic*)
- **Các lỗi phát sinh thực tế** (Ghi rõ mã HTTP, tên Exception và thông báo lỗi thu được từ log)
- **Khả năng tiếp nhận yêu cầu của hệ thống** (Có tiếp nhận được đăng ký của sinh viên không? Thời gian phản hồi bao nhiêu `ms`? Có tự phục hồi dữ liệu khi đích sống lại không?)
- **Những thành phần bắt buộc cần sửa đổi** (Chỉ đích danh tên file code, dòng lệnh, hay biến cấu hình `.env` cần sửa và có phải khởi động lại/redeploy dịch vụ nào không).

*(Gửi bảng số liệu hoàn chỉnh này cùng bộ ảnh minh chứng cho Sinh viên 1 để chèn vào Chương 3 của tệp `docs/Bao_cao_Tong_hop_Chu_de_10.docx`).*

---

### Nhiệm vụ 4: Viết Chuyên đề Cơ sở Lý thuyết & Phân tích Phản biện (`docs/05_ly_thuyet_va_phan_bien_sv3.md`)
Soạn thảo chuyên đề lý thuyết và phản biện (để ghép vào Chương 1 của Báo cáo Word và phục vụ thuyết trình) tập trung sâu vào 2 mảng:
1. **Phân tích mối quan hệ giữa Coupling – Cohesion và 5 chiều phụ thuộc:** Giải thích kèm ví dụ thực tế ảnh hưởng của mức độ phụ thuộc tới chi phí sửa đổi, bảo trì và khả năng mở rộng hệ thống (khi thêm dịch vụ Thư viện, LMS, Ký túc xá...).
2. **Chuyên đề Phản biện Trọng tâm: *"Tại sao KHÔNG kết luận phương thức HTTP luôn chặt và Message Queue luôn lỏng?"***:
   - Phân tích chi tiết một kiến trúc **HTTP nhưng đạt Loose Coupling** (đặt sau API Gateway / Service Discovery để gỡ *Location Coupling*; dùng hợp đồng OpenAPI có phiên bản + mẫu *Tolerant Reader* để giảm *Interface & Data Coupling*; trả mã `202 Accepted` xử lý bất đồng bộ kèm Webhook/Callback hoặc mẫu *Transactional Outbox* để giảm *Temporal Coupling*).
   - Phân tích chi tiết một kiến trúc **Message Queue (RabbitMQ) nhưng vẫn bị Tight Coupling** (Producer hardcode IP của Broker; Producer tự tính sẵn tiền học phí của Consumer và nhét thẳng các trường nội bộ `so_tin`, `hoc_phi` vào message mà không có Canonical Contract hay Adapter $\rightarrow$ Tuy lỏng về thời gian nhờ Queue nhưng vẫn trói chặt về *Data Schema* và *Business Logic*, hễ Finance đổi tên trường hay đổi biểu phí là hệ thống vẫn lỗi/sai dữ liệu!).

---

### Nhiệm vụ 5: Soạn Kịch bản Bấm máy Trình diễn Demo (Runbook Bảo vệ 5–7 phút)
Chuẩn bị sẵn 1 trang kịch bản thao tác trực tiếp (`tests_and_qa/demo_runbook.md`) để trong buổi bảo vệ bạn thao tác mượt mà:
- Thứ tự mở các cửa sổ/tab trình duyệt (`:5000`, `:5001`, `:15672`, Postman).
- Thứ tự chạy nhanh 4 kịch bản biến động sao cho giảng viên nhìn thấy sự tương phản rõ rệt nhất giữa Phiên bản A (gãy/treo/mất tin) và Phiên bản B (tiếp nhận tức thì/chỉ sửa cấu hình/tự phục hồi).

---

## 4. Danh mục Sản phẩm Bàn giao & Chuẩn bị Vấn đáp của Sinh viên 3

### Sản phẩm cần nộp vào kho mã nguồn chung:
1. `tests_and_qa/Chu_de_10_Postman_Collection.json` và/hoặc `tests_and_qa/run_ab_benchmark.py`.
2. Bộ ảnh chụp màn hình & log thực nghiệm trong `tests_and_qa/evidence/`.
3. Bảng tổng hợp kết quả thực nghiệm chi tiết `tests_and_qa/bang_danh_gia_ket_qua.md`.
4. Chuyên đề lý thuyết & phản biện `docs/05_ly_thuyet_va_phan_bien_sv3.md` + kịch bản bấm máy `tests_and_qa/demo_runbook.md`.

### Trọng tâm chuẩn bị Vấn đáp Cá nhân (15% tổng điểm):
- Thành thạo thao tác bật/tắt trực tiếp 4 kịch bản biến động theo bất kỳ yêu cầu đột xuất nào của giảng viên (ví dụ: *"Em thử đổi thời gian trễ lên 20 giây xem chuyện gì xảy ra ở Bản A và Bản B?"* $\rightarrow$ Bản A bị văng `ReadTimeout` sau 15s, trong khi Bản B vẫn nhận `202 Accepted` ngay và xử lý nền thành công).
- Trả lời sắc bén, có dẫn chứng cụ thể câu hỏi phản biện: *"Tại sao HTTP không luôn chặt và Message Queue không luôn lỏng?"*.
- Nắm chắc số liệu trong bảng ma trận đánh giá: ở mỗi kịch bản, thành phần nào phải sửa, có phải build/deploy lại Academic hay không.
