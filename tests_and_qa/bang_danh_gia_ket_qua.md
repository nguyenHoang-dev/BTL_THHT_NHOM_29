# MA TRẬN ĐÁNH GIÁ KẾT QUẢ THỰC NGHIỆM A/B – SV3

**Học phần:** Nhập môn Tích hợp Hệ thống – Chủ đề 10 – Nhóm 29  
**Lần chạy:** `run_20261206_173757_780917`, 17:37:57 ngày 06/12/2026 (UTC+7).  
**Môi trường:** Ubuntu 24.04.3 LTS, Python 3.12.3, RabbitMQ 3.13.7 (ảnh Management).  
**Phạm vi:** 6 kịch bản, 14 yêu cầu đăng ký, 27/27 assertion PASS. Phiên bản B dùng `QA override in isolated copy`, không phải publisher gốc của SV2. Queue `finance.tuition.queue.qa.c4dc24f9`, exchange `academic.events.qa.c4dc24f9`. Nguồn số liệu: `evidence/minhchung/` (CSV, JSON, log và PNG gốc do máy Ubuntu sinh).

## 1. Ma trận đối chứng theo yêu cầu đề tài

| Tình huống kiểm thử và thao tác | Loại phụ thuộc | Lỗi thực tế, mã HTTP và ngoại lệ | Khả năng tiếp nhận, latency_ms và phục hồi | Thành phần cần sửa / triển khai lại |
|---|---|---|---|---|
| KB0 – Reset DB; đăng ký INT1434, 3 TC, đơn giá 500.000 đ/TC | Baseline | A: Academic 201, Finance 201; B: Academic 202; không lỗi | A 43,02 ms, SYNCED; B 159,82 ms, QUEUED; Finance có hai công nợ 1.500.000 đ, mỗi bản một giao dịch. | Không thay đổi cấu hình trong điều kiện bình thường; B cần publisher hoạt động. |
| KB1 – Dừng Finance ở 5001, chạy lại ở 5002 | Location & Interface | A: 502, `ConnectionRefusedError / ConnectionError`, `[Errno 111] Connection refused` khi gọi `http://127.0.0.1:5001/api/v1/create-fee`. Không nhận HTTP từ Finance. B: 202. | A 1,29 ms, FAILED, không tự phục hồi; B 46,81 ms, tiếp nhận sự kiện, ghi sổ sau khi đổi URL (1 công nợ 1.500.000 đ). | A: sửa `HARDCODED_FINANCE_API_URL` trong `services/academic_service/version_a_client.py`, restart Academic. B: đổi `.env` `FINANCE_TARGET_URL=http://127.0.0.1:5002/api/v1/create-fee`; Adapter đọc nóng, không sửa/redeploy Academic. |
| KB2 – Finance nhận `total_credits` thay `so_tin` | Data/Schema & Interface | A: Finance 400, Academic 502; `KeyError: 'total_credits'`: Finance yêu cầu trường `total_credits` (schema `v2_total_credits`), gói tin không tương thích. B: 202. | A 2,62 ms, FAILED; B 156,07 ms, QUEUED, đồng bộ sau đổi mapping (1 công nợ 1.500.000 đ). | A: sửa payload `so_tin` thành `total_credits` trong `version_a_client.py`, restart Academic. B: đổi `.env` `FINANCE_CREDITS_FIELD_NAME=total_credits`; Adapter đọc nóng, không restart Academic. |
| KB3 – Chèn độ trễ 10 s ở Finance | Temporal (hiệu năng phản hồi) | A: Academic/Finance 201; B: Academic 202; không timeout trong lần đo này | A 10.146,23 ms, chờ Finance; B 269,58 ms, nhận trước khi Finance ghi sổ; cuối cùng cả hai có công nợ đúng. | Không sửa code trong kịch bản. A tăng timeout không giải quyết blocking; B cần giám sát backlog, SLA và timeout Adapter. |
| KB4 – Tắt hoàn toàn tiến trình Finance; gửi 2 A và 2 B; khởi động Finance lại | Temporal (availability, chịu lỗi) | A1/A2 đều 502, `ConnectionRefusedError / ConnectionError`, `[Errno 111] Connection refused`. B1/B2 đều 202. | A 0,98 / 6,56 ms, FAILED; B 15,42 / 13,45 ms, QUEUED. Queue có 2 thông điệp persistent (Ready 1, Unacked 1); sau phục hồi queue rỗng và Finance chỉ có đúng 2 giao dịch B, mỗi giao dịch 1.500.000 đ. | Bật lại Finance cổng 5001, không sửa Academic/Adapter; B tự retry khi broker và Adapter vẫn chạy. A không tự gửi lại; cần cơ chế retry/reconciliation nếu muốn phục hồi. |
| KB5 – Đổi đơn giá 650.000 đ/TC; phát lại event_id B | Business Logic & Idempotency | A: HTTP 201 nhưng Finance cảnh báo lệch quy tắc nghiệp vụ (tự tính 1.500.000 đ thay vì 1.950.000 đ). B: 202; replay không cộng trùng. | A 5,15 ms, ghi sai 450.000 đ; B 25,17 ms, ghi đúng 1.950.000 đ. Sau replay sổ cái vẫn có đúng 2 dòng tổng 3.450.000 đ. | A: sửa `HARDCODED_DON_GIA_TIN_CHI` trong `version_a_client.py` và restart Academic; tốt hơn là bỏ tính phí khỏi Academic. B: chỉ cập nhật biểu phí Finance qua `/api/v1/pricing`, không sửa Academic/Adapter. |

## 2. Số liệu đo nguyên bản (ms)

| Kịch bản | Phiên bản | HTTP Academic | latency_ms | client_ms | HTTP Finance trực tiếp |
|---|---|---:|---:|---:|---|
| KB0 | A | 201 | 43,02 | 82,82 | 201 |
| KB0 | B | 202 | 159,82 | 285,68 | — |
| KB1 | A | 502 | 1,29 | 27,09 | — |
| KB1 | B | 202 | 46,81 | 113,39 | — |
| KB2 | A | 502 | 2,62 | 65,64 | 400 |
| KB2 | B | 202 | 156,07 | 277,37 | — |
| KB3 | A | 201 | 10.146,23 | 10.419,30 | 201 |
| KB3 | B | 202 | 269,58 | 664,19 | — |
| KB4 | A1 | 502 | 0,98 | 9,04 | — |
| KB4 | A2 | 502 | 6,56 | 17,13 | — |
| KB4 | B1 | 202 | 15,42 | 22,38 | — |
| KB4 | B2 | 202 | 13,45 | 19,25 | — |
| KB5 | A | 201 | 5,15 | 10,72 | 201 |
| KB5 | B | 202 | 25,17 | 34,79 | — |

`—` không có mã HTTP Finance trực tiếp trong phản hồi đăng ký; không có nghĩa là Finance không xử lý sau đó. `client_ms` tương ứng `wall_ms` trong CSV. `latency_ms` là thời gian Academic gọi Finance hoặc publish; hai số đo không đồng nghĩa thời gian hoàn tất nghiệp vụ.

## 3. Kiểm chứng và phân tích

| Kịch bản | PASS/tổng | Kết luận |
|---|---:|---|
| KB0 | 3/3 | Hai bản tạo công nợ đúng khi hoạt động bình thường. |
| KB1 | 4/4 | Đổi URL chỉ cần cập nhật Adapter ở B. |
| KB2 | 4/4 | Đổi schema Finance chỉ cần cập nhật mapping ở B. |
| KB3 | 5/5 | B tiếp nhận bất đồng bộ nhanh hơn khi Finance bị chèn trễ. |
| KB4 | 6/6 | Hai sự kiện B được giữ trong hàng đợi và phục hồi; A không tự đồng bộ. |
| KB5 | 5/5 | B áp dụng đúng đơn giá mới và không ghi trùng khi replay cùng event_id. |
| **Tổng** | **27/27** | **Không có assertion FAIL.** |

- Trong KB3, tỷ lệ giảm latency phản hồi tại Academic = (10.146,23 − 269,58)/10.146,23 × 100% = **97,34%**, tỷ số A/B = **37,64 lần**. Đây không phải tỷ số thời gian hoàn tất công nợ. KB0 và KB5 cho thấy A có latency thấp hơn B trong các lượt đo đó; không kết luận MQ luôn nhanh hơn HTTP.
- KB4: đối chiếu `kb4_queue_offline.json` (durable=true, messages=2, ready=1, unacknowledged=1, persistent=2) với `kb4_queue_recovered.json` (các bộ đếm thông điệp về 0) và `kb4_fees.json` (hai `ma_giao_dich` trùng ID B trong CSV). Thử nghiệm tắt Finance, không tắt broker; chưa chứng minh chịu mất broker hoặc exactly-once.
- KB5: A ghi thiếu 450.000 đ, tương đương 23,08% mức đúng 1.950.000 đ. `kb5_fees.json` ghi cảnh báo ở dòng A; dòng B không có cảnh báo. Replay kiểm tra cùng ID, không phải hai đăng ký mới.
- Academic giữ trạng thái QUEUED cho B do chưa có callback; kiểm tra sổ Finance để xác nhận hoàn tất. A FAILED vẫn có lịch sử Academic; không nói mất mọi dấu vết dữ liệu.

## 4. Giới hạn và kết luận

Một lượt đo, chưa đủ mẫu đánh giá p95, độ ổn định hoặc tải cao; các lỗi HTTP 502 trả nhanh không phải thành công nghiệp vụ. 27/27 là tỷ lệ đạt tiêu chí đối chứng đặt trước (bao gồm lỗi A mong đợi), không phải tỷ lệ đăng ký thành công của toàn hệ thống. B chạy bằng publisher QA trong bản sao cô lập; phải chạy lại với publisher gốc đã hoàn thiện trước khi khẳng định kết quả tích hợp cuối của cả nhóm. Postman Collection đã có 36 request có `pm.test`, nhưng lần đo này được thực hiện bằng Python, không phải Postman Runner. Minh chứng ảnh và nguồn gốc được lập chỉ mục tại [evidence/README.md](evidence/README.md).

Trong điều kiện thử nghiệm, thiết kế B giảm lan truyền thay đổi URL, schema và quy tắc nghiệp vụ, đồng thời tách thời điểm tiếp nhận khỏi xử lý Finance. Lợi ích đến từ hợp đồng Canonical, Adapter, hàng đợi và phân chia trách nhiệm, không chỉ do lựa chọn giao thức.
