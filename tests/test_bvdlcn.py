"""Sổ BVDLCN: schema, lưu trữ theo tenant, hạn chót, dashboard, API và xuất biểu mẫu."""
import io
import sys
from datetime import datetime, timedelta
from pathlib import Path

import docx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import bvdlcn.config as cfg  # noqa: E402
from bvdlcn import schema, users  # noqa: E402
import bvdlcn.api as api_mod  # noqa: E402
from bvdlcn.api import app  # noqa: E402
from bvdlcn.forms import fill_span, replace_in_paragraph  # noqa: E402


PW = "mat-khau-thu-123"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg, "PROJECTS_DIR", tmp_path / "projects")
    monkeypatch.setenv("BVDLCN_USERS_DB", str(tmp_path / "users.sqlite"))
    api_mod._FAILS.clear()
    users.save_user("admin", "admin", password=PW)
    c = TestClient(app)
    assert c.post("/api/auth/login", json={"username": "admin", "password": PW}).status_code == 200
    assert c.post("/api/tenants", json={"name": "khach a"}).status_code == 201
    return c


def _login(name: str, role: str, tenants: list[str]) -> TestClient:
    users.save_user(name, role, tenants, PW)
    c = TestClient(app)
    assert c.post("/api/auth/login", json={"username": name, "password": PW}).status_code == 200
    return c


def test_validate_rejects_bad_values():
    with pytest.raises(ValueError, match="bắt buộc"):
        schema.validate("ropa", {"purpose": "x"})
    with pytest.raises(ValueError, match="không nằm trong danh sách"):
        schema.validate("ropa", {"name": "a", "purpose": "b", "legal_basis": "tự nghĩ"})
    out = schema.validate("ropa", {"name": " a ", "purpose": "b", "subject_count": "12", "cross_border": "true", "x": 1})
    assert out == {"name": "a", "purpose": "b", "subject_count": 12, "cross_border": True}


def test_deadlines_and_risk():
    old = (datetime.now() - timedelta(hours=80)).isoformat(timespec="minutes")
    assert schema._incident({"detected_at": old})["overdue"] is True
    assert schema._incident({"detected_at": old, "notified_at": old})["overdue"] is False
    fresh = schema._dsr({"received_at": datetime.now().isoformat(), "status": "Mới"})
    assert not fresh["overdue"] and 71 < fresh["hours_left"] <= 72
    assert schema._dpia({"likelihood": "4", "impact": "5"})["inherent_level"] == "Cao"
    assert schema._person({})["training_overdue"] is True


def test_tenants_are_isolated_and_seeded(client):
    client.post("/api/tenants", json={"name": "khach b"})
    a = client.get("/api/t/khach a/control").json()
    assert len(a) == len(schema.DEFAULT_CONTROLS)
    client.post("/api/t/khach a/policy", json={"code": "CS-01", "title": "Chính sách BVDLCN"})
    assert len(client.get("/api/t/khach a/policy").json()) == 1
    assert client.get("/api/t/khach b/policy").json() == []
    assert client.get("/api/t/../x/policy").status_code == 404
    assert client.get("/api/t/khong co/policy").status_code == 404


def test_crud_audit_refs_and_dashboard(client):
    base = "/api/t/khach a"
    ropa = client.post(f"{base}/ropa", json={"name": "CRM khách hàng", "purpose": "Chăm sóc khách hàng",
                                             "legal_basis": "Sự đồng ý của chủ thể", "cross_border": True}).json()
    assert "Chuyển dữ liệu xuyên biên giới – cần hồ sơ Mẫu 01a" in ropa["_computed"]["flags"]
    assert client.post(f"{base}/dpia", json={"title": "x", "activity": 999}).status_code == 404
    dpia = client.post(f"{base}/dpia", json={"title": "DPIA CRM", "activity": ropa["id"]}).json()
    assert client.delete(f"{base}/ropa/{ropa['id']}").status_code == 422  # đang được DPIA tham chiếu
    r = client.put(f"{base}/dpia/{dpia['id']}", json={"title": "DPIA CRM v2", "activity": ropa["id"]},
                   headers={"X-Actor": "gia mao"})  # header cũ bị bỏ qua, actor lấy từ phiên đăng nhập
    assert r.json()["title"] == "DPIA CRM v2"
    log = client.get(f"{base}/audit").json()
    assert log[0]["action"] == "update" and log[0]["actor"] == "admin"
    assert log[0]["detail"]["title"] == ["DPIA CRM", "DPIA CRM v2"]

    old = (datetime.now() - timedelta(hours=100)).isoformat(timespec="minutes")
    client.post(f"{base}/incident", json={"title": "Lộ CRM", "detected_at": old})
    d = client.get(f"{base}/dashboard").json()
    assert d["attention"][0]["severity"] == "danger" and "72 giờ" in d["attention"][0]["why"]
    assert d["score"] == 0 and d["counts"]["control"] == len(schema.DEFAULT_CONTROLS)

    ctrl = client.get(f"{base}/control").json()[0]
    client.put(f"{base}/control/{ctrl['id']}", json={**{k: ctrl[k] for k in ("code", "name", "pillar")},
                                                    "status": "Đã triển khai"})
    assert client.get(f"{base}/dashboard").json()["score"] > 0


def test_org_is_singleton(client):
    base = "/api/t/khach a"
    assert client.post(f"{base}/org", json={"name": "ABC"}).status_code == 201
    assert client.post(f"{base}/org", json={"name": "ABC 2"}).status_code == 422


def test_login_logout_and_wrong_password(client):
    anon = TestClient(app)
    assert anon.get("/api/tenants").status_code == 401
    assert anon.get("/api/meta").status_code == 401
    assert anon.post("/api/auth/login", json={"username": "admin", "password": "sai"}).status_code == 401
    assert anon.post("/api/auth/login", json={"username": "khong-co", "password": PW}).status_code == 401
    r = anon.post("/api/auth/login", json={"username": "ADMIN", "password": PW})
    assert r.status_code == 200 and r.json()["role"] == "admin" and "password" not in r.text
    assert "httponly" in r.headers["set-cookie"].lower()
    assert stored_hash_is_not_plaintext()
    assert anon.get("/api/auth/me").json()["username"] == "admin"
    assert anon.post("/api/auth/logout").status_code == 204
    assert anon.get("/api/auth/me").status_code == 401


def stored_hash_is_not_plaintext() -> bool:
    import sqlite3
    with sqlite3.connect(users.db_path()) as c:
        h = c.execute("SELECT pw_hash FROM users WHERE username='admin'").fetchone()[0]
    return h.startswith("scrypt$") and PW not in h


def test_expired_session_rejected(client, monkeypatch):
    monkeypatch.setattr(users, "SESSION_HOURS", -1)
    c = TestClient(app)
    c.post("/api/auth/login", json={"username": "admin", "password": PW})
    assert c.get("/api/auth/me").status_code == 401


def test_consultant_limited_to_assigned_tenants(client):
    client.post("/api/tenants", json={"name": "khach b"})
    lan = _login("lan", "consultant", ["khach a"])
    assert lan.get("/api/tenants").json() == ["khach a"]
    assert lan.post("/api/t/khach a/policy", json={"code": "CS-01", "title": "x"}).status_code == 201
    for method, path in [("get", "/api/t/khach b/policy"), ("get", "/api/t/khach b/dashboard"),
                         ("get", "/api/t/khach b/audit"), ("get", "/api/t/khach b/export/ropa.xlsx"),
                         ("post", "/api/t/khach b/policy"), ("get", "/api/t/default/policy")]:
        kw = {"json": {"code": "x", "title": "x"}} if method == "post" else {}
        assert getattr(lan, method)(path, **kw).status_code == 403, path
    assert lan.post("/api/tenants", json={"name": "khach c"}).status_code == 403
    assert client.get("/api/t/khach a/audit").json()[0]["actor"] == "lan"


def test_viewer_is_read_only(client):
    rec = client.post("/api/t/khach a/policy", json={"code": "CS-01", "title": "x"}).json()
    v = _login("xem", "viewer", ["khach a"])
    assert v.get("/api/t/khach a/policy").status_code == 200
    assert v.post("/api/t/khach a/policy", json={"code": "CS-02", "title": "y"}).status_code == 403
    assert v.put(f"/api/t/khach a/policy/{rec['id']}", json={"code": "CS-01", "title": "z"}).status_code == 403
    assert v.delete(f"/api/t/khach a/policy/{rec['id']}").status_code == 403
    assert len(client.get("/api/t/khach a/policy").json()) == 1


def test_user_validation(tmp_path, monkeypatch):
    monkeypatch.setenv("BVDLCN_USERS_DB", str(tmp_path / "users.sqlite"))
    with pytest.raises(ValueError):
        users.save_user("a", "root", password="x" * 12)
    with pytest.raises(ValueError, match="10"):
        users.save_user("a", "viewer", password="ngan")


def test_fill_span_keeps_missing_blanks():
    find, rep = fill_span("số: ...... do .... cấp ngày ... tháng", ["0101", "", "15"])
    assert rep == "0101 do .... cấp ngày 15"
    assert fill_span("không có chỗ trống", ["x"]) is None


def test_replace_across_runs():
    p = docx.Document().add_paragraph()
    for t in ("Kính gửi: ", "....", "...", "1", " xin"):
        p.add_run(t)
    p.runs[3].font.superscript = True
    assert replace_in_paragraph(p, ".......", "ABC")
    assert p.text == "Kính gửi: ABC1 xin" and p.runs[3].font.superscript


def _doc_text(content: bytes) -> str:
    d = docx.Document(io.BytesIO(content))
    parts = [p.text for p in d.paragraphs]
    parts += [p.text for t in d.tables for row in t.rows for c in row.cells for p in c.paragraphs]
    return "\n".join(parts)


def test_export_forms(client):
    base = "/api/t/khach a"
    dpo = client.post(f"{base}/person", json={"name": "Nguyễn Thị Lan Anh", "title": "DPO", "email": "dpo@abc.example",
                                              "privacy_role": "DPO"}).json()
    client.post(f"{base}/org", json={"name": "Công ty Cổ phần ABC", "tax_code": "0109999999", "city": "Hà Nội",
                                     "dpo": dpo["id"], "reg_no": "0109999999", "reg_date": "2018-03-15"})
    ropa = client.post(f"{base}/ropa", json={"name": "CRM", "purpose": "CSKH"}).json()
    dpia = client.post(f"{base}/dpia", json={"title": "DPIA CRM", "activity": ropa["id"],
                                             "attachments": "Hồ sơ DPIA CRM\nQuyết định thành lập Ban BVDLCN"}).json()
    r = client.get(f"{base}/export/02a/{dpia['id']}")
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    text = _doc_text(r.content)
    for want in ("CÔNG TY CỔ PHẦN ABC", "Mã số thuế: 0109999999", "Nguyễn Thị Lan Anh", "a) Hồ sơ DPIA CRM",
                 "b) Quyết định thành lập Ban BVDLCN", "ngày 15 tháng 03 năm 2018", "Hà Nội, ngày"):
        assert want in text, want
    assert "- Loại hình doanh nghiệp (trong nước/ngoài nước):....." in text  # chưa khai báo thì giữ chỗ trống

    inc = client.post(f"{base}/incident", json={"title": "Lộ CRM", "detected_at": "2026-10-18T08:30",
                                                "subject_count": 12500, "data_types": ["Họ tên", "Email"],
                                                "measures": "Khóa tài khoản"}).json()
    text = _doc_text(client.get(f"{base}/export/08/{inc['id']}").content)
    assert "08 giờ 30 phút ngày 18/10/2026" in text and "Họ tên, Email; 12.500 chủ thể" in text
    assert "Biện pháp áp dụng: Khóa tài khoản" in text
    assert client.get(f"{base}/export/99/1").status_code == 404

    x = client.get(f"{base}/export/ropa.xlsx")
    assert x.status_code == 200 and x.content[:2] == b"PK"


def test_seed_demo(client):
    import importlib.util
    spec = importlib.util.spec_from_file_location("seed_demo", Path(__file__).resolve().parents[1] / "scripts" / "seed_demo.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.seed("demo")
    d = client.get("/api/t/demo/dashboard").json()
    assert d["has_dpo"] and d["open_incidents"] == 2 and d["counts"]["ropa"] == 5
    assert any(a["severity"] == "danger" for a in d["attention"]) and 0 < d["score"] < 100
    m = d["monthly"]
    assert len(m) == 6 and m[-1]["month"] == datetime.now().strftime("%Y-%m")
    assert sum(x["consent"] for x in m) == 6 and sum(x["incident"] for x in m) == 3
    with pytest.raises(ValueError):
        mod.seed("demo")


def test_form_catalog_and_blank_forms(client):
    meta = client.get("/api/meta").json()
    assert len(meta["forms"]) == 13 and meta["exporters"] == {"01a": "ropa", "02a": "dpia", "03a": "dpia", "08": "incident", "09": "ropa", "10": "dpia"}
    for code in ("01a", "05", "09", "10"):
        r = client.get(f"/api/forms/{code}/blank")
        assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
        text = _doc_text(r.content)
        assert text.lstrip().startswith(f"Mẫu") and code in text.split("\n", 1)[0]
        assert "Mẫu số 08" not in text or code == "08"
    assert "VI PHẠM QUY ĐỊNH" in _doc_text(client.get("/api/forms/08/blank").content)
    assert client.get("/api/forms/99/blank").status_code == 404
    assert TestClient(app).get("/api/forms/01a/blank").status_code == 401


def test_export_01a_cross_border(client):
    base = "/api/t/khach a"
    client.post(f"{base}/org", json={"name": "Công ty Cổ phần ABC", "short_name": "ABC", "en_name": "ABC JSC",
                                     "city": "Hà Nội", "dpo_unit": "Phòng Pháp chế"})
    local = client.post(f"{base}/ropa", json={"name": "Tuyển dụng", "purpose": "x"}).json()
    assert client.get(f"{base}/export/01a/{local['id']}").status_code == 422
    crm = client.post(f"{base}/ropa", json={"name": "CRM", "purpose": "CSKH", "cross_border": True,
                                            "country": "Singapore", "recipients": "Cloud CRM Asia"}).json()
    text = _doc_text(client.get(f"{base}/export/01a/{crm['id']}").content)
    for want in ("CÔNG TY CỔ PHẦN ABC", "Tên viết tắt tiếng Việt: Công ty Cổ phần ABC - ABC", "tiếng Anh: ABC JSC",
                 "a) Hồ sơ đánh giá tác động chuyển dữ liệu cá nhân xuyên biên giới: CRM sang Singapore",
                 "b) Văn bản thỏa thuận với bên nhận dữ liệu: Cloud CRM Asia", "Hà Nội, ngày",
                 "Công ty Cổ phần ABC2 xin cam kết"):  # "2" là số chú thích (chỉ số trên) của mẫu gốc
        assert want in text, want



def _seed(client):
    import importlib.util
    spec = importlib.util.spec_from_file_location("seed_demo", Path(__file__).resolve().parents[1] / "scripts" / "seed_demo.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.seed("demo")
    return {d["title"]: d for d in client.get("/api/t/demo/dpia").json()}


def _rows(table) -> list[str]:
    out = []
    for r in table.rows:
        cells = []
        for c in r.cells:
            if all(c._tc is not x._tc for x in cells):
                cells.append(c)
        out.append(" | ".join(c.text for c in cells))
    return out


def test_export_10(client):
    crm = _seed(client)["DPIA CRM khách hàng thân thiết"]
    rows = _rows(docx.Document(io.BytesIO(client.get(f"/api/t/demo/export/10/{crm['id']}").content)).tables[0])
    row = lambda s: next(r for r in rows if s in r)  # noqa: E731
    assert "Tên tổ chức/cá nhân (tiếng Việt): Công ty Cổ phần Bán lẻ Sen Vàng" in row("tiếng Việt")
    assert "Mã số thuế: 0100000001" in row("viết tắt")
    assert "Tên Bộ phận: Phòng Pháp chế" in row("Tên Bộ phận")
    role = row("Xác định vai trò")
    assert "xử lý dữ liệu cá nhân ☒" in role and "cá nhân: Khách hàng" in role and "Số lượng: 182.000" in role
    assert "mục đích: Quản lý thẻ thành viên" in row("Luồng xử lý")
    assert "cơ bản: 4" in row("Tổng số loại")
    assert "☒ | Họ, chữ đệm" in row("Họ, chữ đệm") and "☒ | Địa chỉ liên hệ" not in row("Họ, chữ đệm")
    assert "☒ | Số điện thoại" in row("năm chết")  # cùng dòng với "Ngày, tháng, năm chết" trong mục 3.1
    assert "☒" not in row("Quan điểm chính trị")
    cb = rows.index(row("Chuyển dữ liệu cá nhân xuyên biên giới"))
    assert "Có ☒ / Không: ☐" in rows[cb + 1]
    assert "Lộ dữ liệu liên hệ" in row("1. Xác định các khía cạnh") and "Mã hóa khi truyền" in row("3. Các biện pháp")
    assert "rủi ro còn lại sau biện pháp" in row("4. Đánh giá hiệu quả")
    joined = "\n".join(rows)
    for vendor in ("Công ty TNHH Tin nhắn Nhanh", "Cloud CRM Asia Pte", "An Ninh 24/7", "Giao Hàng Lẹ"):
        assert vendor in joined, vendor


def test_export_03a(client):
    crm = _seed(client)["DPIA CRM khách hàng thân thiết"]
    client.put(f"/api/t/demo/dpia/{crm['id']}", json={**{k: crm[k] for k in ("title", "activity")},
                                                     "change_summary": "Bổ sung kênh Zalo OA", "change_reason": "Mở kênh mới"})
    text = _doc_text(client.get(f"/api/t/demo/export/03a/{crm['id']}").content)
    for want in ("THAY ĐỔI NỘI DUNG HỒ SƠ ĐÁNH GIÁ TÁC ĐỘNG", "Nội dung thay đổi: Bổ sung kênh Zalo OA",
                 "Lý do thay đổi: Mở kênh mới", "Tên tổ chức, doanh nghiệp: Công ty Cổ phần Bán lẻ Sen Vàng"):
        assert want in text, want


def test_export_09(client):
    _seed(client)
    ropas = {r["name"]: r for r in client.get("/api/t/demo/ropa").json()}
    assert client.get(f"/api/t/demo/export/09/{ropas['Tuyển dụng']['id']}").status_code == 422
    crm = ropas["CRM khách hàng thân thiết"]
    rows = _rows(docx.Document(io.BytesIO(client.get(f"/api/t/demo/export/09/{crm['id']}").content)).tables[0])
    row = lambda s: next(r for r in rows if s in r)  # noqa: E731
    assert "Tên tổ chức/cá nhân (tiếng Việt): Công ty Cổ phần Bán lẻ Sen Vàng" in row("tiếng Việt")
    kinds = row("1.1. Chuyển giao")
    assert "nhà cung cấp dịch vụ ở nước ngoài ☒" in kinds and "ngoài lãnh thổ nước Cộng hòa xã hội chủ nghĩa Việt Nam ☐" in kinds
    assert "cá nhân: Khách hàng" in kinds and "Số lượng: 182.000" in kinds
    assert "quốc gia nhận: Singapore" in row("Luồng chuyển")
    assert "☒ | Họ, chữ đệm" in row("Họ, chữ đệm")
    i = rows.index(row("Đánh giá tổng quan tình hình"))
    assert "Quản lý thẻ thành viên" in rows[i + 1]
    i = rows.index(row("Cách thức xử lý và lưu trữ dữ liệu của Bên nhận"))
    assert "quốc gia: Singapore" in rows[i + 1]
    assert "Lộ dữ liệu liên hệ" in row("1. Xác định các khía cạnh")  # từ DPIA của hoạt động
    i = rows.index(row("II. THÔNG TIN CỦA BÊN NHẬN"))
    assert "Cloud CRM Asia Pte" in rows[i + 2] and "Singapore" in rows[i + 2]
    assert all("Tin nhắn Nhanh" not in r for r in rows[i:])  # không chuyển ra nước ngoài


def test_excel_export_has_no_formulas(client):
    import openpyxl
    payload = '=HYPERLINK("http://evil.example","Bấm")'
    client.post("/api/t/khach a/ropa", json={"name": payload, "purpose": "@SUM(1+1)"})
    ws = openpyxl.load_workbook(io.BytesIO(client.get("/api/t/khach a/export/ropa.xlsx").content)).active
    cells = [c for row in ws.iter_rows() for c in row if c.value is not None]
    assert all(c.data_type != "f" for c in cells)
    assert payload in [c.value for c in cells]  # vẫn giữ nguyên chữ người dùng nhập


def test_login_lockout(client):
    anon = TestClient(app)
    for _ in range(api_mod.MAX_FAILS_USER):
        assert anon.post("/api/auth/login", json={"username": "admin", "password": "sai"}).status_code == 401
    r = anon.post("/api/auth/login", json={"username": "ADMIN", "password": PW})
    assert r.status_code == 429  # khóa cả khi nhập đúng, không phân biệt hoa thường
    assert 0 < int(r.headers["retry-after"]) <= api_mod.LOCK_WINDOW + 1
    users.save_user("lan", "consultant", [], PW)
    assert anon.post("/api/auth/login", json={"username": "lan", "password": PW}).status_code == 200


def test_lockout_is_per_user_and_ip(client, monkeypatch):
    """Kẻ dò ở IP khác không khóa oan được tài khoản; IP do proxy báo (khi bật) được dùng làm khóa."""
    monkeypatch.setattr(api_mod, "_IP_HEADER", "CF-Connecting-IP")
    attacker, office = {"CF-Connecting-IP": "203.0.113.9"}, {"CF-Connecting-IP": "198.51.100.7"}
    anon = TestClient(app)
    for _ in range(api_mod.MAX_FAILS_USER):
        anon.post("/api/auth/login", json={"username": "admin", "password": "sai"}, headers=attacker)
    assert anon.post("/api/auth/login", json={"username": "admin", "password": PW}, headers=attacker).status_code == 429
    assert anon.post("/api/auth/login", json={"username": "admin", "password": PW}, headers=office).status_code == 200


def test_hardening_responses(client, monkeypatch):
    r = client.get("/api/auth/me")
    assert r.headers["cross-origin-opener-policy"] == "same-origin" and "strict-transport-security" not in r.headers
    r = client.get("/api/auth/me", headers={"X-Forwarded-Proto": "https"})
    assert r.headers["strict-transport-security"].startswith("max-age=31536000")
    r = TestClient(app).post("/api/auth/login", content=b"{khong-phai-json", headers={"Content-Type": "application/json"})
    assert r.status_code == 422 and r.json() == {"detail": "Dữ liệu gửi lên không hợp lệ"}
    for method, url in (("GET", "/api/auth/login"), ("GET", "/api/auth/logout"), ("PUT", "/api/khong-co")):
        r = client.request(method, url)
        assert r.status_code == 404 and "allow" not in r.headers, (method, url)
    assert client.get("/.well-known/security.txt").status_code == 404
    monkeypatch.setenv("BVDLCN_SECURITY_CONTACT", "mailto:security@example.com")
    body = client.get("/.well-known/security.txt").text
    assert "Contact: mailto:security@example.com" in body and "Expires: " in body
    if api_mod._DIST.is_dir():
        r = client.get("/login")
        assert r.status_code == 200 and "text/html" in r.headers["content-type"]
        assert client.get("/khong-co.js").status_code == 404


def test_security_headers_and_no_docs(client):
    r = client.get("/api/auth/me")
    for h in ("content-security-policy", "x-content-type-options", "x-frame-options", "referrer-policy"):
        assert h in r.headers, h
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"] and r.headers["cache-control"] == "no-store"
    anon = TestClient(app)
    assert anon.get("/openapi.json").status_code == 404
    # /docs, /redoc giờ rơi về index.html của giao diện (SPA), miễn không phải trang Swagger/ReDoc
    assert all("swagger" not in anon.get(u).text.lower() and "redoc" not in anon.get(u).text.lower()
               for u in ("/docs", "/redoc"))


def test_field_and_body_size_limits(client):
    r = client.post("/api/t/khach a/policy", json={"code": "X", "title": "x" * 501})
    assert r.status_code == 422 and "dài quá 500" in r.json()["detail"]
    assert client.post("/api/t/khach a/policy", json={"code": "X", "title": "t", "summary": "y" * 10_000}).status_code == 201
    r = client.post("/api/t/khach a/policy", content=b"{" + b" " * 1_100_000 + b"}", headers={"Content-Type": "application/json"})
    assert r.status_code == 413


@pytest.mark.parametrize("pw", ["1234567890", "Password123", "aaaaabbbbbb", "99999999999", "lan-rat-an-toan"])
def test_weak_passwords_rejected(client, pw):
    with pytest.raises(ValueError):
        users.save_user("lan", "viewer", [], pw)


def test_idle_session_expires(client, monkeypatch):
    assert client.get("/api/auth/me").status_code == 200
    import sqlite3
    old = (datetime.now() - timedelta(minutes=users.IDLE_MINUTES + 1)).isoformat()
    with sqlite3.connect(users.db_path()) as c:
        c.execute("UPDATE sessions SET last_seen=?", (old,))
    assert client.get("/api/auth/me").status_code == 401


def test_security_log_and_https_cookie(client):
    anon = TestClient(app)
    anon.post("/api/auth/login", json={"username": "admin", "password": "sai-mat-khau"})
    viewer = _login("xem", "viewer", ["khach a"])
    viewer.post("/api/t/khach a/policy", json={"code": "x", "title": "x"})
    assert viewer.get("/api/security-log").status_code == 403
    events = {(e["event"], e["username"]) for e in client.get("/api/security-log").json()}
    assert {("login_failed", "admin"), ("forbidden", "xem"), ("login_ok", "admin")} <= events
    r = TestClient(app).post("/api/auth/login", json={"username": "admin", "password": PW}, headers={"X-Forwarded-Proto": "https"})
    assert "secure" in r.headers["set-cookie"].lower().replace("samesite", "")


def test_account_management(client):
    client.post("/api/tenants", json={"name": "khach b"})
    r = client.post("/api/users", json={"username": "doitac.abc", "role": "viewer", "tenants": ["khach a"], "password": "Doi-tac-2026!"})
    assert r.status_code == 201 and r.json()["tenants"] == ["khach a"]
    assert client.post("/api/users", json={"username": "doitac.abc", "role": "viewer", "password": "Khac-hoan-toan-9"}).status_code == 422
    assert client.post("/api/users", json={"username": "x y", "role": "viewer", "password": "Doi-tac-2026!"}).status_code == 422
    assert client.post("/api/users", json={"username": "yeu", "role": "viewer", "password": "1234567890"}).status_code == 422
    assert client.post("/api/users", json={"username": "ma", "role": "viewer", "password": "Doi-tac-2026!"}).status_code == 422
    assert client.post("/api/users", json={"username": "ghost", "role": "viewer", "tenants": ["khong co"], "password": "Doi-tac-2026!"}).status_code == 422

    partner = TestClient(app)
    assert partner.post("/api/auth/login", json={"username": "doitac.abc", "password": "Doi-tac-2026!"}).status_code == 200
    assert partner.get("/api/tenants").json() == ["khach a"]
    assert partner.get("/api/users").status_code == 403
    # đổi vai trò, khách hàng có hiệu lực ngay; đặt lại mật khẩu thì đăng xuất mọi phiên
    client.put("/api/users/doitac.abc", json={"role": "consultant", "tenants": ["khach b"]})
    assert partner.get("/api/tenants").json() == ["khach b"]
    client.put("/api/users/doitac.abc", json={"role": "consultant", "tenants": ["khach b"], "password": "Mat-khau-moi-77"})
    assert partner.get("/api/auth/me").status_code == 401

    assert client.put("/api/users/admin", json={"role": "viewer"}).status_code == 422  # tự hạ quyền
    assert client.delete("/api/users/admin").status_code == 422  # tự xóa
    assert client.put("/api/users/khong-co", json={"role": "viewer"}).status_code == 404
    assert client.delete("/api/users/doitac.abc").status_code == 204
    assert [u["username"] for u in client.get("/api/users").json()] == ["admin"]
    events = [e["event"] for e in client.get("/api/security-log").json()]
    assert {"user_created", "user_updated", "user_deleted"} <= set(events)


def test_last_admin_cannot_be_demoted(client):
    users.save_user("boss2", "admin", password="Boss-hai-2026!")
    other = TestClient(app)
    assert other.post("/api/auth/login", json={"username": "boss2", "password": "Boss-hai-2026!"}).status_code == 200
    assert other.put("/api/users/admin", json={"role": "viewer"}).status_code == 200  # còn boss2 là admin
    # admin gốc giờ là viewer; boss2 là admin duy nhất nên không bị hạ (kể cả không tự hạ)
    assert other.put("/api/users/boss2", json={"role": "viewer"}).status_code == 422
    assert client.get("/api/users").status_code == 403
