# RUNBOOK BẢO VỆ SV3 – 5–7 PHÚT (Ubuntu)

## Trước giờ bảo vệ

1. Thực hiện `bash tests_and_qa/run_ubuntu.sh --qa-publisher` theo `HUONG_DAN_CHAY_UBUNTU.md`, kiểm tra tất cả assertion và ảnh trong lần chạy. Để trình diễn tương tác Postman, khởi chạy 3 dịch vụ trong bản demo riêng theo hướng dẫn bên dưới, không đồng thời chạy benchmark (trùng cổng).
2. Mở Academic `http://127.0.0.1:5000`, Finance `http://127.0.0.1:5001`, RabbitMQ `http://127.0.0.1:15672` (guest/guest local), Postman Collection và Terminal Adapter. Chọn queue đúng với bản demo.
3. Chuẩn bị sẵn ảnh thực nghiệm lần chạy gần nhất, bảng đo và file `.env`. Cần publisher SV2 hoàn chỉnh; nếu dùng bản QA thì nói rõ. Không tuyên bố dữ liệu chưa chạy.

| Thời gian | Thao tác trực tiếp | Lời giải thích / tiêu chí |
|---|---|---|
| 0:00–0:40 | Folder 0: reset, A, B, fees | A 201, B 202; chờ B ghi sổ, hai công nợ 1,5 triệu. |
| 0:40–1:40 | KB1: reset khi queue rỗng; Ctrl+C Finance, chạy `python -m services.finance_service.app --port 5002`; A, B; đổi `FINANCE_TARGET_URL` sang 5002 trong `.env`; xem fees 5002 | A lỗi 502, B nhận sự kiện; thay config, không sửa Academic. Khôi phục Finance 5001 và URL. |
| 1:40–2:35 | KB2: reset; config v2, A, B; đổi `FINANCE_CREDITS_FIELD_NAME=total_credits`; xem fees | Finance 400 KeyError được A bọc 502; B dùng canonical credits. Khôi phục mapping so_tin sau khi queue rỗng. |
| 2:35–3:35 | KB3: reset; config delay 10; bấm A (chờ ~10s), bấm B; xem latency và phí sau khi xử lý | B nhận nhanh không có nghĩa Finance hoàn tất nhanh. |
| 3:35–4:45 | KB4: reset; tắt Finance; gửi A x2, B x2; mở queue Management, refresh; bật Finance 5001; poll fees | Tổng ready + unacked = 2; chỉ 2 công nợ B xuất hiện, đối chiếu event_id. |
| 4:45–5:40 | KB5: reset; pricing 650000; A, B; xem Finance Dashboard | A 1,5 triệu + cảnh báo, B 1,95 triệu; dùng log benchmark replay cùng event_id, không tạo register mới. |
| 5:40–6:30 | Chốt bảng ma trận và phản biện | HTTP có thể loose qua gateway, versioning, 202/outbox; MQ có thể tight nếu hardcode schema, giá, broker. |

## Số liệu tham chiếu để chốt demo

Lần chạy Ubuntu 06/12/2026: 27/27 assertion PASS (publisher QA trong bản sao cô lập). Mở `evidence/minhchung/` và `bang_danh_gia_ket_qua.md` trước khi bảo vệ.

- KB0: A 43,02 ms (201); B 159,82 ms (202); hai công nợ 1,5 triệu.
- KB1: A 502/ConnectionError; B 202 (46,81 ms), ghi sổ sau đổi URL.
- KB2: A 502, Finance 400/KeyError; B 202 (156,07 ms), ghi sổ sau đổi mapping.
- KB3: A 10.146,23 ms, B 269,58 ms, giảm 97,34% latency phản hồi, không phải thời gian hoàn tất.
- KB4: mở `kb4_rabbitmq_offline.png` (Ready 1, Unacked 1, Persistent 2), `kb4_rabbitmq_recovered.png` (0), `kb4_finance_dashboard.png` (2 dòng B).
- KB5: mở `kb5_finance_dashboard.png`, chỉ rõ cảnh báo A thiếu 450.000 đ, B đúng; đọc `kb5_terminal.log` để chứng minh replay.

Nếu dùng ảnh log, nói rõ là render từ log thật, không phải ảnh chụp Terminal; có thể mở log trực tiếp bằng `cat` để trình diễn trên Ubuntu. Kịch bản trên là kế hoạch 6:30, thời lượng thực tế tùy thao tác và chờ retry; dùng minh chứng đã lưu nếu cần giữ thời lượng.

## Câu hỏi dự phòng

- Vì sao B 202 nhưng Academic còn QUEUED? Chỉ nhận vào broker, chưa có callback cập nhật trạng thái; xác nhận qua Finance.
- Tăng delay 20s? A timeout 15s; Finance vẫn có thể commit sau đó. Adapter timeout 25s, B có thể hoàn tất sau 20s nếu các thành phần khỏe.
- Broker tắt? Không đảm bảo tiếp nhận B; cần outbox, publisher confirm và cơ chế khôi phục.
- Vì sao có message unacked? prefetch=1 và manual ACK, worker đang xử lý; tổng Ready + Unacked mới phản ánh backlog.
- Nếu demo lỗi: giữ log, chụp đúng lỗi, dùng ảnh lần chạy đã thực hiện và ghi rõ. Không reset khi queue đang có giao dịch; không dùng số giả.
