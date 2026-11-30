"""
Quản lý Cơ sở dữ liệu SQLite riêng của Academic Service (data/academic.db).
Bao gồm các bảng: SinhVien, HocPhan, DangKyHocPhan cùng dữ liệu mẫu khởi tạo sẵn.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
ACADEMIC_DB_PATH = DATA_DIR / "academic.db"

VN_TZ = timezone(timedelta(hours=7))
DEFAULT_SEMESTER = "2026-1"

SEED_STUDENTS = [
    ("B24DCCC232", "Nguyễn Văn An", "D24CQCC01-B", "Công nghệ thông tin"),
    ("B24DCCC105", "Trần Thị Minh Ánh", "D24CQCC01-B", "Công nghệ thông tin"),
    ("B24DCCN088", "Lê Hoàng Nam", "D24CQCN02-B", "Kỹ thuật phần mềm"),
]

SEED_COURSES = [
    ("INT1434", "Nhập môn Tích hợp Hệ thống", 3),
    ("INT1408", "Kiến trúc Hướng dịch vụ & Đám mây", 3),
    ("INT1416", "An toàn và Bảo mật Hệ thống Thông tin", 2),
    ("INT1450", "Phát triển Ứng dụng Phân tán", 4),
]


def now_vn_iso() -> str:
    return datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S")


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    target = db_path or ACADEMIC_DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def init_academic_db(db_path: Path | None = None) -> None:
    """Khởi tạo các bảng SinhVien, HocPhan, DangKyHocPhan và nạp dữ liệu danh mục mẫu."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS SinhVien (
                ma_sv TEXT PRIMARY KEY,
                ho_ten TEXT NOT NULL,
                lop TEXT NOT NULL,
                nganh TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS HocPhan (
                ma_hoc_phan TEXT PRIMARY KEY,
                ten_hoc_phan TEXT NOT NULL,
                so_tin_chi INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS DangKyHocPhan (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ma_giao_dich TEXT UNIQUE NOT NULL,
                ma_sv TEXT NOT NULL,
                ma_hoc_phan TEXT NOT NULL,
                hoc_ky TEXT NOT NULL,
                so_tin_chi INTEGER NOT NULL,
                phien_ban TEXT NOT NULL,
                trang_thai_dong_bo TEXT NOT NULL,
                thoi_gian_phan_hoi_ms REAL NOT NULL,
                ghi_chu TEXT,
                created_at TEXT NOT NULL
            );
            """
        )
        conn.executemany(
            "INSERT OR IGNORE INTO SinhVien (ma_sv, ho_ten, lop, nganh) VALUES (?, ?, ?, ?)",
            SEED_STUDENTS,
        )
        conn.executemany(
            "INSERT OR IGNORE INTO HocPhan (ma_hoc_phan, ten_hoc_phan, so_tin_chi) VALUES (?, ?, ?)",
            SEED_COURSES,
        )
        conn.commit()


def list_students(db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT * FROM SinhVien ORDER BY ma_sv").fetchall()
        return [dict(r) for r in rows]


def list_courses(db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT * FROM HocPhan ORDER BY ma_hoc_phan").fetchall()
        return [dict(r) for r in rows]


def get_course(ma_hoc_phan: str, db_path: Path | None = None) -> dict[str, Any] | None:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM HocPhan WHERE ma_hoc_phan = ?", (ma_hoc_phan,)
        ).fetchone()
        return dict(row) if row else None


def get_student(ma_sv: str, db_path: Path | None = None) -> dict[str, Any] | None:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM SinhVien WHERE ma_sv = ?", (ma_sv,)
        ).fetchone()
        return dict(row) if row else None


def insert_registration(
    *,
    ma_giao_dich: str,
    ma_sv: str,
    ma_hoc_phan: str,
    hoc_ky: str,
    so_tin_chi: int,
    phien_ban: str,
    trang_thai_dong_bo: str,
    thoi_gian_phan_hoi_ms: float,
    ghi_chu: str,
    db_path: Path | None = None,
) -> dict[str, Any]:
    ts = now_vn_iso()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO DangKyHocPhan (
                ma_giao_dich, ma_sv, ma_hoc_phan, hoc_ky, so_tin_chi,
                phien_ban, trang_thai_dong_bo, thoi_gian_phan_hoi_ms, ghi_chu, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ma_giao_dich,
                ma_sv,
                ma_hoc_phan,
                hoc_ky,
                so_tin_chi,
                phien_ban,
                trang_thai_dong_bo,
                round(thoi_gian_phan_hoi_ms, 2),
                ghi_chu,
                ts,
            ),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM DangKyHocPhan WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
        return dict(row)


def list_registrations(
    limit: int = 50, db_path: Path | None = None
) -> list[dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM DangKyHocPhan ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]


def clear_registrations(db_path: Path | None = None) -> None:
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM DangKyHocPhan")
        conn.commit()
