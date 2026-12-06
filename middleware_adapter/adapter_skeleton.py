"""
KHUNG INTEGRATION ADAPTER DÀNH CHO SINH VIÊN 2 (KỸ SƯ TÍCH HỢP - PHIÊN BẢN B)
Sinh viên 1 đã chuẩn bị sẵn Finance API (/api/v1/create-fee) hỗ trợ Idempotency (ma_giao_dich)
và tự tính học phí khi không truyền 'hoc_phi'.

Nhiệm vụ của Sinh viên 2:
1. Cài đặt thư viện `pika` và khởi chạy RabbitMQ (Docker hoặc Local).
2. Hoàn thiện hàm `publish_course_registered_event` trong `services/academic_service/version_b_publisher.py`.
3. Hoàn thiện tiến trình Consumer dưới đây để đọc Canonical Event từ `finance.tuition.queue`,
   ánh xạ sang định dạng Finance theo biến môi trường (.env) và gọi POST tới Finance Service.
"""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv

load_dotenv()


def map_canonical_to_finance_payload(canonical_event: dict[str, Any]) -> dict[str, Any]:
    """
    Ví dụ hàm ánh xạ (Translator) tại Integration Adapter:
    Đọc tên trường đích từ biến môi trường FINANCE_CREDITS_FIELD_NAME ('so_tin' hoặc 'total_credits')
    để khi Finance thay đổi cấu trúc trường dữ liệu (Kịch bản 2), Academic không cần sửa code.
    """
    credits_field = os.getenv("FINANCE_CREDITS_FIELD_NAME", "so_tin")
    data = canonical_event["data"]

    return {
        "ma_giao_dich": canonical_event["event_id"],  # Chống cộng trùng học phí (Idempotency)
        "ma_sv": data["student_id"],
        "ma_hoc_phan": data["course_code"],
        "hoc_ky": data["semester"],
        credits_field: int(data["credits"]),
        "nguon_tao": "VERSION_B_ADAPTER",
        # Lưu ý: KHÔNG gửi 'hoc_phi' -> Finance tự tra cứu CauHinhHocPhi để nhân đơn giá!
    }


if __name__ == "__main__":
    print(
        "[Adapter Skeleton] Chuyển tiếp sang dịch vụ Integration Adapter chính thức (adapter_service.py)..."
    )
    from middleware_adapter.adapter_service import start_adapter

    start_adapter()
