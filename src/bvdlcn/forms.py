"""Xuất biểu mẫu Nghị định 356/2025/NĐ-CP (.docx) từ dữ liệu của tenant.

Điền vào các chỗ "......" của mẫu gốc trong config/nd356/, giữ nguyên định dạng (kể cả số chú thích).
Giá trị nào chưa có thì giữ nguyên dấu chấm để người dùng tự điền."""
from __future__ import annotations

import copy
import io
import re
from datetime import date, datetime
from typing import Callable

import docx
from docx.table import _Row

from .config import PROJECT_ROOT
from .schema import TRANSFER_TYPES
from .store import NotFound, PrivacyStore

TEMPLATES = PROJECT_ROOT / "config" / "nd356"
DOTS = re.compile(r"\.{3,}|…+")
# Danh mục hồ sơ và biểu mẫu (Phụ lục Nghị định 356/2025/NĐ-CP), theo đúng thứ tự trong văn bản.
FORMS = {
    "01a": "Thông báo gửi hồ sơ đánh giá tác động chuyển dữ liệu cá nhân xuyên biên giới đối với tổ chức",
    "01b": "Thông báo gửi hồ sơ đánh giá tác động chuyển dữ liệu cá nhân xuyên biên giới đối với cá nhân",
    "02a": "Thông báo gửi hồ sơ đánh giá tác động xử lý dữ liệu cá nhân đối với tổ chức",
    "02b": "Thông báo gửi hồ sơ đánh giá tác động xử lý dữ liệu cá nhân đối với cá nhân",
    "03a": "Thông báo cập nhật hồ sơ đánh giá tác động đối với tổ chức",
    "03b": "Thông báo cập nhật hồ sơ đánh giá tác động đối với cá nhân",
    "04": "Đơn đề nghị cấp Giấy chứng nhận đủ điều kiện kinh doanh dịch vụ xử lý dữ liệu cá nhân",
    "05": "Quyết định cấp Giấy chứng nhận đủ điều kiện kinh doanh dịch vụ xử lý dữ liệu cá nhân",
    "06": "Đơn đề nghị cấp lại, cấp đổi Giấy chứng nhận đủ điều kiện kinh doanh dịch vụ xử lý dữ liệu cá nhân",
    "07": "Quyết định thu hồi Giấy chứng nhận đủ điều kiện kinh doanh dịch vụ xử lý dữ liệu cá nhân",
    "08": "Thông báo vi phạm quy định về bảo vệ dữ liệu cá nhân",
    "09": "Báo cáo đánh giá tác động chuyển dữ liệu cá nhân xuyên biên giới",
    "10": "Báo cáo đánh giá tác động xử lý dữ liệu cá nhân",
}
DECREE = TEMPLATES / "nd356_2025.docx"  # văn bản gốc của Nghị định, tách từng mẫu trống từ phần Phụ lục
_MARK = re.compile(r"^Mẫu (số )?\d")


def blank_form(code: str) -> bytes:
    """Mẫu trống đúng như trong Phụ lục: giữ đoạn từ dòng "Mẫu số <code>" tới trước mẫu kế tiếp."""
    if code not in FORMS:
        raise NotFound(f"Không có Mẫu {code}")
    doc = docx.Document(DECREE)
    body = doc.element.body
    kids = list(body.iterchildren())
    starts = [i for i, el in enumerate(kids)
              if el.tag.endswith("}p") and _MARK.match("".join(el.itertext()).strip())]
    if len(starts) != len(FORMS):
        raise ValueError(f"Không nhận ra phần Phụ lục trong {DECREE.name} ({len(starts)} mẫu)")
    n = list(FORMS).index(code)
    keep = range(starts[n], starts[n + 1] if n + 1 < len(starts) else len(kids))
    for i, el in enumerate(kids):
        if i not in keep and not el.tag.endswith("}sectPr"):
            body.remove(el)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def fill_span(text: str, vals: list[str]) -> tuple[str, str] | None:
    """(find, replace) thay lần lượt từng đoạn dấu chấm bằng vals; giá trị rỗng giữ nguyên dấu chấm."""
    ms = list(DOTS.finditer(text))
    if not ms or not any(vals):
        return None
    vals = (list(vals) + [""] * len(ms))[:len(ms)]
    out, pos = [], ms[0].start()
    for m, v in zip(ms, vals):
        out.append(text[pos:m.start()])
        if not v:
            v = m.group()
        else:
            before = text[m.start() - 1] if m.start() else " "
            after = text[m.end()] if m.end() < len(text) else " "
            if (before.isalnum() or before == ":") and v[:1].isalnum():
                v = " " + v
            if after.isalpha() or after == "(":
                v += " "
        out.append(v)
        pos = m.end()
    return text[ms[0].start():ms[-1].end()], "".join(out)


def replace_in_paragraph(p, old: str, new: str) -> bool:
    """Thay chuỗi có thể trải qua nhiều run; phần thay mới mang định dạng của run đầu tiên."""
    text = "".join(r.text for r in p.runs)
    i = text.find(old)
    if i < 0:
        return False
    j, pos, first = i + len(old), 0, True
    for r in p.runs:
        s, e = pos, pos + len(r.text)
        pos = e
        if e <= i or s >= j:
            continue
        a, b = max(i, s) - s, min(j, e) - s
        r.text = r.text[:a] + (new if first else "") + r.text[b:]
        first = False
    return True


def _paragraphs(doc):
    yield from doc.paragraphs
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                yield from cell.paragraphs


def _fmt_d(v) -> list[str]:
    if not v:
        return ["", "", ""]
    d = date.fromisoformat(str(v)[:10])
    return [f"{d.day:02d}", f"{d.month:02d}", str(d.year)]


def _fmt_dt(v) -> str:
    if not v:
        return ""
    x = datetime.fromisoformat(str(v))
    return f"{x.hour:02d} giờ {x.minute:02d} phút ngày {x:%d/%m/%Y}"


Rule = tuple[Callable[[str], bool], Callable[[], list[str]]]


def _render(template: str, rules: list[Rule], org: dict, dpo: dict) -> bytes:
    doc = docx.Document(TEMPLATES / template)
    today = date.today()
    head = [org.get("city", ""), f"{today.day:02d}", f"{today.month:02d}", str(today.year)]
    common: list[Rule] = [
        (lambda t: t.startswith("TÊN TỔ CHỨC"), None),  # xử lý riêng: không có dấu chấm
        # dòng địa danh, ngày: chung ô với quốc hiệu (02a, 08) hoặc dòng riêng (01a)
        (lambda t: "ngày ... tháng" in t and ("Hạnh phúc" in t or DOTS.match(t) is not None), lambda: head),
        (lambda t: t.startswith("Thực hiện quy định về bảo vệ dữ liệu"), lambda: [org.get("name", "")]),
        (lambda t: DOTS.match(t) is not None and "xin cam kết" in t, lambda: [org.get("name", "")]),
        (lambda t: t.startswith("- Địa chỉ trụ sở chính"), lambda: [org.get("hq", "")]),
        (lambda t: t.startswith("- Địa chỉ trụ sở giao dịch"), lambda: [org.get("office", "")]),
        (lambda t: t.startswith("- Quyết định thành lập"),
         lambda: [org.get("reg_no", ""), org.get("reg_issuer", ""), *_fmt_d(org.get("reg_date")), org.get("reg_place", "")]),
        (lambda t: t.startswith("- Mã số thuế"), lambda: [org.get("tax_code", "")]),
        (lambda t: t.startswith("- Điện thoại"), lambda: [org.get("phone", ""), org.get("website", "")]),
        (lambda t: t.startswith("Họ và tên"), lambda: [dpo.get("name", "")]),
        (lambda t: t.startswith(("Chức vụ", "Chức danh")), lambda: [dpo.get("title", "")]),
        (lambda t: t.startswith("Số điện thoại liên lạc"), lambda: [dpo.get("phone", "")]),
        (lambda t: t.startswith("Email"), lambda: [dpo.get("email", "")]),
    ]
    for p in _paragraphs(doc):
        t = p.text.strip()
        if t.startswith("TÊN TỔ CHỨC") and org.get("name"):
            replace_in_paragraph(p, "TÊN TỔ CHỨC", org["name"].upper())
            continue
        for match, values in rules + common:
            if values and match(t):
                span = fill_span(p.text, values())
                if span:
                    replace_in_paragraph(p, *span)
                break
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _context(store: PrivacyStore) -> tuple[dict, dict]:
    org = store.singleton("org") or {}
    dpo = {}
    if org.get("dpo"):
        try:
            dpo = store.get("person", org["dpo"])
        except NotFound:
            dpo = {}
    return org, dpo


def _attachments(text: str | None, default: list[str]) -> Callable[[], list[str]]:
    items = [x.strip() for x in (text or "").splitlines() if x.strip()] or default
    queue = iter(items)
    return lambda: [next(queue, "")]


def form_02a(store: PrivacyStore, dpia_id: int) -> bytes:
    dpia = store.get("dpia", dpia_id)
    org, dpo = _context(store)
    nxt = _attachments(dpia.get("attachments"), [f"Hồ sơ đánh giá tác động xử lý dữ liệu cá nhân: {dpia['title']}"])
    names = " – ".join(x for x in (org.get("name"), org.get("en_name")) if x)
    rules: list[Rule] = [
        (lambda t: t.startswith("- Tên tổ chức, doanh nghiệp"), lambda: [names]),
        (lambda t: t.startswith("- Loại hình doanh nghiệp"), lambda: [org.get("org_type", "")]),
        (lambda t: t.startswith("- Người đại diện theo pháp luật"), lambda: [org.get("legal_rep", "")]),
        (lambda t: t.startswith("- Bộ phận, nhân sự bảo vệ"), lambda: [org.get("dpo_unit", "")]),
        (lambda t: t.startswith(("a)", "b)")), nxt),
    ]
    return _render("mau_02a.docx", rules, org, dpo)


def form_08(store: PrivacyStore, incident_id: int) -> bytes:
    inc = store.get("incident", incident_id)
    org, dpo = _context(store)
    nxt = _attachments(inc.get("attachments"), [])
    types = ", ".join(inc.get("data_types") or [])
    count = f"{inc['subject_count']:,}".replace(",", ".") + " chủ thể" if inc.get("subject_count") else ""
    rules: list[Rule] = [
        (lambda t: t.startswith("- Tên tổ chức, doanh nghiệp"), lambda: [org.get("name", "")]),
        (lambda t: t.startswith("- Thời gian"), lambda: [_fmt_dt(inc.get("occurred_at") or inc.get("detected_at"))]),
        (lambda t: t.startswith("- Địa điểm"), lambda: [inc.get("location", "")]),
        (lambda t: t.startswith("- Hành vi"), lambda: [inc.get("behavior", "")]),
        (lambda t: t.startswith("- Tổ chức, cá nhân liên quan"), lambda: [inc.get("parties", "")]),
        (lambda t: t.startswith("- Các loại dữ liệu cá nhân"), lambda: ["; ".join(x for x in (types, count) if x)]),
        (lambda t: t.startswith("- Nhân sự chịu trách nhiệm"), lambda: [org.get("dpo_unit", "")]),
        (lambda t: t.startswith("- Hậu quả"), lambda: [inc.get("consequences", "")]),
        (lambda t: t.startswith("- Biện pháp áp dụng"), lambda: [inc.get("measures", "")]),
        (lambda t: t.startswith(("a)", "b)")), nxt),
    ]
    return _render("mau_08.docx", rules, org, dpo)


def form_01a(store: PrivacyStore, ropa_id: int) -> bytes:
    """Mẫu 01a từ một hoạt động xử lý (RoPA) có chuyển dữ liệu ra nước ngoài."""
    ropa = store.get("ropa", ropa_id)
    if not ropa.get("cross_border"):
        raise ValueError("Hoạt động này không chuyển dữ liệu ra nước ngoài, không dùng Mẫu 01a")
    org, dpo = _context(store)
    dest = f" sang {ropa['country']}" if ropa.get("country") else ""
    default = [f"Hồ sơ đánh giá tác động chuyển dữ liệu cá nhân xuyên biên giới: {ropa['name']}{dest}"]
    if ropa.get("recipients"):
        default.append(f"Văn bản thỏa thuận với bên nhận dữ liệu: {ropa['recipients']}")
    nxt = _attachments(None, default)
    vi = " - ".join(x for x in (org.get("name"), org.get("short_name")) if x)
    rules: list[Rule] = [
        (lambda t: t.startswith("- Tên giao dịch tiếng Việt"), lambda: [vi]),
        (lambda t: t.startswith("- Tên giao dịch tiếng Anh"), lambda: [org.get("en_name", "")]),
        (lambda t: t.startswith("- Bộ phận, nhân sự bảo vệ"), lambda: [org.get("dpo_unit", "")]),
        (lambda t: t.startswith(("a)", "b)")), nxt),
    ]
    return _render("mau_01a.docx", rules, org, dpo)


def form_03a(store: PrivacyStore, dpia_id: int) -> bytes:
    """Mẫu 03a: thông báo thay đổi nội dung hồ sơ đánh giá tác động đã nộp."""
    dpia = store.get("dpia", dpia_id)
    org, dpo = _context(store)
    nxt = _attachments(dpia.get("attachments"), [f"Hồ sơ đánh giá tác động xử lý dữ liệu cá nhân (cập nhật): {dpia['title']}"])
    rules: list[Rule] = [
        (lambda t: t.startswith("THÔNG BÁO") and "THAY ĐỔI NỘI DUNG HỒ SƠ" in t,
         lambda: ["ĐÁNH GIÁ TÁC ĐỘNG XỬ LÝ DỮ LIỆU CÁ NHÂN"]),
        (lambda t: t.startswith("- Tên tổ chức, doanh nghiệp"), lambda: [org.get("name", "")]),
        (lambda t: t.startswith("- Nhân sự chịu trách nhiệm"), lambda: [org.get("dpo_unit", "")]),
        (lambda t: t.startswith("- Nội dung thay đổi"), lambda: [dpia.get("change_summary", "")]),
        (lambda t: t.startswith("- Lý do thay đổi"), lambda: [dpia.get("change_reason", "")]),
        (lambda t: t.startswith(("a)", "b)")), nxt),
    ]
    return _render("mau_03a.docx", rules, org, dpo)


# Mẫu 10 là một bảng lớn có ô gộp: tìm ô theo nhãn chứ không theo số dòng.
# Giá trị lựa chọn của RoPA -> đoạn chữ (viết thường) nằm trong nhãn dòng tương ứng của mục II.3.
_DATA_ROW = {
    "Họ tên": "họ, chữ đệm và tên", "Ngày sinh": "ngày, tháng, năm sinh", "Giới tính": "giới tính",
    "Nơi sinh": "nơi sinh", "Quốc tịch": "quốc tịch", "Địa chỉ liên hệ": "địa chỉ liên hệ",
    "Nơi thường trú/tạm trú": "nơi đăng ký t", "Số điện thoại": "số điện thoại", "Email": "các thông tin khác",
    "Số định danh cá nhân": "số định danh", "Số hộ chiếu": "số hộ chiếu", "Số giấy phép lái xe": "giấy phép lái xe",
    "Biển số xe": "biển số xe", "Hình ảnh cá nhân": "hình ảnh của cá nhân", "Tình trạng hôn nhân": "tình trạng hôn nhân",
    "Quan hệ gia đình": "quan hệ gia đình", "Tài khoản số": "tài khoản số", "Khác": "các thông tin khác",
    "Nguồn gốc chủng tộc, dân tộc": "chủng tộc", "Quan điểm chính trị": "chính trị", "Tôn giáo, tín ngưỡng": "tôn giáo",
    "Đời sống riêng tư": "đời sống riêng tư", "Sức khỏe": "sức khỏe", "Sinh trắc học, di truyền": "sinh trắc học",
    "Đời sống/xu hướng tình dục": "tình dục", "Tội phạm, vi phạm pháp luật": "tội phạm",
    "Vị trí định vị": "dịch vụ định vị", "Tài khoản định danh điện tử": "định danh điện tử",
    "Ảnh thẻ căn cước": "thẻ căn cước", "Tài khoản ngân hàng": "mật khẩu truy cập của tài khoản ngân hàng",
    "Thẻ ngân hàng, lịch sử giao dịch": "thông tin thẻ ngân hàng", "Tài chính, tín dụng, bảo hiểm": "thông tin tài chính",
    "Hành vi trên không gian mạng": "theo dõi hành vi",
}
# Phần B: tiêu đề bảng -> nhà cung cấp nào được kê vào bảng đó
_PARTIES_10 = (("I. THÔNG TIN CỦA BÊN KIỂM SOÁT", lambda v: v.get("role") == "Đồng kiểm soát"),
               ("II. THÔNG TIN CỦA BÊN XỬ LÝ", lambda v: v.get("role") == "Bên xử lý"),
               ("III. THÔNG TIN CỦA BÊN THỨ BA", lambda v: v.get("role") == "Bên thứ ba"))
_PARTIES_09 = (("II. THÔNG TIN CỦA BÊN NHẬN", lambda v: bool(v.get("cross_border"))),)


def _uniq(row) -> list:
    """Các ô khác nhau của một dòng (ô gộp xuất hiện nhiều lần trong row.cells)."""
    out = []
    for c in row.cells:
        if all(c._tc is not x._tc for x in out):
            out.append(c)
    return out


def _clean(s: str) -> str:
    return s.replace("\xa0", " ").strip()


def _set(cell, text: str) -> None:
    """Ghi text vào ô đang trống, giữ định dạng của run đầu."""
    if not text:
        return
    p = cell.paragraphs[0]
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r.text = ""
    else:
        p.add_run(text)


def _append(cell, text: str | None) -> None:
    for line in (text or "").splitlines():
        if line.strip():
            cell.add_paragraph(line.strip())


def _yes_no(cell, yes: bool) -> None:
    for p in cell.paragraphs:
        if "Có ☐ / Không: ☐" in p.text:
            replace_in_paragraph(p, "Có ☐ / Không: ☐", "Có ☒ / Không: ☐" if yes else "Có ☐ / Không: ☒")


def form_10(store: PrivacyStore, dpia_id: int) -> bytes:
    """Mẫu 10: Hồ sơ đánh giá tác động xử lý dữ liệu cá nhân, từ một DPIA và hoạt động xử lý (RoPA) của nó."""
    dpia = store.get("dpia", dpia_id)
    ropa = store.get("ropa", dpia["activity"])
    role = {"Bên kiểm soát": "1.1", "Bên kiểm soát và xử lý": "1.1", "Bên xử lý": "1.2", "Bên thứ ba": "1.3"}.get(ropa.get("role") or "")
    return _dossier(store, "mau_10.docx", ropa, dpia, role, _PARTIES_10)


def form_09(store: PrivacyStore, ropa_id: int) -> bytes:
    """Mẫu 09: Hồ sơ đánh giá tác động chuyển dữ liệu cá nhân xuyên biên giới, từ một hoạt động RoPA
    có chuyển ra nước ngoài; lấy thêm rủi ro, biện pháp, tài liệu từ DPIA mới nhất của hoạt động đó (nếu có)."""
    ropa = store.get("ropa", ropa_id)
    if not ropa.get("cross_border"):
        raise ValueError("Hoạt động này không chuyển dữ liệu ra nước ngoài, không dùng Mẫu 09")
    dpia = next((d for d in store.list("dpia") if d.get("activity") == ropa_id), {})
    kind = ropa.get("transfer_type")
    role = f"1.{TRANSFER_TYPES.index(kind) + 1}" if kind in TRANSFER_TYPES else ""
    return _dossier(store, "mau_09.docx", ropa, dpia, role, _PARTIES_09)


def _dossier(store: PrivacyStore, template_name: str, ropa: dict, dpia: dict, role: str, parties) -> bytes:
    """Điền Mẫu 09/10: hai mẫu chung khung (I. bên nộp, II. hoạt động, III. đánh giá, IV. phụ lục, Phần B).
    role: mục "1.x" được đánh dấu ☒ ở II.1 (rỗng = không đánh dấu, đối tượng chủ thể ghi dưới 1.1)."""
    org, dpo = _context(store)
    doc = docx.Document(TEMPLATES / template_name)
    table = doc.tables[0]
    rows = list(table.rows)  # ảnh chụp trước khi chèn dòng ở Phần B

    basic, sens = ropa.get("basic_data") or [], ropa.get("sensitive_data") or []
    subjects = ", ".join(ropa.get("subjects") or [])
    count = f"{ropa['subject_count']:,}".replace(",", ".") if ropa.get("subject_count") else ""
    target = role or "1.1"
    flow = "; ".join(x for x in (
        f"Hoạt động: {ropa['name']}", subjects and f"đối tượng: {subjects}", ropa.get("purpose") and f"mục đích: {ropa['purpose']}",
        basic and f"dữ liệu cơ bản: {', '.join(basic)}", sens and f"dữ liệu nhạy cảm: {', '.join(sens)}",
        ropa.get("systems") and f"hệ thống: {ropa['systems']}", ropa.get("recipients") and f"bên nhận: {ropa['recipients']}",
        ropa.get("cross_border") and ropa.get("country") and f"quốc gia nhận: {ropa['country']}") if x)
    receiver = "; ".join(x for x in (ropa.get("recipients") and f"Bên nhận: {ropa['recipients']}",
                                     ropa.get("country") and f"quốc gia: {ropa['country']}",
                                     ropa.get("systems") and f"hệ thống: {ropa['systems']}") if x)
    labels = {"Tên tổ chức/cá nhân (tiếng Việt):": org.get("name"), "Tên tổ chức/cá nhân (nước ngoài):": org.get("en_name"),
              "Tên tổ chức/cá nhân (viết tắt):": org.get("short_name"), "Mã số thuế:": org.get("tax_code"),
              "Địa chỉ (trụ sở chính):": org.get("hq"), "Điện thoại:": org.get("phone"), "Email:": org.get("email"),
              "Website:": org.get("website"), "Tên Bộ phận:": org.get("dpo_unit"),
              "Tổng số loại dữ liệu cá nhân cơ bản:": str(len(basic)), "Tổng số loại dữ liệu cá nhân nhạy cảm:": str(len(sens))}
    dpo_parts = {"Tên nhân sự:": dpo.get("name"), "Chức vụ:": dpo.get("title"),
                 "Điện thoại di động:": dpo.get("phone"), "Email cá nhân:": dpo.get("email")}
    want = [_DATA_ROW[x] for x in basic + sens if x in _DATA_ROW]
    res = dpia.get("_computed", {})
    effect = (f"Rủi ro ban đầu: {res['inherent_level']} (điểm {res['inherent_score']}); "
              f"rủi ro còn lại sau biện pháp: {res['residual_level']} (điểm {res['residual_score']})") if res.get("residual_level") else ""
    measures = [x for x in (ropa.get("security"), dpia.get("mitigation")) if x]
    impact_done: set[str] = set()
    in_data = False
    party = None
    clean = None  # bản sao một dòng dữ liệu Phần B còn trống, đúng lưới cột
    vendors = store.list("vendor")

    for i, row in enumerate(rows):
        cells = _uniq(row)
        head = _clean(cells[0].text)
        label = _clean(cells[1].text) if len(cells) > 1 else ""
        after = _uniq(rows[i + 1]) if i + 1 < len(rows) else []

        # I. thông tin bên nộp hồ sơ: "Nhãn:" -> thêm giá trị ngay sau nhãn
        for c in cells:
            for p in c.paragraphs:
                t = _clean(p.text)
                if labels.get(t):
                    p.add_run(("" if p.text[-1:].isspace() else " ") + labels[t])
                elif t.startswith(("Tên người đứng đầu", "Điện thoại di động")):
                    for k, v in dpo_parts.items():
                        if v and k in t:
                            replace_in_paragraph(p, k, f"{k} {v}")

        # II.1 vai trò và đối tượng chủ thể; II.2 luồng xử lý
        if head == "1" and "- Tên đối tượng" in cells[1].text:
            sec, done = "", False
            for p in cells[1].paragraphs:
                t = _clean(p.text)
                if t[:3] in ("1.1", "1.2", "1.3", "1.4", "1.5"):
                    sec = t[:3]
                    if sec == role:
                        replace_in_paragraph(p, "☐", "☒")
                elif sec == target and not done and t.startswith("- Tên đối tượng"):
                    replace_in_paragraph(p, "dữ liệu cá nhân:", f"dữ liệu cá nhân: {subjects}")
                    if count:
                        p.add_run(" " + count)
                    done = True
        if label.startswith("Luồng"):
            ps = cells[1].paragraphs
            at = next((j + 1 for j in range(len(ps) - 1) if _clean(ps[j].text).startswith(target)), len(ps) - 1)
            ps[at].add_run(flow)

        # II.3 đánh dấu loại dữ liệu: ô trống đứng ngay trước nhãn
        if head in ("3.1.", "3.2."):
            in_data = True
        elif head:
            in_data = False
        if in_data:
            for j in range(1, len(cells)):
                name = _clean(cells[j].text).lower()
                if name and not _clean(cells[j - 1].text) and any(w in name for w in want):
                    _set(cells[j - 1], "☒")

        # Ô nội dung nằm ở dòng ngay sau nhãn
        if len(after) > 1 and not _clean(after[1].text):
            if label.startswith("Sự đồng ý của chủ thể"):
                _set(after[1], ropa.get("consent_mechanism", ""))
            elif label.startswith("Nội dung quy định về việc lưu trữ") and ropa.get("retention"):
                _set(after[1], f"Thời hạn lưu trữ: {ropa['retention']}")
            elif label.startswith("Đánh giá tổng quan tình hình"):
                _set(after[1], ropa.get("purpose", ""))
            elif label.startswith("Cách thức xử lý và lưu trữ dữ liệu của Bên nhận"):
                _set(after[1], receiver)
            elif label.startswith("Biện pháp bảo vệ dữ liệu cá nhân (nêu rõ") and measures:
                lines = "\n".join(measures).splitlines()
                _set(after[1], lines[0])
                _append(after[1], "\n".join(lines[1:]))
        if len(after) > 1 and "Có ☐ / Không: ☐" in after[1].text:
            if label.startswith("Chuyển giao dữ liệu cá nhân (theo"):
                _yes_no(after[1], bool(ropa.get("recipients")))
            elif label.startswith("Chuyển dữ liệu cá nhân xuyên biên giới"):
                _yes_no(after[1], bool(ropa.get("cross_border")))

        # III. đánh giá tác động (điền phần 2.1: tác động đến chủ thể dữ liệu)
        if label.startswith("Đánh giá tổng quan tình hình") and len(after) > 1 and _clean(after[0].text):
            _append(cells[1], ropa.get("purpose"))  # Mẫu 10 không có dòng trống riêng cho mục này
        for prefix, value in (("1. Xác định các khía cạnh", dpia.get("risks")),
                              ("3. Các biện pháp", dpia.get("mitigation")), ("4. Đánh giá hiệu quả", effect)):
            if label.startswith(prefix) and prefix not in impact_done:
                _append(cells[1], value)
                impact_done.add(prefix)
        if head == "IV":
            _append(cells[1], dpia.get("attachments"))

        # Phần B: các bên liên quan, lấy từ danh sách bên thứ ba / nhà cung cấp theo vai trò
        for prefix, pick in parties:
            if head.startswith(prefix):
                party = pick
        if party and head == "STT":  # dòng tiêu đề cột của bảng cần kê
            cols = [next(k for k, x in enumerate(row.cells) if x._tc is c._tc) for c in cells]
            template, last = rows[i + 1], None
            if len(_uniq(template)) == len(cells):
                clean = copy.deepcopy(template._tr) if clean is None else clean
            elif clean is not None:  # dòng trống của bảng Bên thứ ba trong mẫu gốc lệch lưới: thay bằng dòng chuẩn
                tr = copy.deepcopy(clean)
                template._tr.addnext(tr)
                template._tr.getparent().remove(template._tr)
                template = _Row(tr, table)
            for n, v in enumerate(x for x in sorted(vendors, key=lambda v: v["id"]) if party(x)):
                tr = template._tr if n == 0 else copy.deepcopy(template._tr)
                if last is not None:
                    last._tr.addnext(tr)
                r = _Row(tr, table)
                vals = [str(n + 1), v.get("name", ""), v.get("tax_code", ""), "",
                        (v.get("dpa_ref") or "Đã ký") if v.get("dpa_signed") else "Chưa ký thỏa thuận",
                        v.get("service", ""), f"Chuyển ra nước ngoài: {v['country']}" if v.get("cross_border") and v.get("country") else ""]
                for col, val in zip(cols, vals):
                    _set(r.cells[col], val)
                last = r
            party = None

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


EXPORTERS = {"01a": ("ropa", form_01a), "02a": ("dpia", form_02a), "03a": ("dpia", form_03a),
             "08": ("incident", form_08), "09": ("ropa", form_09), "10": ("dpia", form_10)}
