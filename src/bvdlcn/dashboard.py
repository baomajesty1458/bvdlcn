"""Tổng hợp mức tuân thủ theo 4 trụ cột và danh sách việc cần chú ý cho một tenant."""
from __future__ import annotations

from collections import Counter
from datetime import date

from .schema import PILLARS, RESOURCES
from .store import PrivacyStore


def build(store: PrivacyStore) -> dict:
    data = {k: store.list(k) for k in RESOURCES}
    controls = data["control"]
    pillars = {}
    for p in PILLARS:
        cs = [c for c in controls if c.get("pillar") == p and c.get("status") != "Không áp dụng"]
        done = sum(c.get("status") == "Đã triển khai" for c in cs)
        partial = sum(c.get("status") == "Đang triển khai" for c in cs)
        pillars[p] = {"total": len(cs), "done": done, "in_progress": partial,
                      "score": round(100 * (done + 0.5 * partial) / len(cs)) if cs else 0}
    applicable = [c for c in controls if c.get("status") != "Không áp dụng"]
    score = round(sum(v["score"] * v["total"] for v in pillars.values()) / len(applicable)) if applicable else 0

    attention = []

    def add(kind: str, rec: dict, why: str, severity: str = "warn") -> None:
        res = RESOURCES[kind]
        attention.append({"kind": kind, "kind_label": res.label, "id": rec["id"],
                          "title": rec.get(res.title_field) or f"#{rec['id']}", "why": why, "severity": severity})

    for r in data["incident"]:
        c = r["_computed"]
        if c["overdue"]:
            add("incident", r, f"Quá hạn thông báo 72 giờ (hạn {c['due_at'].replace('T', ' ')})", "danger")
        elif c["hours_left"] is not None:
            add("incident", r, f"Còn {c['hours_left']} giờ để thông báo (hạn {c['due_at'].replace('T', ' ')})", "danger")
    for r in data["dsr"]:
        c = r["_computed"]
        if c["overdue"]:
            add("dsr", r, f"Quá hạn trả lời (hạn {c['due_at'].replace('T', ' ')})", "danger")
    for kind in ("dpia", "policy", "vendor", "control"):
        for r in data[kind]:
            if r["_computed"].get("overdue"):
                add(kind, r, "Quá hạn rà soát/hoàn thành")
    for r in data["vendor"]:
        if not r.get("dpa_signed"):
            add("vendor", r, "Chưa ký thỏa thuận xử lý dữ liệu (DPA)")
    dpia_for = {r.get("activity") for r in data["dpia"]}
    for r in data["ropa"]:
        if r.get("status") != "Ngừng" and r["id"] not in dpia_for:
            add("ropa", r, "Chưa có hồ sơ đánh giá tác động (DPIA)")
    untrained = [r for r in data["person"] if r["_computed"]["training_overdue"]]
    if not data["org"]:
        attention.insert(0, {"kind": "org", "kind_label": RESOURCES["org"].label, "id": None, "title": "Hồ sơ tổ chức",
                             "why": "Chưa khai báo thông tin tổ chức (cần để xuất biểu mẫu)", "severity": "warn"})
    has_dpo = any(r.get("privacy_role") == "DPO" for r in data["person"])

    # 6 tháng gần nhất (gồm tháng này): số sự đồng ý, yêu cầu chủ thể, sự cố theo ngày phát sinh.
    today = date.today()
    months = [f"{y:04d}-{m:02d}" for y, m in
              ((today.year + (today.month - 1 - i) // 12, (today.month - 1 - i) % 12 + 1) for i in range(5, -1, -1))]
    monthly = [{"month": mo, "consent": 0, "dsr": 0, "incident": 0} for mo in months]
    idx = {mo: row for mo, row in zip(months, monthly)}
    for kind, field in (("consent", "given_at"), ("dsr", "received_at"), ("incident", "detected_at")):
        for r in data[kind]:
            row = idx.get(str(r.get(field) or "")[:7])
            if row:
                row[kind] += 1

    return {
        "score": score,
        "pillars": pillars,
        "counts": {k: len(v) for k, v in data.items()},
        "has_dpo": has_dpo,
        "untrained": len(untrained),
        "open_incidents": sum(r.get("status") not in ("Đã đóng",) for r in data["incident"]),
        "open_dsr": sum(r.get("status") in ("Mới", "Đang xử lý") for r in data["dsr"]),
        "active_consents": sum(r["_computed"]["active"] for r in data["consent"]),
        "ropa_by_level": dict(Counter(r.get("level") or "Chưa phân loại" for r in data["ropa"])),
        "monthly": monthly,
        "attention": sorted(attention, key=lambda a: a["severity"] != "danger"),
    }
