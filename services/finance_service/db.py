"""
Quản lý Cơ sở dữ liệu SQLite riêng của Finance Service (data/finance.db).
Đảm bảo tính tự trị dữ liệu (Data Autonomy) - không chia sẻ DB với Academic Service.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
FINANCE_DB_PATH = DATA_DIR / "finance.db"

VN_TZ = timezone(timedelta(hours=7))
DEFAULT_SEMESTER = "2026-1"
DEFAULT_UNIT_PRICE = 500_000  # 500.000 VNĐ / tín chỉ


def now_vn_iso() -> str:
    return datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S")


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    target = db_path or FINANCE_DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def init_finance_db(db_path: Path | None = None) -> None:
    """Khởi tạo bảng CauHinhHocPhi và CongNoHocPhi cùng dữ liệu đơn giá mặc định."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS CauHinhHocPhi (
                hoc_ky TEXT PRIMARY KEY,
                don_gia_tin_chi INTEGER NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS CongNoHocPhi (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ma_giao_dich TEXT UNIQUE,
                ma_sv TEXT NOT NULL,
                ma_hoc_phan TEXT,
                hoc_ky TEXT NOT NULL,
                so_tin_chi INTEGER NOT NULL,
                don_gia_ap_dung INTEGER NOT NULL,
                tong_hoc_phi INTEGER NOT NULL,
                canh_bao_nghiep_vu TEXT,
                nguon_tao TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO CauHinhHocPhi (hoc_ky, don_gia_tin_chi, updated_at)
            VALUES (?, ?, ?)
            """,
            (DEFAULT_SEMESTER, DEFAULT_UNIT_PRICE, now_vn_iso()),
        )
        conn.commit()


def get_unit_price(hoc_ky: str = DEFAULT_SEMESTER, db_path: Path | None = None) -> int:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT don_gia_tin_chi FROM CauHinhHocPhi WHERE hoc_ky = ?",
            (hoc_ky,),
        ).fetchone()
        if row:
            return int(row["don_gia_tin_chi"])
        return DEFAULT_UNIT_PRICE


def update_unit_price(
    don_gia_moi: int, hoc_ky: str = DEFAULT_SEMESTER, db_path: Path | None = None
) -> dict[str, Any]:
    ts = now_vn_iso()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO CauHinhHocPhi (hoc_ky, don_gia_tin_chi, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(hoc_ky) DO UPDATE SET
                don_gia_tin_chi = excluded.don_gia_tin_chi,
                updated_at = excluded.updated_at
            """,
            (hoc_ky, don_gia_moi, ts),
        )
        conn.commit()
    return {"hoc_ky": hoc_ky, "don_gia_tin_chi": don_gia_moi, "updated_at": ts}


def find_by_transaction_id(
    ma_giao_dich: str, db_path: Path | None = None
) -> dict[str, Any] | None:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM CongNoHocPhi WHERE ma_giao_dich = ?",
            (ma_giao_dich,),
        ).fetchone()
        return dict(row) if row else None


def insert_tuition_fee(
    *,
    ma_giao_dich: str | None,
    ma_sv: str,
    ma_hoc_phan: str | None,
    hoc_ky: str,
    so_tin_chi: int,
    don_gia_ap_dung: int,
    tong_hoc_phi: int,
    canh_bao_nghiep_vu: str | None,
    nguon_tao: str,
    db_path: Path | None = None,
) -> dict[str, Any]:
    ts = now_vn_iso()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO CongNoHocPhi (
                ma_giao_dich, ma_sv, ma_hoc_phan, hoc_ky,
                so_tin_chi, don_gia_ap_dung, tong_hoc_phi,
                canh_bao_nghiep_vu, nguon_tao, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ma_giao_dich,
                ma_sv,
                ma_hoc_phan,
                hoc_ky,
                so_tin_chi,
                don_gia_ap_dung,
                tong_hoc_phi,
                canh_bao_nghiep_vu,
                nguon_tao,
                ts,
            ),
        )
        conn.commit()
        new_id = cursor.lastrowid
        row = conn.execute(
            "SELECT * FROM CongNoHocPhi WHERE id = ?", (new_id,)
        ).fetchone()
        return dict(row)


def list_tuition_fees(limit: int = 50, db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM CongNoHocPhi ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]


def clear_tuition_fees(db_path: Path | None = None) -> None:
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM CongNoHocPhi")
        conn.execute(
            """
            INSERT INTO CauHinhHocPhi (hoc_ky, don_gia_tin_chi, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(hoc_ky) DO UPDATE SET
                don_gia_tin_chi = excluded.don_gia_tin_chi,
                updated_at = excluded.updated_at
            """,
            (DEFAULT_SEMESTER, DEFAULT_UNIT_PRICE, now_vn_iso()),
        )
        conn.commit()
