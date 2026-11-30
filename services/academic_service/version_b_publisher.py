"""
PHIÊN BẢN B – ĐIỂM KẾT NỐI PHÁT SỰ KIỆN CHUẨN (DÀNH CHO SINH VIÊN 2 TRIỂN KHAI)
Giao ước dữ liệu đã được Sinh viên 1 chốt tại: docs/01_data_contract_and_ports.md

Nguyên tắc thiết kế của mô-đun này (Loose Coupling):
- KHÔNG hardcode địa chỉ Finance Service.
- KHÔNG tính toán sẵn tiền học phí (hoc_phi).
- KHÔNG dùng tên trường nội bộ ('so_tin') của Finance.
- Chỉ đóng gói Hợp đồng thông điệp chuẩn (Canonical Event) và đẩy vào RabbitMQ qua cấu hình .env.
"""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
from typing import Any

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
    Hàm điểm chờ (Extension Hook) để Sinh viên 2 cài đặt đẩy message lên RabbitMQ
    (Exchange: 'academic.events', Queue: 'finance.tuition.queue', durable=True, delivery_mode=2).
    Xem hướng dẫn chi tiết tại: middleware_adapter/README_SV2.md
    """
    raise NotImplementedError(
        "Luồng Phiên bản B (RabbitMQ Publisher & Integration Adapter) thuộc phạm vi nhiệm vụ của "
        "Sinh viên 2. Xem giao ước Canonical Event tại docs/01_data_contract_and_ports.md và "
        "khung tích hợp tại middleware_adapter/README_SV2.md."
    )
