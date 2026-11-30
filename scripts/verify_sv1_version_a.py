"""
Script tự động kiểm chứng toàn diện phần việc của Sinh viên 1:
- Khởi chạy thực tế Academic Service (Port 5000) & Finance Service (Port 5001 / 5002).
- Kiểm tra luồng chuẩn Phiên bản A (Tight Coupling) + 5 chiều phụ thuộc + 4 kịch bản biến động.
- Kiểm tra tính sẵn sàng của Finance API (Idempotency & tự tính học phí) cho Phiên bản B của SV2.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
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
    raise RuntimeError(f"Service did not become healthy in time: {url}")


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
    acad_proc = None
    fin_proc = None
    try:
        print("=== [1] KHỞI CHẠY ACADEMIC (:5000) & FINANCE (:5001) ===")
        acad_proc = start_service("services.academic_service.app", 5000)
        fin_proc = start_service("services.finance_service.app", 5001)
        wait_until_up("http://127.0.0.1:5000/api/v1/health")
        wait_until_up("http://127.0.0.1:5001/api/v1/health")

        requests.post("http://127.0.0.1:5000/api/v1/admin/reset", timeout=5)
        requests.post("http://127.0.0.1:5001/api/v1/admin/reset", timeout=5)

        print("\n=== [2] KIỂM TRA LUỒNG CHUẨN PHIÊN BẢN A (NORMAL FLOW) ===")
        r = requests.post(
            "http://127.0.0.1:5000/api/v1/version-a/register",
            json={"ma_sv": "B24DCCC232", "ma_hoc_phan": "INT1434"},
            timeout=5,
        )
        assert r.status_code == 201, f"Expected 201, got {r.status_code}: {r.text}"
        body = r.json()
        assert body["status"] == "SUCCESS"
        assert body["coupling_trace"]["sent_payload"]["hoc_phi"] == 1_500_000
        print(f" -> OK! Đăng ký thành công (Latency: {body['latency_ms']} ms, Học phí: 1,500,000đ)")

        print("\n=== [3] KIỂM TRA BUSINESS LOGIC COUPLING (FINANCE ĐỔI ĐƠN GIÁ -> 650.000đ/TC) ===")
        requests.post(
            "http://127.0.0.1:5001/api/v1/pricing",
            json={"don_gia_tin_chi": 650_000},
            timeout=5,
        )
        r = requests.post(
            "http://127.0.0.1:5000/api/v1/version-a/register",
            json={"ma_sv": "B24DCCC105", "ma_hoc_phan": "INT1408"},
            timeout=5,
        )
        assert r.status_code == 201
        fin_rec = r.json()["coupling_trace"]["finance_response"]["record"]
        assert fin_rec["tong_hoc_phi"] == 1_500_000  # Bị tính sai theo giá cũ cứng ở Academic!
        assert fin_rec["canh_bao_nghiep_vu"] is not None
        print(f" -> OK! Phát hiện lệch nghiệp vụ: {fin_rec['canh_bao_nghiep_vu']}")

        print("\n=== [4] KỊCH BẢN 2: ĐỔI CẤU TRÚC DỮ LIỆU ('so_tin' -> 'total_credits') ===")
        requests.post(
            "http://127.0.0.1:5001/api/v1/simulation/config",
            json={"schema_mode": "v2_total_credits"},
            timeout=5,
        )
        r = requests.post(
            "http://127.0.0.1:5000/api/v1/version-a/register",
            json={"ma_sv": "B24DCCC232", "so_tin": 3},
            timeout=5,
        )
        assert r.status_code == 502
        err_data = r.json()
        assert "total_credits" in err_data["error_type"]
        print(f" -> OK! Phiên bản A gãy luồng đúng dự kiến: {err_data['error_message']}")

        print("\n=== [5] KỊCH BẢN 3: TĂNG ĐỘ TRỄ PHẢN HỒI TẠI FINANCE (DELAY GIẢ LẬP) ===")
        requests.post(
            "http://127.0.0.1:5001/api/v1/simulation/config",
            json={"schema_mode": "v1_so_tin", "delay_seconds": 2.0},
            timeout=5,
        )
        r = requests.post(
            "http://127.0.0.1:5000/api/v1/version-a/register",
            json={"ma_sv": "B24DCCN088", "so_tin": 2},
            timeout=10,
        )
        assert r.status_code == 201
        latency = r.json()["latency_ms"]
        assert latency >= 2000.0, f"Expected >= 2000ms blocking latency, got {latency}"
        print(f" -> OK! Academic bị treo đồng bộ đúng bằng độ trễ của Finance: {latency} ms")

        print("\n=== [6] KIỂM TRA SẴN SÀNG CHO PHIÊN BẢN B (IDEMPOTENCY & TỰ TÍNH PHÍ TẠI FINANCE) ===")
        requests.post(
            "http://127.0.0.1:5001/api/v1/simulation/config",
            json={"delay_seconds": 0.0},
            timeout=5,
        )
        adapter_payload = {
            "ma_giao_dich": "evt-demo-idempotent-001",
            "ma_sv": "B24DCCC232",
            "ma_hoc_phan": "INT1450",
            "hoc_ky": "2026-1",
            "so_tin": 4,
            "nguon_tao": "VERSION_B_ADAPTER",
        }
        r1 = requests.post("http://127.0.0.1:5001/api/v1/create-fee", json=adapter_payload, timeout=5)
        r2 = requests.post("http://127.0.0.1:5001/api/v1/create-fee", json=adapter_payload, timeout=5)
        assert r1.status_code == 201 and r1.json()["record"]["tong_hoc_phi"] == 4 * 650_000
        assert r2.status_code == 200 and r2.json()["idempotent_replay"] is True
        print(" -> OK! Finance tự tính đúng 2,600,000đ (4 TC * 650k) và chống cộng trùng Idempotency!")

        print("\n=== [7] KỊCH BẢN 1 & 4: FINANCE TẮT CỔNG 5001 / ĐỔI SANG CỔNG 5002 ===")
        stop_service(fin_proc)
        fin_proc = start_service("services.finance_service.app", 5002)
        wait_until_up("http://127.0.0.1:5002/api/v1/health")

        r = requests.post(
            "http://127.0.0.1:5000/api/v1/version-a/register",
            json={"ma_sv": "B24DCCC232", "so_tin": 3},
            timeout=5,
        )
        assert r.status_code == 502
        assert "ConnectionRefusedError" in r.json()["error_type"]
        print(f" -> OK! Khi Finance đổi sang Port 5002, Phiên bản A lỗi kết nối: {r.json()['error_type']}")

        # Đặt lại dữ liệu sạch sẽ để sẵn sàng cho người dùng chạy Demo
        requests.post("http://127.0.0.1:5000/api/v1/admin/reset", timeout=5)
        requests.post("http://127.0.0.1:5002/api/v1/admin/reset", timeout=5)
        print("\n✅ TẤT CẢ BÀI KIỂM CHỨNG CỦA SINH VIÊN 1 ĐỀU VƯỢT QUA THÀNH CÔNG!")
    finally:
        stop_service(acad_proc)
        stop_service(fin_proc)


if __name__ == "__main__":
    main()
