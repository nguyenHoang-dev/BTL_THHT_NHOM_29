# Kết quả đo thực tế – run_20261206_173757_780917

Publisher: QA override

| Kịch bản | Bản | HTTP | latency_ms | client_ms | Finance HTTP | Lỗi |
|---|---|---|---|---|---|---|
| kb0 | A | 201 | 43.02 | 82.82 | 201 | — |
| kb0 | B | 202 | 159.82 | 285.68 | — | — |
| kb1 | A | 502 | 1.29 | 27.09 | — | ConnectionRefusedError / ConnectionError |
| kb1 | B | 202 | 46.81 | 113.39 | — | — |
| kb2 | A | 502 | 2.62 | 65.64 | 400 | KeyError: 'total_credits' |
| kb2 | B | 202 | 156.07 | 277.37 | — | — |
| kb3 | A | 201 | 10146.23 | 10419.3 | 201 | — |
| kb3 | B | 202 | 269.58 | 664.19 | — | — |
| kb4 | A | 502 | 0.98 | 9.04 | — | ConnectionRefusedError / ConnectionError |
| kb4 | A | 502 | 6.56 | 17.13 | — | ConnectionRefusedError / ConnectionError |
| kb4 | B | 202 | 15.42 | 22.38 | — | — |
| kb4 | B | 202 | 13.45 | 19.25 | — | — |
| kb5 | A | 201 | 5.15 | 10.72 | 201 | — |
| kb5 | B | 202 | 25.17 | 34.79 | — | — |

## Kiểm chứng
- kb0: PASS — A  HTTP 201
- kb0: PASS — B  HTTP 202
- kb0: PASS — 2 công nợ 1.500.000
- kb1: PASS — A  HTTP 502
- kb1: PASS — A ConnectionError
- kb1: PASS — B  HTTP 202
- kb1: PASS — B đồng bộ sau đổi URL
- kb2: PASS — A  HTTP 502
- kb2: PASS — Finance HTTP 400 / KeyError
- kb2: PASS — B  HTTP 202
- kb2: PASS — B đồng bộ sau đổi mapping
- kb3: PASS — A  HTTP 201
- kb3: PASS — B  HTTP 202
- kb3: PASS — A >= 10s
- kb3: PASS — B nhanh hơn A
- kb3: PASS — B cuối cùng ghi sổ
- kb4: PASS — A 1 HTTP 502
- kb4: PASS — A 2 HTTP 502
- kb4: PASS — B 1 HTTP 202
- kb4: PASS — B 2 HTTP 202
- kb4: PASS — 2 thông điệp (ready + unacked), durable
- kb4: PASS — Chỉ 2 giao dịch B được phục hồi
- kb5: PASS — A  HTTP 201
- kb5: PASS — B  HTTP 202
- kb5: PASS — A sai 1.500.000 và cảnh báo
- kb5: PASS — B đúng 1.950.000
- kb5: PASS — Replay cùng event_id không cộng trùng