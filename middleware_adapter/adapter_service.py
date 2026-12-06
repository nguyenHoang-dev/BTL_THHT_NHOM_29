"""
INTEGRATION ADAPTER SERVICE – PHIÊN BẢN B (LOOSE COUPLING)
Tác giả: Sinh viên 2 (Kỹ sư Tích hợp & Middleware)
Học phần: Nhập môn Tích hợp Hệ thống – Chủ đề 10

Vai trò cốt lõi của Adapter:
1. Consumer: Nhận Canonical Event bền vững từ RabbitMQ ('finance.tuition.queue').
2. Data Translator: Đọc cấu hình động từ .env (FINANCE_CREDITS_FIELD_NAME),
   chuyển đổi cấu trúc từ Canonical Event sang payload riêng của Finance Service.
3. HTTP Caller & Fault Tolerance: Gửi POST sang FINANCE_TARGET_URL với cơ chế:
   - Manual ACK (chỉ ack khi Finance đã ghi nhận công nợ).
   - Idempotency qua 'ma_giao_dich' (lấy từ event_id).
   - Tự động nack(requeue=True) khi Finance sập / đổi cổng / timeout (Kịch bản 1, 3, 4).
   - Tự động reload cấu hình (.env) mỗi lần xử lý để hỗ trợ runtime adaptation (Kịch bản 1 & 2).
"""

from __future__ import annotations

import json
import logging
import os
import signal
import sys
import time
from typing import Any

from dotenv import load_dotenv
import pika
import requests

# Cấu hình logging chuyên nghiệp cho Integration Adapter
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [Adapter-B] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("IntegrationAdapter")


def get_adapter_config() -> dict[str, Any]:
    """Đọc cấu hình động từ .env (hỗ trợ override nóng khi có thay đổi)."""
    load_dotenv(override=True)
    return {
        "rabbitmq_host": os.getenv("RABBITMQ_HOST", "127.0.0.1"),
        "rabbitmq_port": int(os.getenv("RABBITMQ_PORT", "5672")),
        "rabbitmq_user": os.getenv("RABBITMQ_USER", "guest"),
        "rabbitmq_pass": os.getenv("RABBITMQ_PASS", "guest"),
        "exchange_name": os.getenv("RABBITMQ_EXCHANGE", "academic.events"),
        "routing_key": os.getenv("RABBITMQ_ROUTING_KEY", "course.registered"),
        "queue_name": os.getenv("RABBITMQ_QUEUE", "finance.tuition.queue"),
        "finance_target_url": os.getenv(
            "FINANCE_TARGET_URL", "http://127.0.0.1:5001/api/v1/create-fee"
        ),
        "finance_credits_field": os.getenv("FINANCE_CREDITS_FIELD_NAME", "so_tin"),
    }


def map_canonical_to_finance_payload(
    canonical_event: dict[str, Any], credits_field: str
) -> dict[str, Any]:
    """
    Data Translator: Ánh xạ từ Canonical Event sang Schema của Finance.
    - Gỡ Schema Coupling: Dùng credits_field từ cấu hình (.env) thay vì cố định 'so_tin'.
    - Gỡ Business Logic Coupling: KHÔNG gửi trường 'hoc_phi' để Finance tự tra cứu và tính!
    - Đảm bảo Idempotency: Gán ma_giao_dich = event_id.
    """
    data = canonical_event.get("data", {})
    return {
        "ma_giao_dich": str(canonical_event.get("event_id")),
        "ma_sv": str(data.get("student_id")),
        "ma_hoc_phan": str(data.get("course_code")),
        "hoc_ky": str(data.get("semester")),
        credits_field: int(data.get("credits", 0)),
        "nguon_tao": "VERSION_B_ADAPTER",
    }


def process_message(
    ch: pika.adapters.blocking_connection.BlockingChannel,
    method: pika.spec.Basic.Deliver,
    properties: pika.BasicProperties,
    body: bytes,
) -> None:
    """
    Callback xử lý thông điệp nhận từ RabbitMQ Broker:
    1. Parse JSON Canonical Event.
    2. Đọc cấu hình .env mới nhất (Location & Schema decoupling).
    3. Ánh xạ dữ liệu sang Finance Schema.
    4. Gọi HTTP POST sang Finance Service.
    5. Quản lý ACK / NACK an toàn.
    """
    delivery_tag = method.delivery_tag
    config = get_adapter_config()

    try:
        raw_text = body.decode("utf-8")
        canonical_event = json.loads(raw_text)
    except Exception as exc:
        logger.error(f"Thông điệp không đúng định dạng JSON chuẩn. Loại bỏ: {exc}")
        # Message hỏng không thể parse -> reject không requeue để tránh kẹt hàng đợi
        ch.basic_reject(delivery_tag=delivery_tag, requeue=False)
        return

    event_id = canonical_event.get("event_id")
    correlation_id = canonical_event.get("correlation_id") or properties.correlation_id or event_id
    data = canonical_event.get("data", {})

    logger.info(
        f"--- BẮT ĐẦU XỬ LÝ SỰ KIỆN CANONICAL --- [Event: {event_id}] [Correlation: {correlation_id}]"
    )
    logger.info(
        f"Dữ liệu gốc: SV={data.get('student_id')} | Môn={data.get('course_code')} | Tín chỉ={data.get('credits')}"
    )

    # Bước 1: Translator - Ánh xạ hợp đồng dữ liệu
    credits_field = config["finance_credits_field"]
    finance_payload = map_canonical_to_finance_payload(canonical_event, credits_field)
    finance_url = config["finance_target_url"]

    logger.info(
        f"Ánh xạ sang Finance Payload (field '{credits_field}'): {json.dumps(finance_payload, ensure_ascii=False)}"
    )
    logger.info(f"Đang gọi HTTP POST tới Finance: {finance_url} ...")

    # Bước 2: Gọi HTTP sang Finance Service kèm xử lý chịu lỗi
    try:
        resp = requests.post(
            finance_url,
            json=finance_payload,
            timeout=25.0,  # Hỗ trợ Kịch bản 3 khi Finance trễ 10s
            headers={"X-Correlation-ID": str(correlation_id)},
        )

        # Trường hợp A: Thành công (HTTP 200 hoặc 201)
        if resp.status_code in (200, 201):
            res_json = resp.json()
            is_replay = res_json.get("idempotent_replay", False)
            if is_replay:
                logger.info(
                    f"Finance phản hồi IDEMPOTENT REPLAY (HTTP {resp.status_code}): Giao dịch {event_id} đã được tạo trước đó, không cộng trùng!"
                )
            else:
                record = res_json.get("record", {})
                logger.info(
                    f"Tạo công nợ THÀNH CÔNG tại Finance (HTTP {resp.status_code}): "
                    f"ID={record.get('id')} | Học phí={record.get('tong_hoc_phi'):,}đ | SV={record.get('ma_sv')}"
                )

            # Xác nhận hoàn tất thành công -> gửi Manual ACK
            ch.basic_ack(delivery_tag=delivery_tag)
            logger.info(f"Đã gửi ACK cho RabbitMQ. Hoàn thành sự kiện {event_id}.\n")
            return

        # Trường hợp B: Lỗi Schema / Thiếu trường (HTTP 400 - Kịch bản 2 khi Finance đổi schema)
        if resp.status_code == 400:
            err_data = {}
            try:
                err_data = resp.json()
            except Exception:
                pass

            expected_field = err_data.get("expected_field")
            logger.warning(
                f"[LỆCH SCHEMA] Finance từ chối (HTTP 400): {err_data.get('detail')} "
                f"(Kỳ vọng trường: '{expected_field}', Đang gửi: '{credits_field}')."
            )
            logger.warning(
                "Đang giữ thông điệp trong hàng đợi (NACK requeue=True). "
                f"Vui lòng cập nhật FINANCE_CREDITS_FIELD_NAME={expected_field or 'total_credits'} trong file .env để đồng bộ!"
            )
            time.sleep(3)
            ch.basic_nack(delivery_tag=delivery_tag, requeue=True)
            return

        # Trường hợp C: Finance tạm ngừng phục vụ (HTTP 503 / 502 / 500)
        logger.warning(
            f"Finance phản hồi mã lỗi HTTP {resp.status_code}: {resp.text}. "
            "Tạm thời giữ thông điệp trong hàng đợi (requeue=True)..."
        )
        time.sleep(3)
        ch.basic_nack(delivery_tag=delivery_tag, requeue=True)

    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as exc:
        # Trường hợp D: Finance bị tắt hẳn hoặc đổi cổng mà chưa cập nhật .env (Kịch bản 1 & 4)
        logger.warning(
            f"[MẤT KẾT NỐI FINANCE] Không thể kết nối tới {finance_url} ({type(exc).__name__}). "
            "Dịch vụ Finance có thể đang tắt hoặc vừa đổi cổng. Giữ thông điệp lại trong hàng đợi (requeue=True)..."
        )
        time.sleep(3)
        ch.basic_nack(delivery_tag=delivery_tag, requeue=True)
    except Exception as exc:
        logger.error(f"[LỖI BẤT NGỜ] Lỗi ngoại lệ khi xử lý thông điệp: {exc}. Requeue=True...")
        time.sleep(3)
        ch.basic_nack(delivery_tag=delivery_tag, requeue=True)


def start_adapter() -> None:
    """Khởi động tiến trình Integration Adapter Worker."""
    config = get_adapter_config()

    print("=" * 75)
    print("   HỆ THỐNG INTEGRATION ADAPTER (PHIÊN BẢN B - LOOSE COUPLING)   ")
    print("   Thành viên phụ trách: Sinh viên 2 (Kỹ sư Tích hợp Middleware)  ")
    print("=" * 75)
    print(f" • RabbitMQ Broker  : {config['rabbitmq_host']}:{config['rabbitmq_port']}")
    print(f" • Exchange         : {config['exchange_name']} (type: direct, durable: True)")
    print(f" • Queue            : {config['queue_name']} (durable: True)")
    print(f" • Routing Key      : {config['routing_key']}")
    print(f" • Target Finance   : {config['finance_target_url']}")
    print(f" • Mapping Field    : {config['finance_credits_field']}")
    print("=" * 75)
    print("[Adapter] Đang kết nối tới RabbitMQ Broker...")

    credentials = pika.PlainCredentials(config["rabbitmq_user"], config["rabbitmq_pass"])
    parameters = pika.ConnectionParameters(
        host=config["rabbitmq_host"],
        port=config["rabbitmq_port"],
        credentials=credentials,
        heartbeat=60,
        connection_attempts=5,
        retry_delay=2,
    )

    try:
        connection = pika.BlockingConnection(parameters)
        channel = connection.channel()

        # Khai báo cấu trúc Exchange & Queue tương ứng
        channel.exchange_declare(
            exchange=config["exchange_name"],
            exchange_type="direct",
            durable=True,
        )
        channel.queue_declare(
            queue=config["queue_name"],
            durable=True,
        )
        channel.queue_bind(
            exchange=config["exchange_name"],
            queue=config["queue_name"],
            routing_key=config["routing_key"],
        )

        # Cấu hình Fair Dispatch (chỉ nhận 1 message tại một thời điểm)
        channel.basic_qos(prefetch_count=1)

        # Đăng ký nhận thông điệp với Manual ACK (auto_ack=False)
        channel.basic_consume(
            queue=config["queue_name"],
            on_message_callback=process_message,
            auto_ack=False,
        )

        print("[Adapter] Sẵn sàng lắng nghe sự kiện đăng ký học phần từ RabbitMQ.")
        print("[Adapter] Nhấn Ctrl+C để dừng an toàn.\n")

        # Xử lý ngắt tín hiệu graceful shutdown
        def handle_shutdown(signum, frame):
            print("\n[Adapter] Đang nhận lệnh dừng tiến trình...")
            try:
                channel.stop_consuming()
                connection.close()
            except Exception:
                pass
            print("[Adapter] Đã ngắt kết nối an toàn với Broker. Tạm biệt!")
            sys.exit(0)

        signal.signal(signal.SIGINT, handle_shutdown)
        signal.signal(signal.SIGTERM, handle_shutdown)

        channel.start_consuming()

    except pika.exceptions.AMQPConnectionError as exc:
        logger.error(
            f"Không thể kết nối tới RabbitMQ Broker tại {config['rabbitmq_host']}:{config['rabbitmq_port']}. "
            f"Vui lòng đảm bảo RabbitMQ container đang chạy (docker compose up -d)! Chi tiết: {exc}"
        )
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n[Adapter] Dừng tiến trình bởi người dùng.")
        sys.exit(0)


if __name__ == "__main__":
    start_adapter()
