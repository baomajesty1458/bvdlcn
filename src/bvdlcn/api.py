"""REST API cho chương trình BVDLCN nhiều khách hàng.

Chạy: python server.py  (mặc định chỉ nghe 127.0.0.1:8600).
Mọi request /api (trừ đăng nhập) cần phiên đăng nhập: tạo tài khoản bằng scripts/manage_users.py."""
from __future__ import annotations

import io
import re
import os
import time
from collections import defaultdict, deque
from urllib.parse import quote

from openpyxl import Workbook
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import PROJECT_ROOT, create_project, list_projects
from . import dashboard, users
from .forms import EXPORTERS, FORMS, blank_form
from .schema import PILLARS, RESOURCES
from .store import NotFound, PrivacyStore

# /docs, /redoc, /openapi.json lộ toàn bộ cấu trúc API cho người chưa đăng nhập: chỉ bật khi phát triển.
_DOCS = os.environ.get("BVDLCN_API_DOCS") == "1"
app = FastAPI(title="Quản trị bảo vệ dữ liệu cá nhân", version="0.1.0",
              docs_url="/docs" if _DOCS else None, redoc_url="/redoc" if _DOCS else None,
              openapi_url="/openapi.json" if _DOCS else None)

# CSP: chỉ tải mã từ chính máy chủ; font từ Google Fonts; style nội tuyến cần cho thuộc tính style của React.
_CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; connect-src 'self'; object-src 'none'; "
        "base-uri 'self'; form-action 'self'; frame-ancestors 'none'")
SECURITY_HEADERS = {"Content-Security-Policy": _CSP, "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
                    "Referrer-Policy": "no-referrer", "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
                    "Cross-Origin-Opener-Policy": "same-origin", "Cross-Origin-Resource-Policy": "same-origin"}
# HSTS chỉ gửi khi đang chạy HTTPS (trình duyệt bỏ qua HSTS qua HTTP). Không thêm "preload": đó là cam kết khó rút
# lại cho mọi tên miền con, hãy tự nộp ở hstspreload.org khi chắc chắn.
HSTS = "max-age=31536000; includeSubDomains"


MAX_BODY = 1_000_000  # 1 MB: đủ cho mọi bản ghi; chặn request khổng lồ trước khi đọc


@app.middleware("http")
async def _security_headers(request: Request, call_next):
    size = request.headers.get("content-length")
    if size and size.isdigit() and int(size) > MAX_BODY:
        response = JSONResponse({"detail": "Dữ liệu gửi lên quá lớn"}, status_code=413)
    else:
        response = await call_next(request)
    for k, v in SECURITY_HEADERS.items():
        response.headers.setdefault(k, v)
    if _https(request):
        response.headers.setdefault("Strict-Transport-Security", HSTS)
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")  # dữ liệu cá nhân: không lưu vào bộ nhớ đệm
    return response


@app.exception_handler(NotFound)
async def _not_found(_: Request, e: NotFound):
    return JSONResponse({"detail": e.args[0]}, status_code=404)


@app.exception_handler(ValueError)
async def _invalid(_: Request, e: ValueError):
    return JSONResponse({"detail": str(e)}, status_code=422)


@app.exception_handler(RequestValidationError)
async def _bad_request(_: Request, e: RequestValidationError):
    # Không trả lại chi tiết của Pydantic (loc, input, kiểu lỗi): chỉ lộ cấu trúc request cho người dò.
    return JSONResponse({"detail": "Dữ liệu gửi lên không hợp lệ"}, status_code=422)


COOKIE = "dpms_session"


def _token(request: Request) -> str:
    return request.cookies.get(COOKIE, "")


def auth(request: Request) -> dict:
    """Người dùng đã đăng nhập (cookie phiên HttpOnly, SameSite=Strict để chặn CSRF)."""
    token = _token(request)
    user = users.session_user(token) if token else None
    if not user:
        raise HTTPException(401, "Chưa đăng nhập hoặc phiên đã hết hạn")
    return user


# Sau Cloudflare/reverse proxy, request.client.host là IP của proxy: mọi người dùng chung một IP và bị khóa cùng nhau.
# BVDLCN_CLIENT_IP_HEADER (vd CF-Connecting-IP) chỉ được đặt khi máy chủ gốc CHỈ nhận kết nối từ proxy đó,
# nếu không kẻ tấn công tự gửi header này để đổi IP tùy ý.
_IP_HEADER = os.environ.get("BVDLCN_CLIENT_IP_HEADER", "").strip()


def _ip(request: Request) -> str:
    if _IP_HEADER and (v := request.headers.get(_IP_HEADER, "").split(",")[0].strip()):
        return v[:64]
    return request.client.host if request.client else "?"


def admin(request: Request, user: dict = Depends(auth)) -> dict:
    if user["role"] != "admin":
        users.log_event("forbidden", user["username"], _ip(request), f"{request.method} {request.url.path}")
        raise HTTPException(403, "Chỉ quản trị viên được thực hiện")
    return user


def access(t: str, request: Request, user: dict = Depends(auth)) -> str:
    """Kiểm tra quyền trên khách hàng t; trả về tên người thao tác để ghi audit."""
    if not users.can_access(user, t):
        users.log_event("forbidden", user["username"], _ip(request), f"{request.method} {request.url.path}")
        raise HTTPException(403, f"Không có quyền với khách hàng '{t}'")
    if user["role"] == "viewer" and request.method not in ("GET", "HEAD"):
        users.log_event("forbidden", user["username"], _ip(request), f"{request.method} {request.url.path}")
        raise HTTPException(403, "Tài khoản chỉ đọc")
    return user["username"]


# Khóa tạm khi đăng nhập sai nhiều lần:
# - theo cặp (tài khoản, IP): chống dò mật khẩu mà người khác IP không khóa oan được tài khoản đó;
# - theo IP với ngưỡng cao: chống dò nhiều tài khoản và không chạy scrypt cho request bị khóa (chống nghẽn CPU),
#   ngưỡng đủ rộng để cả văn phòng chung NAT không bị khóa vì vài người gõ sai.
# shortcut: bộ đếm trong bộ nhớ của một tiến trình; chạy nhiều worker/máy chủ thì chuyển sang Redis hoặc bảng SQLite.
LOCK_WINDOW = 15 * 60
MAX_FAILS_USER = 5
MAX_FAILS_IP = 50
_FAILS: dict[str, deque] = defaultdict(deque)


def _recent(key: str, now: float) -> deque:
    q = _FAILS[key]
    while q and q[0] < now - LOCK_WINDOW:
        q.popleft()
    return q


@app.post("/api/auth/login")
def do_login(body: dict, request: Request, response: Response):
    username = str(body.get("username", "")).strip().lower()[:64]
    ip = _ip(request)
    keys = (f"u:{username}|ip:{ip}", f"ip:{ip}")
    now = time.time()
    for key, limit in zip(keys, (MAX_FAILS_USER, MAX_FAILS_IP)):
        q = _recent(key, now)
        if len(q) >= limit:
            users.log_event("login_locked", username, ip)
            wait = int(q[-limit] + LOCK_WINDOW - now) + 1
            raise HTTPException(429, f"Tạm khóa đăng nhập {(wait + 59) // 60} phút do nhập sai nhiều lần",
                                headers={"Retry-After": str(wait)})
    found = users.login(username, str(body.get("password", "")))
    if not found:
        for k in keys:
            _FAILS[k].append(now)
        users.log_event("login_failed", username, _ip(request))
        raise HTTPException(401, "Sai tên đăng nhập hoặc mật khẩu")
    _FAILS.pop(keys[0], None)
    users.log_event("login_ok", username, _ip(request))
    token, user = found
    response.set_cookie(COOKIE, token, max_age=users.SESSION_HOURS * 3600, httponly=True, samesite="strict",
                        secure=_https(request), path="/api")
    return user


def _https(request: Request) -> bool:
    """Cookie Secure khi chạy sau HTTPS (trực tiếp hoặc qua reverse proxy) hoặc khi ép bằng biến môi trường."""
    return (os.environ.get("BVDLCN_COOKIE_SECURE") == "1" or request.url.scheme == "https"
            or request.headers.get("x-forwarded-proto") == "https")


@app.get("/api/security-log")
def get_security_log(limit: int = 200, _: dict = Depends(admin)):
    return users.security_log(min(max(limit, 1), 2000))


# --- Quản lý tài khoản (chỉ admin). Mọi thay đổi ghi vào nhật ký bảo mật kèm người thực hiện.
_USERNAME = re.compile(r"^[\w.@-]{3,64}$")


def _account(body: dict, username: str, me: dict, request: Request, creating: bool) -> dict:
    role = str(body.get("role", ""))
    tenants = [str(x) for x in body.get("tenants") or []]
    unknown = sorted(set(tenants) - set(list_projects()))
    if unknown:
        raise ValueError(f"Không có khách hàng: {', '.join(unknown)}")
    existing = {u["username"].lower(): u for u in users.list_users()}
    old = existing.get(username.lower())
    if creating and old:
        raise ValueError(f"Tài khoản '{username}' đã tồn tại")
    if not creating and not old:
        raise NotFound(f"Không có tài khoản '{username}'")
    if old and old["role"] == "admin" and role != "admin":
        if old["username"].lower() == me["username"].lower():
            raise ValueError("Không tự hạ quyền quản trị của chính mình")
        if sum(u["role"] == "admin" for u in existing.values()) <= 1:
            raise ValueError("Phải còn ít nhất một quản trị viên")
    password = body.get("password") or None
    user = users.save_user(old["username"] if old else username, role, [] if role == "admin" else tenants,
                           str(password) if password else None)
    detail = f"{'tạo' if creating else 'sửa'} {user['username']} ({role})" + ("; đặt lại mật khẩu" if password and not creating else "")
    users.log_event("user_created" if creating else "user_updated", me["username"], _ip(request), detail)
    return user


@app.get("/api/users")
def list_accounts(_: dict = Depends(admin)):
    return users.list_users()


@app.post("/api/users", status_code=201)
def create_account(body: dict, request: Request, me: dict = Depends(admin)):
    username = str(body.get("username", "")).strip()
    if not _USERNAME.match(username):
        raise ValueError("Tên đăng nhập 3–64 ký tự: chữ, số, '.', '_', '-', '@'")
    if not body.get("password"):
        raise ValueError("Tài khoản mới cần mật khẩu")
    return _account(body, username, me, request, creating=True)


@app.put("/api/users/{username}")
def update_account(username: str, body: dict, request: Request, me: dict = Depends(admin)):
    return _account(body, username, me, request, creating=False)


@app.delete("/api/users/{username}", status_code=204)
def delete_account(username: str, request: Request, me: dict = Depends(admin)):
    if username.lower() == me["username"].lower():
        raise ValueError("Không tự xóa tài khoản của chính mình")
    if not users.delete_user(username):
        raise NotFound(f"Không có tài khoản '{username}'")
    users.log_event("user_deleted", me["username"], _ip(request), f"xóa {username}")
    return Response(status_code=204)


@app.post("/api/auth/logout", status_code=204)
def do_logout(request: Request):
    if token := _token(request):
        users.logout(token)
    r = Response(status_code=204)
    r.delete_cookie(COOKIE, path="/api")
    return r


@app.get("/api/auth/me")
def me(user: dict = Depends(auth)):
    return user


def _store(t: str) -> PrivacyStore:
    return PrivacyStore.for_tenant(t)


def _kind(kind: str) -> str:
    if kind not in RESOURCES:
        raise NotFound(f"Không có module '{kind}'")
    return kind


@app.get("/api/meta")
def meta(_: dict = Depends(auth)):
    return {"pillars": PILLARS, "resources": [r.meta() for r in RESOURCES.values()], "forms": FORMS,
            "exporters": {code: kind for code, (kind, _) in EXPORTERS.items()}}


@app.get("/api/tenants")
def tenants(user: dict = Depends(auth)):
    return [t for t in list_projects() if users.can_access(user, t)]


@app.post("/api/tenants", status_code=201)
def new_tenant(body: dict, _: dict = Depends(admin)):
    return {"name": create_project(str(body.get("name", ""))).name}


@app.get("/api/t/{t}/dashboard")
def get_dashboard(t: str, _: str = Depends(access)):
    return dashboard.build(_store(t))


@app.get("/api/t/{t}/audit")
def get_audit(t: str, limit: int = 200, _: str = Depends(access)):
    return _store(t).audit_log(min(max(limit, 1), 2000))


def _file(content: bytes, name: str, media: str) -> Response:
    return Response(content, media_type=media,
                    headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(name)}"})


@app.get("/api/forms/{code}/blank")
def form_blank(code: str, _: dict = Depends(auth)):
    return _file(blank_form(code), f"Mau so {code} - ND 356-2025.docx",
                 "application/vnd.openxmlformats-officedocument.wordprocessingml.document")


@app.get("/api/t/{t}/export/ropa.xlsx")
def export_ropa(t: str, _: str = Depends(access)):
    res = RESOURCES["ropa"]
    wb = Workbook()
    ws = wb.active
    ws.title = "RoPA"
    ws.append([f.label for f in res.fields])
    for r in reversed(_store(t).list("ropa")):
        ws.append([", ".join(r[f.name]) if isinstance(r.get(f.name), list) else r.get(f.name) for f in res.fields])
    # Chặn chèn công thức (CSV/formula injection): chữ người dùng nhập bắt đầu bằng "=" luôn được lưu là chữ.
    for row in ws.iter_rows():
        for cell in row:
            if cell.data_type == "f":
                cell.data_type = "s"
    buf = io.BytesIO()
    wb.save(buf)
    return _file(buf.getvalue(), f"RoPA - {t}.xlsx",
                 "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@app.get("/api/t/{t}/export/{form}/{rid}")
def export_form(t: str, form: str, rid: int, _: str = Depends(access)):
    if form not in EXPORTERS:
        raise NotFound(f"Chưa hỗ trợ xuất Mẫu {form}")
    _, fn = EXPORTERS[form]
    return _file(fn(_store(t), rid), f"Mau so {form} - {t} - {rid}.docx",
                 "application/vnd.openxmlformats-officedocument.wordprocessingml.document")


@app.get("/api/t/{t}/{kind}")
def list_records(t: str, kind: str, _: str = Depends(access)):
    return _store(t).list(_kind(kind))


@app.post("/api/t/{t}/{kind}", status_code=201)
def create_record(t: str, kind: str, body: dict, actor: str = Depends(access)):
    return _store(t).create(_kind(kind), body, actor)


@app.get("/api/t/{t}/{kind}/{rid}")
def get_record(t: str, kind: str, rid: int, _: str = Depends(access)):
    return _store(t).get(_kind(kind), rid)


@app.put("/api/t/{t}/{kind}/{rid}")
def update_record(t: str, kind: str, rid: int, body: dict, actor: str = Depends(access)):
    return _store(t).update(_kind(kind), rid, body, actor)


@app.delete("/api/t/{t}/{kind}/{rid}", status_code=204)
def delete_record(t: str, kind: str, rid: int, actor: str = Depends(access)):
    _store(t).delete(_kind(kind), rid, actor)
    return Response(status_code=204)


@app.api_route("/api/{path:path}", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
               include_in_schema=False)
def api_not_found(path: str):
    # Đường /api không tồn tại hoặc sai phương thức: luôn 404 JSON, không rơi xuống phần phục vụ giao diện.
    raise HTTPException(404, "Không tìm thấy")


@app.get("/.well-known/security.txt", include_in_schema=False)
def security_txt():
    """RFC 9116: nơi báo lỗ hổng. Bật bằng BVDLCN_SECURITY_CONTACT (vd mailto:security@ten-mien.vn)."""
    contact = os.environ.get("BVDLCN_SECURITY_CONTACT", "").strip()
    if not contact:
        raise HTTPException(404, "Không tìm thấy")
    expires = time.strftime("%Y-%m-%dT00:00:00Z", time.gmtime(time.time() + 365 * 86400))
    return PlainTextResponse(f"Contact: {contact}\nExpires: {expires}\nPreferred-Languages: vi, en\n")


class _SPA(StaticFiles):
    """Đường không phải file (vd /login) trả index.html để giao diện tự xử lý, thay vì 404."""
    async def get_response(self, path, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as e:
            if e.status_code == 404 and "." not in path.rsplit("/", 1)[-1]:
                return FileResponse(_DIST / "index.html")
            raise


# Bản build của giao diện React (web/dist) được phục vụ cùng cổng khi có.
_DIST = PROJECT_ROOT / "web" / "dist"
if _DIST.is_dir():
    app.mount("/", _SPA(directory=_DIST, html=True), name="web")
