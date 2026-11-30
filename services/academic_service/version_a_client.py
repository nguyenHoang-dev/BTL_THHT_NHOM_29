"""
PHIÊN BẢN A – TÍCH HỢP PHỤ THUỘC CHẶT (TIGHT COUPLING)
Người thực hiện: Sinh viên 1 (Nhóm trưởng - Kiến trúc & Phiên bản A).

Mô-đun này cố tình duy trì đầy đủ 5 chiều phụ thuộc chặt (Tight Coupling) giữa
Academic Service và Finance Service để phục vụ thực nghiệm đối chứng A/B:

1. [Location Coupling]  Gắn cứng (hardcode) địa chỉ IP & Port 'http://127.0.0.1:5001' ngay trong mã nguồn.
2. [Interface Coupling] Gọi trực tiếp vào đường dẫn REST nội bộ '/api/v1/create-fee' của Finance.
3. [Business Coupling]  Academic tự nhúng quy tắc tính tiền học phí (500.000đ * số tín chỉ) của Finance.
4. [Data Coupling]      Đóng gói JSON phụ thuộc chặt vào tên trường nội bộ của Finance ('ma_sv', 'so_tin', 'hoc_phi').
5. [Temporal Coupling]  Giao tiếp HTTP đồng bộ (blocking): buộc người dùng chờ Finance ghi DB xong mới nhận kết quả.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests

# =====================================================================
# [ĐIỂM PHỤ THUỘC 1 & 2]: LOCATION COUPLING & INTERFACE COUPLING
# Địa chỉ máy chủ, cổng 5001 và URI nội bộ của Finance bị gắn cứng trong code!
# Khi Finance đổi sang Port 5002, bắt buộc phải sửa dòng code dưới đây và khởi động lại Academic.
# =====================================================================
HARDCODED_FINANCE_API_URL = "http://127.0.0.1:5001/api/v1/create-fee"

# =====================================================================
# [ĐIỂM PHỤ THUỘC 3]: BUSINESS LOGIC COUPLING
# Hệ thống Học vụ tự gắn cứng biểu phí của phòng Tài chính (500.000 VNĐ/tín chỉ).
# Khi phòng Tài chính điều chỉnh đơn giá, Academic tính sai công nợ nếu không sửa code!
# =====================================================================
HARDCODED_DON_GIA_TIN_CHI = 500_000

# Thời gian chờ tối đa cho lời gọi đồng bộ (giây)
HTTP_SYNC_TIMEOUT_SECONDS = 15.0


@dataclass
class VersionASyncResult:
    success: bool
    http_status: int | None
    sent_url: str
    sent_payload: dict[str, Any]
    finance_response: dict[str, Any] | None
    error_type: str | None
    error_message: str | None


def sync_tuition_version_a(
    *,
    ma_sv: str,
    ma_hoc_phan: str,
    hoc_ky: str,
    so_tin: int,
) -> VersionASyncResult:
    """
    Thực hiện đồng bộ học phí sang Finance theo kiến trúc Phiên bản A (Tight Coupling).
    """
    # [Business Logic Coupling]: Academic tự nhân tiền học phí thay cho Finance
    hoc_phi_tu_tinh = so_tin * HARDCODED_DON_GIA_TIN_CHI

    # [Data Format / Schema Coupling]: Phụ thuộc cứng vào tên trường 'ma_sv', 'so_tin', 'hoc_phi'
    payload = {
        "ma_sv": ma_sv,
        "ma_hoc_phan": ma_hoc_phan,
        "hoc_ky": hoc_ky,
        "so_tin": so_tin,
        "hoc_phi": hoc_phi_tu_tinh,
        "nguon_tao": "VERSION_A_DIRECT",
    }

    try:
        # [Temporal Coupling]: Lời gọi HTTP POST đồng bộ (Blocking I/O)
        resp = requests.post(
            HARDCODED_FINANCE_API_URL,
            json=payload,
            timeout=HTTP_SYNC_TIMEOUT_SECONDS,
        )
        resp_json = resp.json() if resp.content else {}

        if resp.status_code in (200, 201):
            return VersionASyncResult(
                success=True,
                http_status=resp.status_code,
                sent_url=HARDCODED_FINANCE_API_URL,
                sent_payload=payload,
                finance_response=resp_json,
                error_type=None,
                error_message=None,
            )

        # Finance trả lỗi HTTP 4xx / 5xx (ví dụ 400 Bad Request khi đổi 'so_tin' -> 'total_credits')
        err_code = resp_json.get("error", f"HTTP_{resp.status_code}")
        err_detail = resp_json.get("detail", resp.text)
        return VersionASyncResult(
            success=False,
            http_status=resp.status_code,
            sent_url=HARDCODED_FINANCE_API_URL,
            sent_payload=payload,
            finance_response=resp_json,
            error_type=str(err_code),
            error_message=f"[HTTP {resp.status_code}] {err_code}: {err_detail}",
        )

    except requests.exceptions.ConnectionError as exc:
        # Xảy ra ở Kịch bản 1 (Finance đổi Port 5001 -> 5002) và Kịch bản 4 (Finance tắt hẳn)
        return VersionASyncResult(
            success=False,
            http_status=None,
            sent_url=HARDCODED_FINANCE_API_URL,
            sent_payload=payload,
            finance_response=None,
            error_type="ConnectionRefusedError / ConnectionError",
            error_message=(
                f"Không thể kết nối trực tiếp tới {HARDCODED_FINANCE_API_URL}. "
                f"Chi tiết: {exc}"
            ),
        )
    except requests.exceptions.Timeout as exc:
        # Xảy ra ở Kịch bản 3 nếu độ trễ của Finance vượt quá timeout đồng bộ
        return VersionASyncResult(
            success=False,
            http_status=None,
            sent_url=HARDCODED_FINANCE_API_URL,
            sent_payload=payload,
            finance_response=None,
            error_type="ReadTimeout",
            error_message=(
                f"Quá thời gian chờ phản hồi đồng bộ ({HTTP_SYNC_TIMEOUT_SECONDS}s) từ Finance: {exc}"
            ),
        )
    except Exception as exc:  # pragma: no cover
        return VersionASyncResult(
            success=False,
            http_status=None,
            sent_url=HARDCODED_FINANCE_API_URL,
            sent_payload=payload,
            finance_response=None,
            error_type=type(exc).__name__,
            error_message=str(exc),
        )
