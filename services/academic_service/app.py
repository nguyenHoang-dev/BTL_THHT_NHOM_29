"""
Academic Service (Hệ thống Học vụ) - Chủ đề 10: Đánh giá Tight & Loose Coupling.
Người thực hiện: Sinh viên 1 (Nhóm trưởng - Kiến trúc & Phiên bản A).

Chức năng chính:
1. Quản lý danh mục SinhVien, HocPhan và lịch sử DangKyHocPhan trên SQLite riêng (data/academic.db).
2. Triển khai hoàn chỉnh luồng Phiên bản A (POST /api/v1/version-a/register) gọi đồng bộ trực tiếp sang Finance.
3. Cung cấp sẵn endpoint điểm chờ Phiên bản B (POST /api/v1/version-b/register) chuẩn hóa Canonical Event cho SV2.
4. Cung cấp Web Dashboard trực quan tại http://127.0.0.1:5000 để thực nghiệm và quan sát độ trễ / lỗi phát sinh.
"""

from __future__ import annotations

import argparse
import os
import time
import uuid

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from services.academic_service.db import (
    DEFAULT_SEMESTER,
    clear_registrations,
    get_course,
    get_student,
    init_academic_db,
    insert_registration,
    list_courses,
    list_registrations,
    list_students,
)
from services.academic_service.version_a_client import (
    HARDCODED_DON_GIA_TIN_CHI,
    HARDCODED_FINANCE_API_URL,
    sync_tuition_version_a,
)
from services.academic_service.version_b_publisher import (
    build_canonical_course_registered_event,
    publish_course_registered_event,
)

load_dotenv()


def create_academic_app(db_path=None) -> Flask:
    app = Flask(__name__, template_folder="templates")
    app.config["DB_PATH"] = db_path
    app.config["ACTIVE_PORT"] = int(os.getenv("ACADEMIC_PORT", "5000"))

    init_academic_db(db_path)

    @app.get("/")
    def dashboard():
        students = list_students(db_path=app.config["DB_PATH"])
        courses = list_courses(db_path=app.config["DB_PATH"])
        registrations = list_registrations(limit=30, db_path=app.config["DB_PATH"])
        return render_template(
            "academic_dashboard.html",
            port=app.config["ACTIVE_PORT"],
            students=students,
            courses=courses,
            registrations=registrations,
            semester=DEFAULT_SEMESTER,
            hardcoded_url=HARDCODED_FINANCE_API_URL,
            hardcoded_price=HARDCODED_DON_GIA_TIN_CHI,
        )

    @app.get("/api/v1/health")
    def health():
        return jsonify(
            {
                "service": "academic_service",
                "status": "UP",
                "port": app.config["ACTIVE_PORT"],
                "version_a_target_hardcoded": HARDCODED_FINANCE_API_URL,
                "version_a_unit_price_hardcoded": HARDCODED_DON_GIA_TIN_CHI,
            }
        )

    @app.get("/api/v1/catalog")
    def catalog():
        return jsonify(
            {
                "students": list_students(db_path=app.config["DB_PATH"]),
                "courses": list_courses(db_path=app.config["DB_PATH"]),
            }
        )

    @app.get("/api/v1/registrations")
    def registrations():
        items = list_registrations(limit=100, db_path=app.config["DB_PATH"])
        return jsonify({"count": len(items), "items": items})

    def _resolve_registration_input(body: dict):
        """
        Hỗ trợ linh hoạt cả 2 cách gửi payload khi demo/kiểm thử:
        - Cách 1 (theo danh mục): {"ma_sv": "B24DCCC232", "ma_hoc_phan": "INT1434", "hoc_ky": "2026-1"}
        - Cách 2 (theo đặc tả rút gọn): {"ma_sv": "B24DCCC232", "so_tin": 3}
        """
        ma_sv = str(body.get("ma_sv") or body.get("student_id") or "").strip()
        if not ma_sv:
            return None, ("Thiếu trường 'ma_sv' (mã sinh viên).", 400)

        hoc_ky = str(body.get("hoc_ky") or body.get("semester") or DEFAULT_SEMESTER).strip()
        ma_hoc_phan = str(body.get("ma_hoc_phan") or body.get("course_code") or "").strip()

        if ma_hoc_phan:
            course = get_course(ma_hoc_phan, db_path=app.config["DB_PATH"])
            if course and "so_tin" not in body and "credits" not in body:
                so_tin = int(course["so_tin_chi"])
            else:
                so_tin = int(body.get("so_tin") or body.get("credits") or (course["so_tin_chi"] if course else 3))
        else:
            if "so_tin" not in body and "credits" not in body:
                return None, ("Cần truyền 'ma_hoc_phan' hoặc 'so_tin'.", 400)
            so_tin = int(body.get("so_tin") or body.get("credits"))
            ma_hoc_phan = "CUSTOM_CREDITS"

        if so_tin <= 0:
            return None, ("Số tín chỉ phải là số nguyên dương.", 400)

        student = get_student(ma_sv, db_path=app.config["DB_PATH"])
        return (
            {
                "ma_sv": ma_sv,
                "ho_ten": student["ho_ten"] if student else "Sinh viên thực nghiệm",
                "ma_hoc_phan": ma_hoc_phan,
                "hoc_ky": hoc_ky,
                "so_tin": so_tin,
            },
            None,
        )

    @app.post("/api/v1/version-a/register")
    def register_version_a():
        """
        [SINH VIÊN 1 HOÀN THIỆN]
        Đăng ký học phần theo Phiên bản A (Tight Coupling):
        Gọi HTTP đồng bộ trực tiếp sang Finance với URL, cấu trúc JSON và công thức học phí gắn cứng.
        """
        body = request.get_json(silent=True) or {}
        resolved, err = _resolve_registration_input(body)
        if err:
            return jsonify({"error": "ValidationError", "detail": err[0]}), err[1]

        ma_giao_dich = f"txA-{uuid.uuid4().hex[:12]}"
        t_start = time.perf_counter()

        sync_res = sync_tuition_version_a(
            ma_sv=resolved["ma_sv"],
            ma_hoc_phan=resolved["ma_hoc_phan"],
            hoc_ky=resolved["hoc_ky"],
            so_tin=resolved["so_tin"],
        )

        elapsed_ms = (time.perf_counter() - t_start) * 1000.0

        if sync_res.success:
            fin_rec = (sync_res.finance_response or {}).get("record", {})
            warn_note = fin_rec.get("canh_bao_nghiep_vu")
            ghi_chu = (
                f"Đồng bộ trực tiếp thành công sang Finance (#{fin_rec.get('id')})."
                + (f" [CẢNH BÁO: {warn_note}]" if warn_note else "")
            )
            reg_record = insert_registration(
                ma_giao_dich=ma_giao_dich,
                ma_sv=resolved["ma_sv"],
                ma_hoc_phan=resolved["ma_hoc_phan"],
                hoc_ky=resolved["hoc_ky"],
                so_tin_chi=resolved["so_tin"],
                phien_ban="A",
                trang_thai_dong_bo="SYNCED",
                thoi_gian_phan_hoi_ms=elapsed_ms,
                ghi_chu=ghi_chu,
                db_path=app.config["DB_PATH"],
            )
            return (
                jsonify(
                    {
                        "version": "A (Tight Coupling)",
                        "status": "SUCCESS",
                        "latency_ms": round(elapsed_ms, 2),
                        "registration": reg_record,
                        "coupling_trace": {
                            "target_url_hardcoded": sync_res.sent_url,
                            "sent_payload": sync_res.sent_payload,
                            "finance_http_status": sync_res.http_status,
                            "finance_response": sync_res.finance_response,
                        },
                    }
                ),
                201,
            )

        # Giao dịch đồng bộ sang Finance thất bại -> Phiên bản A gãy luồng!
        reg_record = insert_registration(
            ma_giao_dich=ma_giao_dich,
            ma_sv=resolved["ma_sv"],
            ma_hoc_phan=resolved["ma_hoc_phan"],
            hoc_ky=resolved["hoc_ky"],
            so_tin_chi=resolved["so_tin"],
            phien_ban="A",
            trang_thai_dong_bo="FAILED",
            thoi_gian_phan_hoi_ms=elapsed_ms,
            ghi_chu=f"{sync_res.error_type}: {sync_res.error_message}",
            db_path=app.config["DB_PATH"],
        )
        return (
            jsonify(
                {
                    "version": "A (Tight Coupling)",
                    "status": "FAILED",
                    "latency_ms": round(elapsed_ms, 2),
                    "error_type": sync_res.error_type,
                    "error_message": sync_res.error_message,
                    "registration": reg_record,
                    "coupling_trace": {
                        "target_url_hardcoded": sync_res.sent_url,
                        "sent_payload": sync_res.sent_payload,
                        "finance_http_status": sync_res.http_status,
                        "finance_response": sync_res.finance_response,
                    },
                }
            ),
            502,
        )

    @app.post("/api/v1/version-b/register")
    def register_version_b():
        """
        [ĐIỂM CHỜ TÍCH HỢP CHO SINH VIÊN 2]
        Đăng ký học phần theo Phiên bản B (Loose Coupling):
        Khởi tạo Canonical Event và gọi sang version_b_publisher của SV2.
        """
        body = request.get_json(silent=True) or {}
        resolved, err = _resolve_registration_input(body)
        if err:
            return jsonify({"error": "ValidationError", "detail": err[0]}), err[1]

        event_id = f"evt-{uuid.uuid4()}"
        canonical_event = build_canonical_course_registered_event(
            event_id=event_id,
            student_id=resolved["ma_sv"],
            course_code=resolved["ma_hoc_phan"],
            semester=resolved["hoc_ky"],
            credits=resolved["so_tin"],
        )

        t_start = time.perf_counter()
        try:
            broker_info = publish_course_registered_event(canonical_event)
            elapsed_ms = (time.perf_counter() - t_start) * 1000.0
            reg_record = insert_registration(
                ma_giao_dich=event_id,
                ma_sv=resolved["ma_sv"],
                ma_hoc_phan=resolved["ma_hoc_phan"],
                hoc_ky=resolved["hoc_ky"],
                so_tin_chi=resolved["so_tin"],
                phien_ban="B",
                trang_thai_dong_bo="QUEUED",
                thoi_gian_phan_hoi_ms=elapsed_ms,
                ghi_chu="Đã đẩy sự kiện Canonical vào RabbitMQ thành công.",
                db_path=app.config["DB_PATH"],
            )
            return (
                jsonify(
                    {
                        "version": "B (Loose Coupling)",
                        "status": "ACCEPTED",
                        "latency_ms": round(elapsed_ms, 2),
                        "canonical_event": canonical_event,
                        "broker_info": broker_info,
                        "registration": reg_record,
                    }
                ),
                202,
            )
        except NotImplementedError as exc:
            return (
                jsonify(
                    {
                        "version": "B (Loose Coupling - Pending SV2 Implementation)",
                        "status": "NOT_IMPLEMENTED_BY_SV2_YET",
                        "message": str(exc),
                        "canonical_event_preview": canonical_event,
                    }
                ),
                501,
            )

    @app.post("/api/v1/admin/reset")
    def admin_reset():
        clear_registrations(db_path=app.config["DB_PATH"])
        return jsonify({"message": "Đã xóa lịch sử đăng ký học phần tại Academic Service."})

    return app


def main() -> None:
    parser = argparse.ArgumentParser(description="Chạy Academic Service (Chủ đề 10)")
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.getenv("ACADEMIC_PORT", "5000")),
        help="Cổng lắng nghe của Academic Service (mặc định 5000)",
    )
    parser.add_argument("--host", type=str, default="127.0.0.1")
    args = parser.parse_args()

    os.environ["ACADEMIC_PORT"] = str(args.port)
    app = create_academic_app()
    app.config["ACTIVE_PORT"] = args.port
    print(f"[Academic Service] Đang khởi chạy tại http://{args.host}:{args.port}")
    app.run(host=args.host, port=args.port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
