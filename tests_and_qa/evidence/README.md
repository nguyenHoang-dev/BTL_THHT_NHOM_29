# DANH MỤC ẢNH VÀ LOG MINH CHỨNG – SV3

Lần chạy 06/12/2026 17:37:57 UTC+7, Ubuntu 24.04.3 LTS; Python 3.12.3; publisher QA trong bản sao cô lập. Giữ nguyên toàn bộ tệp gốc trong `minhchung/`. 21 tệp PNG đều đọc được, gồm 14 nội dung ảnh chụp dashboard/Management khác nhau và 6 ảnh render log, cộng 1 bản trùng. 27/27 assertion đạt.

**Nguồn gốc:** ảnh dashboard và Management được chụp bằng Chromium headless khi dịch vụ chạy thật; ảnh `*_terminal_log.png` render từ log thực nghiệm, không phải ảnh chụp GNOME Terminal. Nếu yêu cầu đúng ảnh Terminal/Postman, chụp thêm theo `../HUONG_DAN_CHAY_UBUNTU.md`. Academic có SYNCED/QUEUED/FAILED qua nhiều ảnh, không có một ảnh chứa cả ba do reset theo kịch bản. Không chỉnh sửa ảnh gốc.

## 1. Danh mục ảnh (bấm tên để mở)

### KB0 – Baseline

| Ảnh | Chú thích |
|---|---|
| [kb0_terminal_log.png](minhchung/kb0_terminal_log.png) | A 201/43,02 ms, B 202/159,82 ms; 3/3 PASS. |
| [kb0_academic_dashboard.png](minhchung/kb0_academic_dashboard.png) | A SYNCED và B QUEUED; hai yêu cầu INT1434. |
| [kb0_finance_dashboard.png](minhchung/kb0_finance_dashboard.png) | Hai công nợ 1.500.000 đ, một dòng A và một dòng B. |

Đối chiếu: [log KB0](minhchung/kb0_terminal.log), [lịch sử Academic](minhchung/kb0_registrations.json), [sổ Finance](minhchung/kb0_fees.json).

### KB1 – Đổi port

| Ảnh | Chú thích |
|---|---|
| [kb1_terminal_log.png](minhchung/kb1_terminal_log.png) | A 502/ConnectionError, B 202; 4/4 PASS. |
| [kb1_academic_dashboard.png](minhchung/kb1_academic_dashboard.png) | A FAILED, B QUEUED; lỗi kết nối port 5001. |
| [kb1_finance_dashboard.png](minhchung/kb1_finance_dashboard.png) | Finance đang online ở port 5002; một công nợ B 1.500.000 đ. |

Đối chiếu: [log KB1](minhchung/kb1_terminal.log), [lịch sử Academic](minhchung/kb1_registrations.json), [sổ Finance](minhchung/kb1_fees.json).

### KB2 – Đổi schema

| Ảnh | Chú thích |
|---|---|
| [kb2_terminal_log.png](minhchung/kb2_terminal_log.png) | A 502, Finance 400/KeyError total_credits, B 202; 4/4 PASS. |
| [kb2_academic_dashboard.png](minhchung/kb2_academic_dashboard.png) | A FAILED do schema không tương thích; B QUEUED. |
| [kb2_finance_dashboard.png](minhchung/kb2_finance_dashboard.png) | Schema total_credits, một công nợ B đúng sau đổi mapping. |

Đối chiếu: [log KB2](minhchung/kb2_terminal.log), [lịch sử Academic](minhchung/kb2_registrations.json), [sổ Finance](minhchung/kb2_fees.json).

### KB3 – Delay 10s

| Ảnh | Chú thích |
|---|---|
| [kb3_terminal_log.png](minhchung/kb3_terminal_log.png) | A 10.146,23 ms, B 269,58 ms; 5/5 PASS. |
| [kb3_academic_dashboard.png](minhchung/kb3_academic_dashboard.png) | A SYNCED, B QUEUED; latency tương ứng. |
| [kb3_finance_dashboard.png](minhchung/kb3_finance_dashboard.png) | Chế độ chèn trễ 10 giây, hai công nợ đã được ghi. |

Đối chiếu: [log KB3](minhchung/kb3_terminal.log), [lịch sử Academic](minhchung/kb3_registrations.json), [sổ Finance](minhchung/kb3_fees.json).

### KB4 – Tắt/bật Finance

| Ảnh | Chú thích |
|---|---|
| [kb4_terminal_log.png](minhchung/kb4_terminal_log.png) | 2 A 502, 2 B 202; queue giữ 2 thông điệp và phục hồi; 6/6 PASS. |
| [kb4_academic_dashboard.png](minhchung/kb4_academic_dashboard.png) | Hai A FAILED và hai B QUEUED; lịch sử đăng ký giữ nguyên sau phục hồi. |
| [kb4_finance_dashboard.png](minhchung/kb4_finance_dashboard.png) | Sau bật Finance: chỉ 2 dòng B, tổng 3.000.000 đ. |
| [kb4_academic_offline.png](minhchung/kb4_academic_offline.png) | Ảnh Academic khi Finance tắt; trùng nội dung/byte với kb4_academic_dashboard.png, giữ nguyên cả hai. |
| [kb4_rabbitmq_offline.png](minhchung/kb4_rabbitmq_offline.png) | Queue finance.tuition.queue.qa.c4dc24f9: durable=true, Ready=1, Unacked=1, Total=2, Persistent=2. |
| [kb4_rabbitmq_recovered.png](minhchung/kb4_rabbitmq_recovered.png) | Queue sau Finance phục hồi: Ready=0, Unacked=0, Total=0. |

Đối chiếu: [log KB4](minhchung/kb4_terminal.log), [lịch sử Academic](minhchung/kb4_registrations.json), [sổ Finance](minhchung/kb4_fees.json).

### KB5 – Đổi đơn giá/replay

| Ảnh | Chú thích |
|---|---|
| [kb5_terminal_log.png](minhchung/kb5_terminal_log.png) | A sai 1.500.000 đ, B đúng 1.950.000 đ, replay không cộng trùng; 5/5 PASS. |
| [kb5_academic_dashboard.png](minhchung/kb5_academic_dashboard.png) | A SYNCED nhưng có cảnh báo nghiệp vụ, B QUEUED. |
| [kb5_finance_dashboard.png](minhchung/kb5_finance_dashboard.png) | Đơn giá 650.000 đ/TC; A bị cảnh báo đỏ, B đúng; 2 công nợ tổng 3.450.000 đ. |

Đối chiếu: [log KB5](minhchung/kb5_terminal.log), [lịch sử Academic](minhchung/kb5_registrations.json), [sổ Finance](minhchung/kb5_fees.json).

## 2. Dữ liệu kiểm chứng và log nguồn

- [Metadata](minhchung/metadata.json): OS, Python, publisher, queue và thời gian.
- [Assertions](minhchung/assertions.json): 27 điều kiện đạt; [CSV](minhchung/results.csv), [JSON](minhchung/results.json), [bảng đo gốc](minhchung/bang_so_lieu_thuc_te.md).
- [Queue offline](minhchung/kb4_queue_offline.json), [queue recovered](minhchung/kb4_queue_recovered.json), [event replay](minhchung/kb5_replay_event.json).
- Log tiến trình: [Academic](minhchung/academic_process.log), [Finance](minhchung/finance_process.log), [Adapter](minhchung/adapter_process.log).

## 3. Ảnh trọng tâm đề xuất cho chương 3

**Hình 3.1 – KB1:** lỗi kết nối A và B tiếp nhận, ảnh log KB1.

![KB1](minhchung/kb1_terminal_log.png)

**Hình 3.2 – KB2:** Finance HTTP 400, Academic 502 ở A; B đồng bộ sau đổi mapping.

![KB2](minhchung/kb2_terminal_log.png)

**Hình 3.3 – KB3:** độ trễ Academic A/B trong dashboard.

![KB3](minhchung/kb3_academic_dashboard.png)

**Hình 3.4 – KB4:** hàng đợi durable khi Finance ngừng, hai thông điệp persistent.

![KB4 offline](minhchung/kb4_rabbitmq_offline.png)

**Hình 3.5 – KB4:** queue về 0 sau phục hồi.

![KB4 recovered](minhchung/kb4_rabbitmq_recovered.png)

**Hình 3.6 – KB4:** Finance ghi đúng hai công nợ B.

![KB4 ledger](minhchung/kb4_finance_dashboard.png)

**Hình 3.7 – KB5:** A bị cảnh báo lệch nghiệp vụ, B tính đúng biểu phí mới.

![KB5](minhchung/kb5_finance_dashboard.png)

Số hình chỉ là đề xuất để SV1 ghép báo cáo, có thể đổi theo thứ tự thực tế.
