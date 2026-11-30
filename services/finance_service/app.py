"""
Finance Service (Hệ thống Tài chính) - Chủ đề 10: Đánh giá Tight & Loose Coupling.
Người thực hiện: Sinh viên 1 (Nhóm trưởng - Kiến trúc & Phiên bản A).

Chức năng chính:
1. Cung cấp API POST /api/v1/create-fee để khởi tạo công nợ học phí sinh viên.
2. Quản lý quy tắc nghiệp vụ đơn giá tín chỉ (CauHinhHocPhi) và kiểm tra Idempotency (ma_giao_dich).
3. Tích hợp Bộ điều khiển giả lập biến động (Fault / Change Injection) phục vụ thực nghiệm 4 kịch bản:
   - Kịch bản 1: Đổi địa chỉ đích (Chạy ở cổng 5002 thay vì 5001 qua --port 5002 hoặc FINANCE_PORT=5002).
   - Kịch bản 2: Đổi cấu trúc trường dữ liệu (Đổi trường bắt buộc 'so_tin' -> 'total_credits').
   - Kịch bản 3: Tăng độ trễ phản hồi (Chèn time.sleep(delay_seconds), ví dụ 10 giây).
   - Kịch bản 4: Thay đổi trạng thái dịch vụ (Tắt hẳn tiến trình Finance hoặc bật cờ simulate_down).
"""

from __future__ import annotations

import argparse
import os
import time
from typing import Any

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from services.finance_service.db import (
    DEFAULT_SEMESTER,
    clear_tuition_fees,
    find_by_transaction_id,
    get_unit_price,
    init_finance_db,
    insert_tuition_fee,
    list_tuition_fees,
    update_unit_price,
)

load_dotenv()


def create_finance_app(db_path=None) -> Flask:
    app = Flask(__name__, template_folder="templates")
    app.config["DB_PATH"] = db_path
    app.config["ACTIVE_PORT"] = int(os.getenv("FINANCE_PORT", "5001"))

    # Trạng thái giả lập biến động phục vụ thực nghiệm đối chứng A vs B
    app.config["SIMULATION"] = {
        # "v1_so_tin": nhận trường 'so_tin' (mặc định)
        # "v2_total_credits": Kịch bản 2 - bắt buộc trường 'total_credits' thay cho 'so_tin'
        "schema_mode": os.getenv("FINANCE_SCHEMA_MODE", "v1_so_tin"),
        # Kịch bản 3 - độ trễ giả lập (giây), ví dụ 10.0
        "delay_seconds": float(os.getenv("FINANCE_DELAY_SECONDS", "0")),
        # Kịch bản 4 (tùy chọn giả lập qua API bên cạnh việc tắt hẳn tiến trình)
        "simulate_down": os.getenv("FINANCE_SIMULATE_DOWN", "false").lower() == "true",
    }

    init_finance_db(db_path)

    @app.get("/")
    def dashboard():
        sim = app.config["SIMULATION"]
        fees = list_tuition_fees(limit=50, db_path=app.config["DB_PATH"])
        unit_price = get_unit_price(DEFAULT_SEMESTER, db_path=app.config["DB_PATH"])
        total_debt = sum(item["tong_hoc_phi"] for item in fees)
        return render_template(
            "finance_dashboard.html",
            port=app.config["ACTIVE_PORT"],
            simulation=sim,
            unit_price=unit_price,
            semester=DEFAULT_SEMESTER,
            fees=fees,
            total_debt=total_debt,
        )

    @app.get("/api/v1/health")
    def health():
        sim = app.config["SIMULATION"]
        if sim["simulate_down"]:
            return (
                jsonify(
                    {
                        "status": "DOWN",
                        "message": "Finance Service đang ở trạng thái ngừng hoạt động (Simulated Offline).",
                    }
                ),
                503,
            )
        return jsonify(
            {
                "service": "finance_service",
                "status": "UP",
                "port": app.config["ACTIVE_PORT"],
                "unit_price_vnd": get_unit_price(
                    DEFAULT_SEMESTER, db_path=app.config["DB_PATH"]
                ),
                "simulation": sim,
            }
        )

    @app.post("/api/v1/create-fee")
    def create_fee():
        """
        API khởi tạo công nợ học phí.
        - Phiên bản A gọi trực tiếp với payload: {ma_sv, ma_hoc_phan, hoc_ky, so_tin, hoc_phi}
        - Phiên bản B gọi qua Integration Adapter: {ma_giao_dich, ma_sv, ma_hoc_phan, hoc_ky, so_tin/total_credits}
        """
        sim: dict[str, Any] = app.config["SIMULATION"]

        # Kịch bản 4 (chế độ giả lập ngừng dịch vụ)
        if sim["simulate_down"]:
            return (
                jsonify(
                    {
                        "error": "ServiceUnavailable",
                        "detail": "Finance Service hiện đang bảo trì / ngừng hoạt động.",
                    }
                ),
                503,
            )

        # Kịch bản 3: Tăng độ trễ phản hồi (ví dụ time.sleep(10))
        delay = float(sim.get("delay_seconds", 0))
        if delay > 0:
            time.sleep(delay)

        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return (
                jsonify(
                    {
                        "error": "InvalidJSON",
                        "detail": "Payload gửi sang Finance phải là đối tượng JSON hợp lệ.",
                    }
                ),
                400,
            )

        ma_sv = str(payload.get("ma_sv", "")).strip()
        if not ma_sv:
            return (
                jsonify(
                    {
                        "error": "MissingField",
                        "detail": "Thiếu trường bắt buộc 'ma_sv'.",
                    }
                ),
                400,
            )

        # Kịch bản 2: Kiểm tra phụ thuộc cấu trúc dữ liệu (Schema Coupling)
        schema_mode = sim.get("schema_mode", "v1_so_tin")
        required_credit_field = (
            "total_credits" if schema_mode == "v2_total_credits" else "so_tin"
        )

        if required_credit_field not in payload:
            return (
                jsonify(
                    {
                        "error": f"KeyError: '{required_credit_field}'",
                        "expected_field": required_credit_field,
                        "received_fields": list(payload.keys()),
                        "detail": (
                            f"Finance Service yêu cầu trường '{required_credit_field}' "
                            f"(chế độ schema hiện tại: {schema_mode}). "
                            "Gói tin gửi lên không tương thích cấu trúc dữ liệu!"
                        ),
                    }
                ),
                400,
            )

        try:
            so_tin_chi = int(payload[required_credit_field])
            if so_tin_chi <= 0:
                raise ValueError("Số tín chỉ phải > 0")
        except (TypeError, ValueError):
            return (
                jsonify(
                    {
                        "error": "InvalidFieldType",
                        "detail": f"Trường '{required_credit_field}' phải là số nguyên dương.",
                    }
                ),
                400,
            )

        hoc_ky = str(payload.get("hoc_ky") or DEFAULT_SEMESTER).strip()
        ma_hoc_phan = payload.get("ma_hoc_phan")
        ma_giao_dich = payload.get("ma_giao_dich")
        nguon_tao = str(payload.get("nguon_tao") or "VERSION_A_DIRECT")

        # Đảm bảo tính lũy đẳng (Idempotency) cho Phiên bản B khi gửi lặp thông điệp
        if ma_giao_dich:
            existing = find_by_transaction_id(
                str(ma_giao_dich), db_path=app.config["DB_PATH"]
            )
            if existing:
                return (
                    jsonify(
                        {
                            "message": "Giao dịch đã được xử lý trước đó (Idempotent Replay).",
                            "idempotent_replay": True,
                            "record": existing,
                        }
                    ),
                    200,
                )

        # Quy tắc nghiệp vụ tính học phí chính thức tại Finance Service
        don_gia_chuan = get_unit_price(hoc_ky, db_path=app.config["DB_PATH"])
        hoc_phi_chuan = so_tin_chi * don_gia_chuan
        canh_bao_nghiep_vu = None

        if "hoc_phi" in payload and payload["hoc_phi"] is not None:
            # Phiên bản A: Academic tự tính sẵn hoc_phi và áp đặt sang Finance (Business Logic Coupling)
            tong_hoc_phi = int(payload["hoc_phi"])
            don_gia_ap_dung = tong_hoc_phi // so_tin_chi
            if tong_hoc_phi != hoc_phi_chuan:
                canh_bao_nghiep_vu = (
                    f"Lệch quy tắc nghiệp vụ! Nguồn gửi tự tính {tong_hoc_phi:,}đ "
                    f"nhưng biểu phí Finance hiện hành là {hoc_phi_chuan:,}đ "
                    f"({don_gia_chuan:,}đ/TC)."
                )
        else:
            # Phiên bản B: Nguồn chỉ gửi số tín chỉ, Finance tự tính công nợ chuẩn xác
            tong_hoc_phi = hoc_phi_chuan
            don_gia_ap_dung = don_gia_chuan

        record = insert_tuition_fee(
            ma_giao_dich=str(ma_giao_dich) if ma_giao_dich else None,
            ma_sv=ma_sv,
            ma_hoc_phan=str(ma_hoc_phan) if ma_hoc_phan else None,
            hoc_ky=hoc_ky,
            so_tin_chi=so_tin_chi,
            don_gia_ap_dung=don_gia_ap_dung,
            tong_hoc_phi=tong_hoc_phi,
            canh_bao_nghiep_vu=canh_bao_nghiep_vu,
            nguon_tao=nguon_tao,
            db_path=app.config["DB_PATH"],
        )

        return (
            jsonify(
                {
                    "message": "Khởi tạo công nợ học phí thành công.",
                    "idempotent_replay": False,
                    "applied_delay_seconds": delay,
                    "schema_mode": schema_mode,
                    "record": record,
                }
            ),
            201,
        )

    @app.get("/api/v1/fees")
    def get_fees():
        fees = list_tuition_fees(limit=100, db_path=app.config["DB_PATH"])
        return jsonify(
            {
                "count": len(fees),
                "total_debt_vnd": sum(f["tong_hoc_phi"] for f in fees),
                "items": fees,
            }
        )

    @app.route("/api/v1/pricing", methods=["GET", "POST"])
    def manage_pricing():
        if request.method == "GET":
            return jsonify(
                {
                    "hoc_ky": DEFAULT_SEMESTER,
                    "don_gia_tin_chi": get_unit_price(
                        DEFAULT_SEMESTER, db_path=app.config["DB_PATH"]
                    ),
                }
            )
        body = request.get_json(silent=True) or {}
        don_gia_moi = int(body.get("don_gia_tin_chi", 500_000))
        hoc_ky = str(body.get("hoc_ky") or DEFAULT_SEMESTER)
        updated = update_unit_price(
            don_gia_moi, hoc_ky=hoc_ky, db_path=app.config["DB_PATH"]
        )
        return jsonify({"message": "Đã cập nhật đơn giá tín chỉ.", "pricing": updated})

    @app.route("/api/v1/simulation/config", methods=["GET", "POST"])
    def simulation_config():
        sim = app.config["SIMULATION"]
        if request.method == "GET":
            return jsonify({"port": app.config["ACTIVE_PORT"], "simulation": sim})

        body = request.get_json(silent=True) or {}
        if "schema_mode" in body:
            mode = str(body["schema_mode"])
            if mode not in ("v1_so_tin", "v2_total_credits"):
                return (
                    jsonify(
                        {
                            "error": "schema_mode phải là 'v1_so_tin' hoặc 'v2_total_credits'"
                        }
                    ),
                    400,
                )
            sim["schema_mode"] = mode
        if "delay_seconds" in body:
            sim["delay_seconds"] = max(0.0, float(body["delay_seconds"]))
        if "simulate_down" in body:
            sim["simulate_down"] = bool(body["simulate_down"])

        return jsonify(
            {
                "message": "Đã cập nhật cấu hình giả lập biến động tại Finance Service.",
                "port": app.config["ACTIVE_PORT"],
                "simulation": sim,
            }
        )

    @app.post("/api/v1/admin/reset")
    def admin_reset():
        app.config["SIMULATION"] = {
            "schema_mode": "v1_so_tin",
            "delay_seconds": 0.0,
            "simulate_down": False,
        }
        clear_tuition_fees(db_path=app.config["DB_PATH"])
        return jsonify(
            {
                "message": "Đã đặt lại dữ liệu công nợ, đơn giá mặc định (500.000đ/TC) và tắt mọi giả lập lỗi.",
                "simulation": app.config["SIMULATION"],
            }
        )

    return app


def main() -> None:
    parser = argparse.ArgumentParser(description="Chạy Finance Service (Chủ đề 10)")
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.getenv("FINANCE_PORT", "5001")),
        help="Cổng lắng nghe của Finance Service (mặc định 5001, đổi sang 5002 cho Kịch bản 1)",
    )
    parser.add_argument("--host", type=str, default="127.0.0.1")
    args = parser.parse_args()

    os.environ["FINANCE_PORT"] = str(args.port)
    app = create_finance_app()
    app.config["ACTIVE_PORT"] = args.port
    print(f"[Finance Service] Đang khởi chạy tại http://{args.host}:{args.port}")
    app.run(host=args.host, port=args.port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
