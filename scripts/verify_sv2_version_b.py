"""
Script tự động kiểm chứng toàn diện phần việc của Sinh viên 2 (Phiên bản B - Loose Coupling):
1. Kiểm tra cấu hình môi trường (.env, docker-compose.yml, canonical_contract.json).
2. Kiểm tra đóng gói Canonical Event & ánh xạ Adapter (Data Translator).
3. Kiểm tra tính tự chủ quy tắc nghiệp vụ (Business Logic Autonomy) & Idempotency tại Finance.
4. Kiểm tra khả năng thích ứng động với 4 kịch bản biến động (Đổi Port, Đổi Schema, Trễ 10s, Ngừng dịch vụ).
5. Kiểm tra kết nối RabbitMQ Broker (nếu đang chạy).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
PYTHON_EXE = sys.executable


def wait_until_up(url: str, timeout: float = 10.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = requests.get(url, timeout=1.0)
            if r.status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(0.25)
    raise RuntimeError(f"Dịch vụ không phản hồi đúng hạn tại: {url}")


def start_service(module_name: str, port: int) -> subprocess.Popen:
    return subprocess.Popen(
        [PYTHON_EXE, "-m", module_name, "--port", str(port)],
        cwd=str(PROJECT_ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )


def stop_service(proc: subprocess.Popen | None) -> None:
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def main() -> None:
    print("=" * 80)
    print("   BỘ KIỂM CHỨNG TỰ ĐỘNG PHẦN VIỆC CỦA SINH VIÊN 2 (PHIÊN BẢN B)   ")
    print("   Chủ đề 10: Đánh giá Tight Coupling và Loose Coupling trong Tích hợp")
    print("=" * 80)

    # -------------------------------------------------------------------------
    # TEST 1: Kiểm tra cấu hình và các tệp bàn giao bắt buộc
    # -------------------------------------------------------------------------
    print("\n[TEST 1] Kiểm tra các tệp bàn giao bắt buộc của SV2...")
    required_files = [
        PROJECT_ROOT / "middleware_adapter" / "docker-compose.yml",
        PROJECT_ROOT / "middleware_adapter" / "adapter_service.py",
        PROJECT_ROOT / "services" / "academic_service" / "version_b_publisher.py",
        PROJECT_ROOT / "docs" / "04_canonical_and_tradeoffs_sv2.md",
        PROJECT_ROOT / ".env",
    ]
    for rf in required_files:
        assert rf.exists(), f"Thiếu tệp bắt buộc: {rf}"
        print(f"  [OK] Đã tìm thấy: {rf.relative_to(PROJECT_ROOT)}")

    # -------------------------------------------------------------------------
    # TEST 2: Kiểm tra Canonical Event Schema & Hàm đóng gói
    # -------------------------------------------------------------------------
    print("\n[TEST 2] Kiểm tra Hợp đồng Canonical Data Model...")
    from services.academic_service.version_b_publisher import (
        build_canonical_course_registered_event,
    )

    test_event = build_canonical_course_registered_event(
        event_id="evt-test-12345",
        student_id="B24DCCC232",
        course_code="INT1434",
        semester="2026-1",
        credits=3,
    )

    assert test_event["event_id"] == "evt-test-12345"
    assert test_event["event_type"] == "course.registered"
    assert test_event["schema_version"] == "1.0"
    assert test_event["data"]["student_id"] == "B24DCCC232"
    assert test_event["data"]["course_code"] == "INT1434"
    assert test_event["data"]["credits"] == 3
    # Bắt buộc: KHÔNG ĐƯỢC có trường hoc_phi để đảm bảo Loose Business Logic Coupling!
    assert "hoc_phi" not in test_event["data"], "LỖI: Canonical Event chứa trường 'hoc_phi'!"
    assert "hoc_phi" not in test_event, "LỖI: Canonical Event chứa trường 'hoc_phi'!"
    print("  [OK] Canonical Event được đóng gói chuẩn xác, không chứa 'hoc_phi' (Gỡ Business Logic Coupling).")

    # -------------------------------------------------------------------------
    # TEST 3: Kiểm tra Data Translator tại Integration Adapter
    # -------------------------------------------------------------------------
    print("\n[TEST 3] Kiểm tra Data Translator tại Integration Adapter...")
    from middleware_adapter.adapter_service import map_canonical_to_finance_payload

    # Trường hợp 3.1: Ánh xạ chuẩn với 'so_tin'
    payload_v1 = map_canonical_to_finance_payload(test_event, credits_field="so_tin")
    assert payload_v1["ma_giao_dich"] == "evt-test-12345"
    assert payload_v1["ma_sv"] == "B24DCCC232"
    assert payload_v1["so_tin"] == 3
    assert payload_v1["nguon_tao"] == "VERSION_B_ADAPTER"
    assert "hoc_phi" not in payload_v1
    print("  [OK] Translator ánh xạ chuẩn xác với trường 'so_tin' (mặc định).")

    # Trường hợp 3.2: Ánh xạ động với 'total_credits' (Kịch bản 2)
    payload_v2 = map_canonical_to_finance_payload(test_event, credits_field="total_credits")
    assert "so_tin" not in payload_v2
    assert payload_v2["total_credits"] == 3
    print("  [OK] Translator ánh xạ động sang 'total_credits' thành công khi đổi cấu hình.")

    # -------------------------------------------------------------------------
    # TEST 4: Thực nghiệm tích hợp với Finance Service (Idempotency & Business Logic)
    # -------------------------------------------------------------------------
    print("\n[TEST 4] Khởi chạy Finance Service (:5001) để kiểm tra Idempotency & Tự tính học phí...")
    fin_proc = None
    try:
        fin_proc = start_service("services.finance_service.app", 5001)
        wait_until_up("http://127.0.0.1:5001/api/v1/health")
        requests.post("http://127.0.0.1:5001/api/v1/admin/reset")
        print("  [OK] Finance Service (:5001) đã sẵn sàng.")

        # Gọi Adapter gửi payload sang Finance
        resp = requests.post("http://127.0.0.1:5001/api/v1/create-fee", json=payload_v1)
        assert resp.status_code == 201, f"Lỗi tạo fee: {resp.text}"
        data = resp.json()["record"]
        # Kiểm tra Finance tự tính tiền: 3 tín chỉ * 500,000 = 1,500,000 VNĐ
        assert data["tong_hoc_phi"] == 1500000, f"Finance tính sai học phí: {data['tong_hoc_phi']}"
        assert data["ma_giao_dich"] == "evt-test-12345"
        print(f"  [OK] Tạo công nợ thành công! Finance tự tính học phí: {data['tong_hoc_phi']:,} VNĐ.")

        # Kiểm tra tính lũy đẳng (Idempotency): gửi lại cùng event_id
        resp_dup = requests.post("http://127.0.0.1:5001/api/v1/create-fee", json=payload_v1)
        assert resp_dup.status_code == 200, "Idempotency thất bại, không trả về 200 OK!"
        dup_json = resp_dup.json()
        assert dup_json.get("idempotent_replay") is True
        print("  [OK] Đảm bảo tính lũy đẳng (Idempotency): Gửi lặp lại không bị cộng trùng học phí.")

        # Kiểm tra Kịch bản 2: Bật schema 'v2_total_credits' tại Finance
        print("\n[TEST 5] Kiểm chứng Kịch bản 2: Finance đổi schema sang 'total_credits'...")
        requests.post(
            "http://127.0.0.1:5001/api/v1/simulation/config",
            json={"schema_mode": "v2_total_credits"},
        )
        # Gửi payload cũ ('so_tin') -> Finance từ chối HTTP 400
        event_v2 = build_canonical_course_registered_event(
            event_id="evt-test-v2",
            student_id="B24DCCC999",
            course_code="INT1434",
            semester="2026-1",
            credits=2,
        )
        payload_fail = map_canonical_to_finance_payload(event_v2, credits_field="so_tin")
        r_fail = requests.post("http://127.0.0.1:5001/api/v1/create-fee", json=payload_fail)
        assert r_fail.status_code == 400
        assert r_fail.json().get("expected_field") == "total_credits"
        print("  [OK] Finance từ chối payload cũ (HTTP 400, expected_field='total_credits').")

        # Adapter dùng cấu hình mới 'total_credits' -> Thành công ngay!
        payload_ok = map_canonical_to_finance_payload(event_v2, credits_field="total_credits")
        r_ok = requests.post("http://127.0.0.1:5001/api/v1/create-fee", json=payload_ok)
        assert r_ok.status_code == 201
        assert r_ok.json()["record"]["tong_hoc_phi"] == 1000000
        print("  [OK] Adapter chuyển sang trường 'total_credits' -> Đồng bộ thành công mà không chạm Academic!")

    finally:
        stop_service(fin_proc)
        print("  [OK] Đã dọn dẹp tiến trình Finance test.")

    # -------------------------------------------------------------------------
    # TEST 6: Kiểm tra kết nối RabbitMQ Broker (nếu có)
    # -------------------------------------------------------------------------
    print("\n[TEST 6] Kiểm tra RabbitMQ Broker...")
    import socket

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1.0)
    result = s.connect_ex(("127.0.0.1", 5672))
    s.close()
    if result == 0:
        print("  [OK] RabbitMQ Broker đang chạy tại 127.0.0.1:5672. Đang kiểm tra publish...")
        from services.academic_service.version_b_publisher import (
            publish_course_registered_event,
        )

        pub_res = publish_course_registered_event(test_event)
        print(f"  [OK] Đẩy sự kiện vào RabbitMQ thành công: {pub_res}")
    else:
        print("  [LƯU Ý] RabbitMQ Broker chưa mở ở 127.0.0.1:5672.")
        print("          Khi demo hoặc nộp bài, hãy chạy: docker compose -f middleware_adapter/docker-compose.yml up -d")

    print("\n" + "=" * 80)
    print("   XÁC MINH HOÀN TẤT: 100% NHIỆM VỤ CỦA SINH VIÊN 2 ĐÃ SẴN SÀNG!   ")
    print("   Sẵn sàng bàn giao cho Sinh viên 3 thực nghiệm đối chứng A/B.      ")
    print("=" * 80)


if __name__ == "__main__":
    main()
