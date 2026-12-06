# BÀN GIAO SV3 – CHỦ ĐỀ 10 – NHÓM 29

Đọc `README_SV3.md` (phân công gốc, giữ nguyên). Gói này chỉ chứa thư mục `tests_and_qa/`; không ghi đè mã nguồn SV1/SV2. Lần chạy thực tế: 06/12/2026 17:37:57 UTC+7, Ubuntu 24.04.3 LTS, Python 3.12.3; 6 kịch bản, 27/27 assertion PASS.

| Nhiệm vụ | Sản phẩm | Trạng thái |
|---|---|---|
| 1 – Kịch bản kiểm thử | `Chu_de_10_Postman_Collection.json`, `run_ab_benchmark.py` | 6 folder, 36 request có test; Python đã chạy thực nghiệm đủ 6 kịch bản. Postman chưa có log chạy riêng. |
| 2 – Minh chứng | `evidence/minhchung/`, `evidence/README.md` | 21 PNG (20 nội dung khác nhau), 9 log, JSON/CSV gốc và danh mục chú thích. 6 PNG log là render từ log thật; không phải ảnh cửa sổ Terminal. |
| 3 – Đánh giá | `bang_danh_gia_ket_qua.md` | Ma trận đầy đủ 5 cột yêu cầu, mã lỗi, latency thực đo, phạm vi thay đổi và kết luận. |
| 4 – Lý thuyết, phản biện | `docs/05_ly_thuyet_va_phan_bien_sv3.md` | Hoàn thiện, liên hệ số liệu thực tế, giới hạn và câu hỏi vấn đáp. |
| 5 – Demo | `demo_runbook.md` | Kịch bản 6 phút 30 giây, số liệu tham chiếu và phương án dự phòng. |

## Cách dùng khi nộp nhóm

1. Giải nén vào thư mục gốc dự án, thay thế thư mục SV3 nếu đã sao lưu bản cũ.
2. Chuyển chuyên đề về `docs/05_ly_thuyet_va_phan_bien_sv3.md` ở gốc dự án để SV1 ghép chương 1. Dùng ma trận và ảnh minh chứng trong chương 3.
3. Khi trình diễn, đọc `HUONG_DAN_CHAY_UBUNTU.md` và `demo_runbook.md`. Có thể dùng ảnh/lần chạy đã lưu nếu demo trực tiếp gặp lỗi; ghi rõ nguồn.

## Giới hạn bắt buộc công bố

- Kết quả Ubuntu sử dụng `QA override in isolated copy`, vì publisher gốc trong ZIP ban đầu chưa hoàn thiện. Không tuyên bố đã xác nhận publisher SV2; chạy lại không có `--qa-publisher` khi đã tích hợp mã SV2 thật.
- 27/27 là điều kiện kiểm thử đạt, trong đó có lỗi A mong đợi; không phải tất cả đăng ký đều thành công.
- 6 ảnh log được render bằng Chromium từ log thật. Nếu giảng viên yêu cầu ảnh chụp cửa sổ Terminal Ubuntu/Postman đúng nghĩa, chụp thêm từ các log theo hướng dẫn. Không tạo ảnh giả.
- Hai PNG Academic KB4 trùng byte, giữ nguyên cả hai để bảo toàn lần chạy; không tính thành hai minh chứng độc lập.
- Không kiểm thử broker mất kết nối, tải lớn, p95 hay tất cả các biến thể sự cố; không suy rộng kết quả.
