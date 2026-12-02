"""Đường dẫn của ứng dụng và danh sách khách hàng (mỗi khách hàng một thư mục trong projects/)."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"  # users.sqlite: tài khoản, phiên, nhật ký bảo mật
# BVDLCN_PROJECTS_DIR cho phép trỏ dữ liệu khách hàng sang thư mục khác (chạy thử, máy chủ riêng).
PROJECTS_DIR = Path(os.environ.get("BVDLCN_PROJECTS_DIR") or PROJECT_ROOT / "projects")
# Tên khách hàng dùng làm tên thư mục: chỉ chữ (có dấu), số, khoảng trắng, - và _ (chặn "..", "/", "\\").
_NAME = re.compile(r"^\w[\w \-]{0,62}\w$|^\w$")


@dataclass(frozen=True)
class Project:
    """Một khách hàng: dữ liệu BVDLCN nằm trong projects/<tên>/privacy.sqlite."""
    name: str

    @property
    def data_dir(self) -> Path:
        return PROJECTS_DIR / self.name


def list_projects() -> list[str]:
    return sorted(p.name for p in PROJECTS_DIR.iterdir() if p.is_dir()) if PROJECTS_DIR.is_dir() else []


def create_project(name: str) -> Project:
    name = name.strip()
    if not _NAME.match(name):
        raise ValueError("Tên khách hàng chỉ gồm chữ, số, khoảng trắng, '-' và '_' (tối đa 64 ký tự)")
    if name.lower() in {p.lower() for p in list_projects()}:
        raise ValueError(f"Khách hàng '{name}' đã tồn tại")
    project = Project(name)
    project.data_dir.mkdir(parents=True, exist_ok=True)
    return project
