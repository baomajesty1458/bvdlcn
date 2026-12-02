"""Lưu bản ghi BVDLCN của từng khách hàng (tenant = Project) vào privacy.sqlite trong thư mục dự án.

Mỗi tenant một file SQLite riêng nên dữ liệu các khách hàng không lẫn nhau, sao lưu/xóa theo thư mục.
Bản ghi lưu dạng JSON theo kind; mọi thao tác ghi đều kèm một dòng audit (append-only)."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from .config import Project, list_projects
from .schema import DEFAULT_CONTROLS, RESOURCES, validate

SCHEMA = """
CREATE TABLE IF NOT EXISTS records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL,
    data TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_records_kind ON records(kind);
CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    kind TEXT NOT NULL,
    record_id INTEGER,
    detail TEXT
);
"""


class NotFound(KeyError):
    pass


def tenant(name: str) -> Project:
    """Chỉ chấp nhận tên khách hàng đang có (chặn path traversal qua tên tenant)."""
    if name not in list_projects():
        raise NotFound(f"Không có khách hàng/dự án '{name}'")
    return Project(name)


class PrivacyStore:
    def __init__(self, path: str | Path, seed: bool = True):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as c:
            c.executescript(SCHEMA)
            empty = c.execute("SELECT COUNT(*) FROM records WHERE kind='control'").fetchone()[0] == 0
        if seed and empty:
            for code, name, pillar in DEFAULT_CONTROLS:
                self.create("control", {"code": code, "name": name, "pillar": pillar, "status": "Chưa bắt đầu"}, "system")

    @classmethod
    def for_tenant(cls, name: str) -> "PrivacyStore":
        return cls(tenant(name).data_dir / "privacy.sqlite")

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.path)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def _now() -> str:
        return datetime.now().isoformat(timespec="seconds")

    @staticmethod
    def _row(kind: str, rid: int, data: str, created: str, updated: str) -> dict:
        d = json.loads(data)
        d.update(id=rid, created_at=created, updated_at=updated)
        d["_computed"] = RESOURCES[kind].computed(d)
        return d

    def _audit(self, c, actor: str, action: str, kind: str, rid: int | None, detail: dict | None = None) -> None:
        c.execute("INSERT INTO audit(at, actor, action, kind, record_id, detail) VALUES (?,?,?,?,?,?)",
                  (self._now(), actor, action, kind, rid, json.dumps(detail or {}, ensure_ascii=False)))

    # ---------------------------------------------------------------- CRUD
    def list(self, kind: str) -> list[dict]:
        with self._conn() as c:
            rows = c.execute("SELECT id, data, created_at, updated_at FROM records WHERE kind=? ORDER BY id DESC",
                             (kind,)).fetchall()
        return [self._row(kind, *r) for r in rows]

    def get(self, kind: str, rid: int) -> dict:
        with self._conn() as c:
            r = c.execute("SELECT id, data, created_at, updated_at FROM records WHERE kind=? AND id=?",
                          (kind, rid)).fetchone()
        if not r:
            raise NotFound(f"Không tìm thấy {kind} #{rid}")
        return self._row(kind, *r)

    def singleton(self, kind: str) -> dict | None:
        rows = self.list(kind)
        return rows[0] if rows else None

    def _check_refs(self, kind: str, data: dict) -> None:
        for f in RESOURCES[kind].fields:
            if f.type == "ref" and f.name in data:
                self.get(f.ref, data[f.name])  # NotFound nếu tham chiếu sai

    def create(self, kind: str, data: dict, actor: str) -> dict:
        res = RESOURCES[kind]
        if res.singleton and self.singleton(kind):
            raise ValueError(f"'{res.label}' chỉ có một bản ghi; hãy cập nhật bản ghi đang có")
        clean = validate(kind, data)
        self._check_refs(kind, clean)
        now = self._now()
        with self._conn() as c:
            rid = c.execute("INSERT INTO records(kind, data, created_at, updated_at) VALUES (?,?,?,?)",
                            (kind, json.dumps(clean, ensure_ascii=False), now, now)).lastrowid
            self._audit(c, actor, "create", kind, rid, clean)
        return self.get(kind, rid)

    def update(self, kind: str, rid: int, data: dict, actor: str) -> dict:
        old = self.get(kind, rid)
        clean = validate(kind, data)
        self._check_refs(kind, clean)
        changed = {k: [old.get(k), clean.get(k)] for k in set(clean) | {f.name for f in RESOURCES[kind].fields if f.name in old}
                   if old.get(k) != clean.get(k)}
        with self._conn() as c:
            c.execute("UPDATE records SET data=?, updated_at=? WHERE id=? AND kind=?",
                      (json.dumps(clean, ensure_ascii=False), self._now(), rid, kind))
            self._audit(c, actor, "update", kind, rid, changed)
        return self.get(kind, rid)

    def delete(self, kind: str, rid: int, actor: str) -> None:
        old = self.get(kind, rid)
        users = [(k, r["id"]) for k, res in RESOURCES.items() for f in res.fields if f.type == "ref" and f.ref == kind
                 for r in self.list(k) if r.get(f.name) == rid]
        if users:
            raise ValueError(f"Không xóa được: đang được tham chiếu bởi {users[:5]}")
        with self._conn() as c:
            c.execute("DELETE FROM records WHERE id=? AND kind=?", (rid, kind))
            self._audit(c, actor, "delete", kind, rid, {k: v for k, v in old.items() if k != "_computed"})

    def audit_log(self, limit: int = 200) -> list[dict]:
        with self._conn() as c:
            rows = c.execute("SELECT id, at, actor, action, kind, record_id, detail FROM audit ORDER BY id DESC LIMIT ?",
                             (limit,)).fetchall()
        return [dict(zip(("id", "at", "actor", "action", "kind", "record_id"), r[:6]), detail=json.loads(r[6] or "{}"))
                for r in rows]
