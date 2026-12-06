# CHUYÊN ĐỀ LÝ THUYẾT VÀ PHẢN BIỆN KIẾN TRÚC – SV3
**Nhập môn Tích hợp Hệ thống | Chủ đề 10 | Academic – Finance**

## 1. Coupling và Cohesion

Coupling (mức độ phụ thuộc) mô tả mức độ mà một thành phần cần biết hoặc cần dựa vào đặc điểm triển khai của thành phần khác để thực hiện nhiệm vụ. Khi thay đổi một thành phần buộc nhiều thành phần khác phải sửa, kiểm thử lại và triển khai lại, chi phí lan truyền thay đổi tăng. Loose coupling không có nghĩa là không có phụ thuộc; mục tiêu là biến phụ thuộc ngầm, dễ thay đổi thành hợp đồng rõ ràng và có khả năng tiến hóa. Tight coupling có thể đơn giản và hợp lý trong ứng dụng nhỏ, yêu cầu phản hồi tức thời và có cùng vòng đời triển khai.

Cohesion (tính kết dính nội bộ) mô tả mức độ các chức năng trong một mô-đun cùng phục vụ một trách nhiệm nhất quán. Academic quản lý sinh viên, học phần, đăng ký; Finance sở hữu biểu phí và sổ cái công nợ. Nếu Academic tự nhân học phí, kiến thức nghiệp vụ Finance xuất hiện ở hai nơi, làm giảm cohesion và tăng business logic coupling. Phiên bản B truyền sự kiện đăng ký và để Finance tự tính, nhờ đó trách nhiệm rõ hơn. Adapter chuyên ánh xạ và chuyển tiếp, không phải nơi sở hữu biểu phí.

Hai đặc tính không đồng nhất: một dịch vụ có cohesion cao vẫn có thể bị trói vào URL cố định của dịch vụ khác; một hệ thống có nhiều module giao tiếp qua broker vẫn có thể phân chia trách nhiệm sai. Đánh giá phải dựa vào ranh giới thay đổi và thực nghiệm, không chỉ số lượng dịch vụ hay giao thức.

## 2. Năm chiều phụ thuộc trong đề tài

| Chiều phụ thuộc | Bản A (mã nguồn gốc) | Bản B (thiết kế và Adapter, cần Publisher hoạt động) | Chi phí thay đổi và giới hạn |
|---|---|---|---|
| Location | `HARDCODED_FINANCE_API_URL` cố định port 5001 | Producer chỉ biết broker; `FINANCE_TARGET_URL` nằm tại Adapter | A sửa code, restart Academic; B đổi cấu hình Adapter. B vẫn phụ thuộc địa chỉ broker. |
| Interface | Academic gọi thẳng `POST /api/v1/create-fee` và hiểu mã trả về Finance | Producer công bố `course.registered`; Adapter chịu trách nhiệm HTTP Finance | API Finance thay URI có thể sửa Adapter; thay ngữ nghĩa sự kiện vẫn cần phối hợp consumer. |
| Data/Schema | Payload `ma_sv`, `so_tin`, `hoc_phi` theo Finance | Canonical `data.student_id`, `course_code`, `semester`, `credits`; mapping cấu hình | Đổi `so_tin` thành `total_credits` làm A hỏng; B cập nhật mapping. Thay kiểu dữ liệu hoặc nghĩa của `credits` vẫn có thể cần sửa code/hợp đồng. |
| Temporal | HTTP blocking, timeout 15s; Finance phải sẵn sàng | Queue durable, publish confirm, message persistent, manual ACK và NACK/requeue | Producer tiếp nhận khi broker sẵn sàng; Finance xử lý sau. 202 không đồng nghĩa công nợ đã ghi; broker, backlog, retry và SLA vẫn cần quản trị. |
| Business Logic | Academic hardcode 500.000đ/TC và truyền `hoc_phi` | Adapter không truyền `hoc_phi`; Finance tra biểu phí | Khi giá 650.000đ, A vẫn gửi 1.500.000đ, Finance kỳ vọng 1.950.000đ. B không sửa Academic; vẫn cần quy định thời điểm hiệu lực biểu phí. |

### Hệ quả khi mở rộng

Nếu thêm Thư viện (quyền mượn), LMS (quyền vào lớp), Ký túc xá (điều kiện đăng ký), A có thể cần thêm lời gọi riêng, xử lý timeout, schema và logic ở Academic. Số phụ thuộc trực tiếp tăng và một lỗi downstream có thể làm hỏng luồng học vụ. Với B, các consumer độc lập có thể nhận cùng sự kiện qua queue riêng; phải bổ sung binding/queue và xử lý của consumer mới, không mặc định thay code Producer nếu hợp đồng hiện tại đủ dữ liệu. Không dùng chung một queue nếu mọi consumer đều cần nhận bản sao (consumer cùng queue cạnh tranh nhận message). Với RabbitMQ direct exchange trong dự án, các queue riêng phải bind cùng routing key phù hợp. Có thêm chi phí vận hành broker, giám sát lag, versioning, tracing và eventual consistency.

## 3. Phản biện: HTTP không luôn chặt

Ví dụ: Academic gửi `POST /registrations` tới API Gateway hoặc tên DNS dịch vụ; gateway/discovery định tuyến tới Finance hiện hành. Đổi IP/port backend không buộc Academic sửa mã nếu endpoint công khai ổn định (location). Công bố OpenAPI có version, giữ tương thích ngược, mở rộng bằng trường tùy chọn và áp dụng Tolerant Reader chỉ đọc trường cần thiết, bỏ qua trường lạ (interface/schema). Không đổi nghĩa trường đang dùng mà không có phiên bản mới. Academic chỉ gửi dữ kiện đăng ký, không tự tính biểu phí (business logic).

Một HTTP API có thể nhận sự kiện và ghi bền vững job hoặc outbox trong transaction, trả `202 Accepted` kèm ID và URL truy vấn trạng thái; worker xử lý sau, có thể gửi webhook/callback có xác thực và retry. Đây là HTTP ở giao diện bên ngoài nhưng không bắt người dùng chờ Finance xử lý xong (temporal). Nếu Finance hoặc gateway là điểm duy nhất nhận và đang offline thì 202 cũng không thể được bảo đảm: cần lớp tiếp nhận bền vững, timeout, circuit breaker và idempotency. Transactional Outbox giảm khoảng trống giữa commit DB và phát event, không tự bảo đảm exactly-once toàn hệ thống.

## 4. Phản biện: Message Queue không luôn lỏng

Giả sử Producer hardcode IP broker, gửi thẳng `{ma_sv,so_tin,hoc_phi}` theo schema nội bộ Finance và tự tính 500.000đ/TC. Dù consumer xử lý bất đồng bộ, Producer vẫn phụ thuộc location broker, format dữ liệu và quy tắc tính phí. Khi đổi trường `total_credits` hoặc giá 650.000đ, queue có thể nhận message thành công nhưng consumer từ chối hoặc ghi sai công nợ. Producer cũng có thể bị chặt về ngữ nghĩa routing key, queue, version, thứ tự message hoặc yêu cầu phản hồi đồng bộ qua RPC trên MQ. Vì thế MQ chỉ tạo cơ chế tách theo thời gian nếu thiết kế phù hợp, không tự xóa phụ thuộc khác.

Bản B trong dự án dùng Canonical Contract, Adapter, giá do Finance sở hữu; chính các quyết định này giảm coupling. Durable queue + persistent message + publisher confirms là các điều kiện bảo vệ message đã được broker xác nhận, không phải cam kết không mất dữ liệu trong mọi tình huống. Manual ACK sau khi Finance commit, requeue khi lỗi giúp at-least-once; nếu ACK mất sau commit, message có thể được gửi lại. `event_id` làm `ma_giao_dich` và UNIQUE trong SQLite là nền tảng idempotency; không gọi hai lần register để thử replay vì sẽ sinh hai ID khác nhau. Với xử lý đồng thời cần transaction/unique conflict handling đầy đủ. Adapter hiện requeue cả lỗi schema và các lỗi HTTP khác, có thể tạo vòng lặp poison-message; nên giới hạn retry, backoff, DLQ, cảnh báo.

## 5. Liên hệ thực nghiệm và câu hỏi vấn đáp

### 5.1. Kết quả thực tế trên Ubuntu ngày 06/12/2026

Thực nghiệm sử dụng Ubuntu 24.04.3 LTS, Python 3.12.3, publisher QA trong bản sao cô lập. Cả 27 assertion thuộc 6 kịch bản đều PASS; đây là kết quả đối chứng, kể cả lỗi A được mong đợi. Đối chiếu `../evidence/minhchung/` và `../bang_danh_gia_ket_qua.md` trong gói SV3 (khi chuyển tài liệu sang docs gốc, dữ liệu nằm tại `tests_and_qa/evidence/minhchung/`).

| Chiều phụ thuộc | Dẫn chứng thực nghiệm | Ý nghĩa |
|---|---|---|
| Location/Interface | KB1: A 502/ConnectionError, B 202; đổi URL Adapter sang 5002 thì B ghi sổ | Thay đổi địa chỉ không lan tới Academic B. |
| Data/Schema | KB2: A 502, Finance 400/KeyError total_credits; B 202 và ghi sổ sau đổi mapping | Canonical Contract che giấu cấu trúc Finance đối với Producer, không xóa phụ thuộc hợp đồng. |
| Temporal – độ trễ | KB3: A 10.146,23 ms, B 269,58 ms (giảm 97,34% latency nhận yêu cầu) | Tách thời điểm nhận và hoàn tất, không chứng minh Finance xử lý nhanh hơn. |
| Temporal – tính sẵn sàng | KB4: A 502 hai lần, B 202 hai lần; queue durable có 2 persistent, Ready 1 và Unacked 1; sau hồi phục queue 0, hai công nợ B | Hàng đợi cô lập gián đoạn Finance; broker và Adapter vẫn hoạt động. |
| Business Logic | KB5: A 1.500.000 đ có cảnh báo; B 1.950.000 đ đúng; replay không tạo dòng trùng | Finance sở hữu biểu phí giúp cohesion tốt hơn và giảm nhân bản logic. |

KB0 phản ánh chi phí bổ sung của B: 159,82 ms so với A 43,02 ms trong lượt đo bình thường. Vì vậy không thể kết luận MQ luôn nhanh hơn HTTP. Không có kiểm thử mất broker, tải lớn hoặc nhiều lần lặp; kết luận giới hạn ở điều kiện đã đo.

### 5.2. Những điểm cần nắm khi vấn đáp

- KB1 đo ảnh hưởng URL và thay đổi cấu hình; KB2 đo hợp đồng dữ liệu; KB3 phân biệt thời gian nhận yêu cầu và hoàn tất công nợ; KB4 quan sát backlog và phục hồi bằng ID; KB5 kiểm tra biểu phí và replay. Không dùng tốc độ 202 để suy ra B hoàn tất công nợ nhanh hơn A.
- HTTP 502 tại Academic A có thể bọc HTTP 400 của Finance; mã lỗi hai tầng cần ghi riêng. A `FAILED` là lịch sử đăng ký thất bại, không phải không còn dấu vết. Nếu timeout sau khi Finance đã ghi sổ, A có thể báo thất bại nhưng công nợ tồn tại; không suy rộng thành mất dữ liệu trong mọi lỗi.
- Academic B chỉ ghi `QUEUED`; mã nguồn không có callback cập nhật `SYNCED` khi Finance ghi sổ. Finance là nguồn xác minh cuối cùng bằng `event_id`. Cần phân biệt trạng thái tiếp nhận và kết quả nghiệp vụ.
- Bản ZIP gốc còn `NotImplementedError`; kết luận về B phải dựa trên thực nghiệm sau khi SV2 hoàn thiện hoặc ghi rõ dùng publisher QA. Đề xuất tích hợp outbox/reconciliation, schema validation, giới hạn retry/DLQ, telemetry, publisher confirms và kiểm thử mất broker.

**Kết luận:** độ chặt/lỏng là thuộc tính của thiết kế và hợp đồng qua nhiều chiều. Không kết luận dựa vào nhãn HTTP/MQ. Đo chi phí thay đổi, tính đúng nghiệp vụ, khả năng tiếp nhận và phục hồi trong điều kiện cụ thể.

### Cơ sở nội bộ
- `docs/01_data_contract_and_ports.md`, `docs/02_architecture_design.md`, `tests_and_qa/README_SV3.md`.
- `services/academic_service/version_a_client.py`, `version_b_publisher.py`, `services/finance_service/app.py`, `middleware_adapter/adapter_service.py`, `canonical_contract.json`.
