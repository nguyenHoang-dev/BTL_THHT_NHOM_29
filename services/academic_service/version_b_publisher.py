"""
PHIÊN BẢN B – ĐIỂM KẾT NỐI PHÁT SỰ KIỆN CHUẨN (HOÀN THIỆN BỞI SINH VIÊN 2)
Giao ước dữ liệu đã được Sinh viên 1 chốt tại: docs/01_data_contract_and_ports.md

Nguyên tắc thiết kế của mô-đun này (Loose Coupling):
- KHÔNG hardcode địa chỉ Finance Service.
- KHÔNG tính toán sẵn tiền học phí (hoc_phi).
- KHÔNG dùng tên trường nội bộ ('so_tin') của Finance.
- Đọc cấu hình RabbitMQ từ .env để gỡ Location Coupling.
- Đẩy Hợp đồng thông điệp chuẩn (Canonical Event) với durable=True & delivery_mode=2 (lưu đĩa)
  để gỡ Temporal Coupling.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone, timedelta
from typing import Any

from dotenv import load_dotenv
import pika

VN_TZ = timezone(timedelta(hours=7))


def build_canonical_course_registered_event(
    *,
    event_id: str,
    student_id: str,
    course_code: str,
    semester: str,
    credits: int,
) -> dict[str, Any]:
    """Đóng gói thông điệp chuẩn Canonical Data Model cho sự kiện đăng ký học phần."""
    return {
        "event_id": event_id,
        "event_type": "course.registered",
        "schema_version": "1.0",
        "timestamp": datetime.now(VN_TZ).isoformat(),
        "correlation_id": event_id,
        "data": {
            "student_id": student_id,
            "course_code": course_code,
            "semester": semester,
            "credits": credits,
        },
    }


def publish_course_registered_event(canonical_event: dict[str, Any]) -> dict[str, Any]:
    """
    Xuất bản Canonical Event lên RabbitMQ Broker (Phiên bản B - Loose Coupling):
    1. Đọc thông tin kết nối từ biến môi trường (.env).
    2. Khai báo Exchange bền vững ('academic.events', direct, durable=True).
    3. Khai báo Queue bền vững ('finance.tuition.queue', durable=True).
    4. Bind Queue vào Exchange với routing_key ('course.registered').
    5. Đẩy message JSON với thuộc tính lưu đĩa (delivery_mode=2, content_type='application/json').
    6. Đóng kết nối an toàn và trả về metadata xác nhận.
    """
    load_dotenv(override=False)

    host = os.getenv("RABBITMQ_HOST", "127.0.0.1")
    port = int(os.getenv("RABBITMQ_PORT", "5672"))
    user = os.getenv("RABBITMQ_USER", "guest")
    password = os.getenv("RABBITMQ_PASS", "guest")
    exchange_name = os.getenv("RABBITMQ_EXCHANGE", "academic.events")
    routing_key = os.getenv("RABBITMQ_ROUTING_KEY", "course.registered")
    queue_name = os.getenv("RABBITMQ_QUEUE", "finance.tuition.queue")

    credentials = pika.PlainCredentials(user, password)
    parameters = pika.ConnectionParameters(
        host=host,
        port=port,
        credentials=credentials,
        connection_attempts=3,
        retry_delay=1,
    )

    connection = pika.BlockingConnection(parameters)
    try:
        channel = connection.channel()

        # 1. Khai báo Exchange bền vững (Durable Direct Exchange)
        channel.exchange_declare(
            exchange=exchange_name,
            exchange_type="direct",
            durable=True,
        )

        # 2. Khai báo Queue bền vững (Durable Queue)
        channel.queue_declare(
            queue=queue_name,
            durable=True,
        )

        # 3. Ràng buộc Queue với Exchange bằng Routing Key
        channel.queue_bind(
            exchange=exchange_name,
            queue=queue_name,
            routing_key=routing_key,
        )

        # 4. Thuộc tính thông điệp bền vững: delivery_mode=2 (Persistent Message)
        properties = pika.BasicProperties(
            delivery_mode=2,
            content_type="application/json",
            content_encoding="utf-8",
            message_id=str(canonical_event.get("event_id")),
            correlation_id=str(canonical_event.get("correlation_id") or canonical_event.get("event_id")),
            timestamp=int(datetime.now().timestamp()),
        )

        payload_bytes = json.dumps(canonical_event, ensure_ascii=False).encode("utf-8")

        channel.basic_publish(
            exchange=exchange_name,
            routing_key=routing_key,
            body=payload_bytes,
            properties=properties,
        )

        return {
            "broker": f"{host}:{port}",
            "exchange": exchange_name,
            "queue": queue_name,
            "routing_key": routing_key,
            "persistent": True,
            "event_id": canonical_event.get("event_id"),
        }
    finally:
        if connection.is_open:
            connection.close()
