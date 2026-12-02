"""Danh mục tài nguyên của chương trình bảo vệ dữ liệu cá nhân (BVDLCN).

Mỗi loại (kind) khai báo một lần ở RESOURCES: API dùng để kiểm tra dữ liệu, giao diện React đọc qua /api/meta
để tự dựng bảng và form. Trường `computed` được tính lại mỗi lần đọc (hạn chót, điểm rủi ro, quá hạn...)."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from typing import Any, Callable

PILLARS = ["Quy trình", "Chính sách", "Con người", "Công nghệ"]

# Theo danh mục tại Mẫu số 10, Nghị định 356/2025/NĐ-CP (rút gọn tên).
BASIC_DATA = ["Họ tên", "Ngày sinh", "Giới tính", "Nơi sinh", "Quốc tịch", "Địa chỉ liên hệ", "Nơi thường trú/tạm trú",
              "Số điện thoại", "Email", "Số định danh cá nhân", "Số hộ chiếu", "Số giấy phép lái xe", "Biển số xe",
              "Hình ảnh cá nhân", "Tình trạng hôn nhân", "Quan hệ gia đình", "Tài khoản số", "Khác"]
# Mục II.1 của Mẫu 09 (Nghị định 356): hình thức chuyển dữ liệu cá nhân xuyên biên giới, theo đúng thứ tự 1.1–1.5
TRANSFER_TYPES = ["Chuyển đến máy chủ đặt ở nước ngoài", "Lưu trữ, xử lý trên đám mây của nhà cung cấp nước ngoài",
                  "Thu thập tại Việt Nam, chuyển đến nền tảng ở nước ngoài", "Qua đối tác, đại lý trung gian tại Việt Nam",
                  "Trường hợp khác"]
SENSITIVE_DATA = ["Nguồn gốc chủng tộc, dân tộc", "Quan điểm chính trị", "Tôn giáo, tín ngưỡng", "Đời sống riêng tư",
                  "Sức khỏe", "Sinh trắc học, di truyền", "Đời sống/xu hướng tình dục", "Tội phạm, vi phạm pháp luật",
                  "Vị trí định vị", "Tài khoản định danh điện tử", "Ảnh thẻ căn cước", "Tài khoản ngân hàng",
                  "Thẻ ngân hàng, lịch sử giao dịch", "Tài chính, tín dụng, bảo hiểm", "Hành vi trên không gian mạng"]
SUBJECTS = ["Khách hàng", "Người lao động", "Ứng viên", "Đối tác", "Trẻ em", "Người dùng ứng dụng/website", "Khác"]
LIKERT = ["1", "2", "3", "4", "5"]

INCIDENT_NOTIFY_HOURS = 72
# shortcut: một SLA chung cho mọi loại yêu cầu của chủ thể; tách theo loại khi cần đúng từng thời hạn luật định.
DSR_SLA_HOURS = 72
TRAINING_VALID_DAYS = 365


@dataclass
class Field:
    name: str
    label: str
    type: str = "text"  # text|textarea|number|date|datetime|bool|select|multiselect|ref
    required: bool = False
    options: list[str] = field(default_factory=list)
    ref: str | None = None  # kind được tham chiếu khi type == "ref"
    help: str = ""
    list: bool = False  # hiện ở cột bảng danh sách


@dataclass
class Resource:
    kind: str
    label: str
    pillar: str
    fields: list[Field]
    title_field: str
    computed: Callable[[dict], dict] = lambda d: {}
    singleton: bool = False
    exports: list[str] = field(default_factory=list)  # mẫu NĐ356 xuất được từ bản ghi này

    def meta(self) -> dict:
        return {"kind": self.kind, "label": self.label, "pillar": self.pillar, "title_field": self.title_field,
                "singleton": self.singleton, "exports": self.exports, "fields": [asdict(f) for f in self.fields]}


# ------------------------------------------------------------------ helpers
def _dt(v: Any) -> datetime | None:
    if not v:
        return None
    try:
        return datetime.fromisoformat(str(v))
    except ValueError:
        return None


def _d(v: Any) -> date | None:
    x = _dt(v)
    return x.date() if x else None


def _now() -> datetime:
    return datetime.now()


def risk_level(score: int) -> str:
    return "Thấp" if score <= 6 else "Trung bình" if score <= 14 else "Cao"


# ------------------------------------------------------------------ computed fields
def _ropa(d: dict) -> dict:
    flags = []
    if d.get("sensitive_data"):
        flags.append("Có dữ liệu nhạy cảm")
    if d.get("cross_border"):
        flags.append("Chuyển dữ liệu xuyên biên giới – cần hồ sơ Mẫu 01a")
    if d.get("legal_basis") == "Sự đồng ý của chủ thể" and not d.get("consent_mechanism"):
        flags.append("Thiếu mô tả cơ chế lấy sự đồng ý")
    return {"flags": flags}


def _dpia(d: dict) -> dict:
    inh = int(d.get("likelihood") or 0) * int(d.get("impact") or 0)
    res = int(d.get("residual_likelihood") or 0) * int(d.get("residual_impact") or 0)
    nxt = _d(d.get("next_review"))
    return {"inherent_score": inh, "inherent_level": risk_level(inh) if inh else "",
            "residual_score": res, "residual_level": risk_level(res) if res else "",
            "overdue": bool(nxt and nxt < _now().date())}


def _policy(d: dict) -> dict:
    due = _d(d.get("review_due"))
    return {"overdue": bool(due and due < _now().date() and d.get("status") != "Hết hiệu lực")}


def _consent(d: dict) -> dict:
    return {"active": bool(d.get("given_at")) and not d.get("withdrawn_at")}


def _deadline(start_key: str, hours: int, done: Callable[[dict], bool]) -> Callable[[dict], dict]:
    def calc(d: dict) -> dict:
        start = _dt(d.get(start_key))
        if not start:
            return {"due_at": "", "hours_left": None, "overdue": False}
        due = start + timedelta(hours=hours)
        left = round((due - _now()).total_seconds() / 3600, 1)
        return {"due_at": due.isoformat(timespec="minutes"), "hours_left": None if done(d) else left,
                "overdue": not done(d) and left < 0}
    return calc


_dsr = _deadline("received_at", DSR_SLA_HOURS, lambda d: d.get("status") in ("Hoàn thành", "Từ chối"))
_incident = _deadline("detected_at", INCIDENT_NOTIFY_HOURS, lambda d: bool(d.get("notified_at")))


def _person(d: dict) -> dict:
    last = _d(d.get("last_training"))
    due = last + timedelta(days=TRAINING_VALID_DAYS) if last else None
    return {"training_due": due.isoformat() if due else "", "training_overdue": due is None or due < _now().date()}


def _vendor(d: dict) -> dict:
    flags = []
    if not d.get("dpa_signed"):
        flags.append("Chưa ký thỏa thuận xử lý dữ liệu (DPA)")
    if d.get("cross_border"):
        flags.append("Nhận dữ liệu ở nước ngoài")
    due = _d(d.get("review_due"))
    return {"flags": flags, "overdue": bool(due and due < _now().date())}


def _control(d: dict) -> dict:
    due = _d(d.get("due_date"))
    return {"overdue": bool(due and due < _now().date() and d.get("status") not in ("Đã triển khai", "Không áp dụng"))}


# ------------------------------------------------------------------ registry
F = Field
RESOURCES: dict[str, Resource] = {r.kind: r for r in [
    Resource("org", "Hồ sơ tổ chức", "Chính sách", title_field="name", singleton=True, fields=[
        F("name", "Tên tổ chức (tiếng Việt)", required=True), F("short_name", "Tên viết tắt"),
        F("en_name", "Tên tiếng Anh"), F("hq", "Địa chỉ trụ sở chính"), F("office", "Địa chỉ trụ sở giao dịch"),
        F("org_type", "Loại hình doanh nghiệp"), F("reg_no", "Số GCN đăng ký doanh nghiệp"),
        F("reg_issuer", "Cơ quan cấp"), F("reg_date", "Ngày cấp", "date"), F("reg_place", "Nơi cấp"),
        F("tax_code", "Mã số thuế"), F("phone", "Điện thoại"), F("website", "Website"), F("email", "Email"),
        F("legal_rep", "Người đại diện theo pháp luật"), F("legal_rep_title", "Chức vụ người đại diện"),
        F("city", "Địa danh ghi trên văn bản", help="Ví dụ: Hà Nội"),
        F("dpo", "Nhân sự phụ trách BVDLCN (DPO)", "ref", ref="person"),
        F("dpo_unit", "Bộ phận bảo vệ dữ liệu cá nhân", help="Ví dụ: Ban Bảo vệ dữ liệu cá nhân (nội bộ)"),
    ]),
    Resource("ropa", "Hoạt động xử lý (RoPA)", "Quy trình", title_field="name", computed=_ropa, exports=["01a", "09"], fields=[
        F("name", "Tên hoạt động xử lý", required=True, list=True), F("department", "Bộ phận chủ trì", list=True),
        F("purpose", "Mục đích xử lý", "textarea", required=True),
        F("role", "Vai trò", "select", options=["Bên kiểm soát", "Bên kiểm soát và xử lý", "Bên xử lý", "Bên thứ ba"], list=True),
        F("legal_basis", "Căn cứ xử lý", "select", list=True, options=[
            "Sự đồng ý của chủ thể", "Thực hiện hợp đồng", "Nghĩa vụ pháp lý", "Bảo vệ tính mạng, sức khỏe",
            "Nhiệm vụ của cơ quan nhà nước", "Khác"]),
        F("consent_mechanism", "Cơ chế lấy sự đồng ý", "textarea"),
        F("subjects", "Đối tượng chủ thể", "multiselect", options=SUBJECTS), F("subject_count", "Số lượng chủ thể", "number", list=True),
        F("basic_data", "Dữ liệu cá nhân cơ bản", "multiselect", options=BASIC_DATA),
        F("sensitive_data", "Dữ liệu cá nhân nhạy cảm", "multiselect", options=SENSITIVE_DATA),
        F("level", "Mức phân loại", "select", options=["P0", "P1", "P2", "P3", "P4"], list=True,
          help="P3/P4: dữ liệu nhạy cảm hoặc số lượng lớn"),
        F("systems", "Hệ thống/ứng dụng xử lý"), F("recipients", "Bên nhận dữ liệu"),
        F("cross_border", "Chuyển ra nước ngoài", "bool", list=True), F("country", "Quốc gia nhận"),
        F("transfer_type", "Hình thức chuyển ra nước ngoài", "select", options=TRANSFER_TYPES, help="Dùng cho Mẫu 09"),
        F("retention", "Thời hạn lưu trữ"), F("security", "Biện pháp bảo vệ", "textarea"),
        F("status", "Trạng thái", "select", options=["Nháp", "Đang hoạt động", "Ngừng"], list=True),
    ]),
    Resource("dpia", "Đánh giá tác động (DPIA)", "Quy trình", title_field="title", computed=_dpia,
             exports=["02a", "03a", "10"], fields=[
        F("title", "Tên hồ sơ đánh giá", required=True, list=True),
        F("activity", "Hoạt động xử lý", "ref", ref="ropa", required=True, list=True),
        F("assessor", "Người đánh giá"), F("assessed_at", "Ngày đánh giá", "date", list=True),
        F("likelihood", "Khả năng xảy ra (1–5)", "select", options=LIKERT),
        F("impact", "Mức độ ảnh hưởng (1–5)", "select", options=LIKERT),
        F("risks", "Rủi ro chính", "textarea"), F("mitigation", "Biện pháp giảm thiểu", "textarea"),
        F("residual_likelihood", "Khả năng sau giảm thiểu", "select", options=LIKERT),
        F("residual_impact", "Ảnh hưởng sau giảm thiểu", "select", options=LIKERT),
        F("status", "Trạng thái", "select", options=["Nháp", "Đã phê duyệt", "Đã nộp Bộ Công an", "Cần cập nhật"], list=True),
        F("submitted_at", "Ngày nộp", "date"), F("next_review", "Hạn rà soát", "date", list=True),
        F("attachments", "Tài liệu kèm theo", "textarea", help="Mỗi dòng một tài liệu; dùng khi xuất Mẫu 02a, 03a, 10"),
        F("change_summary", "Nội dung thay đổi", "textarea", help="Khi cập nhật hồ sơ đã nộp; dùng cho Mẫu 03a"),
        F("change_reason", "Lý do thay đổi", "textarea", help="Dùng cho Mẫu 03a"),
    ]),
    Resource("policy", "Chính sách & quy trình", "Chính sách", title_field="title", computed=_policy, fields=[
        F("code", "Mã văn bản", required=True, list=True, help="Ví dụ: CS-01, QT-03"),
        F("title", "Tên văn bản", required=True, list=True),
        F("doc_type", "Loại", "select", options=["Chính sách", "Quy chế", "Quy trình", "Biểu mẫu", "Hướng dẫn"], list=True),
        F("version", "Phiên bản", list=True), F("owner", "Đơn vị/người chịu trách nhiệm"),
        F("status", "Trạng thái", "select", options=["Dự thảo", "Chờ duyệt", "Đã ban hành", "Hết hiệu lực"], list=True),
        F("approved_by", "Người phê duyệt"), F("effective_date", "Ngày hiệu lực", "date"),
        F("review_due", "Hạn rà soát", "date", list=True), F("link", "Đường dẫn tài liệu"), F("summary", "Tóm tắt", "textarea"),
    ]),
    Resource("consent", "Sự đồng ý", "Quy trình", title_field="subject_ref", computed=_consent, fields=[
        F("subject_ref", "Mã chủ thể", required=True, list=True,
          help="Dùng mã khách hàng/mã giả danh, không nhập họ tên hay CCCD"),
        F("purpose", "Mục đích được đồng ý", required=True, list=True), F("activity", "Hoạt động xử lý", "ref", ref="ropa"),
        F("channel", "Kênh", "select", options=["Ứng dụng", "Website", "Giấy", "Email", "Tổng đài", "Khác"], list=True),
        F("given_at", "Thời điểm đồng ý", "datetime", required=True, list=True), F("evidence", "Bằng chứng (mã log, file)"),
        F("withdrawn_at", "Thời điểm rút lại", "datetime", list=True),
    ]),
    Resource("dsr", "Yêu cầu của chủ thể", "Quy trình", title_field="subject_ref", computed=_dsr, fields=[
        F("subject_ref", "Mã chủ thể", required=True, list=True, help="Không nhập dữ liệu định danh đầy đủ"),
        F("request_type", "Loại yêu cầu", "select", required=True, list=True, options=[
            "Truy cập", "Chỉnh sửa", "Xóa", "Hạn chế xử lý", "Phản đối xử lý", "Rút lại sự đồng ý", "Cung cấp dữ liệu", "Khiếu nại"]),
        F("channel", "Kênh tiếp nhận"), F("received_at", "Thời điểm tiếp nhận", "datetime", required=True, list=True),
        F("assignee", "Người xử lý", list=True),
        F("status", "Trạng thái", "select", options=["Mới", "Đang xử lý", "Hoàn thành", "Từ chối"], list=True),
        F("closed_at", "Thời điểm hoàn thành", "datetime"), F("response", "Kết quả trả lời", "textarea"),
    ]),
    Resource("incident", "Sự cố / vi phạm", "Quy trình", title_field="title", computed=_incident,
             exports=["08"], fields=[
        F("title", "Tên sự cố", required=True, list=True),
        F("detected_at", "Thời điểm phát hiện", "datetime", required=True, list=True),
        F("occurred_at", "Thời điểm xảy ra", "datetime"), F("location", "Địa điểm/hệ thống"),
        F("behavior", "Hành vi vi phạm", "textarea"), F("parties", "Tổ chức, cá nhân liên quan"),
        F("data_types", "Loại dữ liệu bị ảnh hưởng", "multiselect", options=BASIC_DATA + SENSITIVE_DATA),
        F("subject_count", "Số chủ thể bị ảnh hưởng", "number", list=True),
        F("severity", "Mức độ", "select", options=["Thấp", "Trung bình", "Cao", "Nghiêm trọng"], list=True),
        F("consequences", "Hậu quả", "textarea"), F("measures", "Biện pháp đã áp dụng", "textarea"),
        F("status", "Trạng thái", "select", options=["Mới", "Đang xử lý", "Đã thông báo", "Đã đóng"], list=True),
        F("notified_at", "Thời điểm thông báo cơ quan chức năng", "datetime"),
        F("attachments", "Tài liệu kèm theo", "textarea", help="Mỗi dòng một tài liệu; dùng khi xuất Mẫu 08"),
    ]),
    Resource("person", "Nhân sự & vai trò", "Con người", title_field="name", computed=_person, fields=[
        F("name", "Họ và tên", required=True, list=True), F("department", "Phòng ban", list=True), F("title", "Chức danh"),
        F("privacy_role", "Vai trò BVDLCN", "select", list=True, options=[
            "DPO", "Thành viên Ban BVDLCN", "Chủ sở hữu dữ liệu", "Đầu mối phòng ban", "Nhân viên"]),
        F("email", "Email"), F("phone", "Điện thoại"), F("last_training", "Ngày đào tạo gần nhất", "date", list=True),
    ]),
    Resource("vendor", "Bên thứ ba / nhà cung cấp", "Con người", title_field="name", computed=_vendor, fields=[
        F("name", "Tên tổ chức", required=True, list=True), F("tax_code", "Mã số thuế"),
        F("service", "Dịch vụ cung cấp", required=True, list=True),
        F("role", "Vai trò", "select", options=["Bên xử lý", "Bên thứ ba", "Đồng kiểm soát"], list=True),
        F("data_types", "Dữ liệu được chia sẻ", "multiselect", options=BASIC_DATA + SENSITIVE_DATA),
        F("cross_border", "Ở nước ngoài", "bool", list=True), F("country", "Quốc gia"),
        F("dpa_signed", "Đã ký DPA", "bool", list=True), F("dpa_ref", "Số hợp đồng/DPA"),
        F("risk", "Mức rủi ro", "select", options=["Thấp", "Trung bình", "Cao"], list=True),
        F("review_due", "Hạn đánh giá lại", "date"),
    ]),
    Resource("control", "Biện pháp kiểm soát", "Công nghệ", title_field="name", computed=_control, fields=[
        F("code", "Mã", required=True, list=True), F("name", "Tên biện pháp", required=True, list=True),
        F("pillar", "Trụ cột", "select", options=PILLARS, required=True, list=True), F("description", "Mô tả", "textarea"),
        F("owner", "Người phụ trách", list=True),
        F("status", "Trạng thái", "select", required=True, list=True,
          options=["Chưa bắt đầu", "Đang triển khai", "Đã triển khai", "Không áp dụng"]),
        F("evidence", "Bằng chứng"), F("due_date", "Hạn hoàn thành", "date", list=True),
    ]),
]}

# Bộ kiểm soát mặc định cho tenant mới: 4 trụ cột, công nghệ theo 9 lớp của lộ trình.
DEFAULT_CONTROLS = [
    ("QT-01", "Lập và duy trì sổ đăng ký hoạt động xử lý (RoPA)", "Quy trình"),
    ("QT-02", "Đánh giá tác động xử lý dữ liệu và nộp hồ sơ theo quy định", "Quy trình"),
    ("QT-03", "Quy trình xử lý sự cố, thông báo trong 72 giờ", "Quy trình"),
    ("QT-04", "Tiếp nhận và xử lý yêu cầu của chủ thể dữ liệu", "Quy trình"),
    ("QT-05", "Quản lý và lưu bằng chứng sự đồng ý", "Quy trình"),
    ("CS-01", "Ban hành Chính sách bảo vệ dữ liệu cá nhân", "Chính sách"),
    ("CS-02", "Quy định phân loại dữ liệu và thời hạn lưu trữ", "Chính sách"),
    ("CS-03", "Thông báo xử lý dữ liệu cho khách hàng và người lao động", "Chính sách"),
    ("CN-01", "Bổ nhiệm DPO và thành lập Ban BVDLCN", "Con người"),
    ("CN-02", "Đào tạo nhận thức BVDLCN hằng năm", "Con người"),
    ("CN-03", "Đánh giá bên thứ ba và ký thỏa thuận xử lý dữ liệu", "Con người"),
    ("KT-01", "Phân loại dữ liệu tự động", "Công nghệ"),
    ("KT-02", "IAM – SSO – MFA", "Công nghệ"),
    ("KT-03", "Quản lý tài khoản đặc quyền (PAM)", "Công nghệ"),
    ("KT-04", "Mã hóa và quản lý khóa", "Công nghệ"),
    ("KT-05", "Chống thất thoát dữ liệu (DLP)", "Công nghệ"),
    ("KT-06", "Che giấu dữ liệu ở môi trường kiểm thử", "Công nghệ"),
    ("KT-07", "Nhật ký và giám sát (Log, SIEM)", "Công nghệ"),
    ("KT-08", "Kiểm soát luồng dữ liệu xuyên biên giới", "Công nghệ"),
    ("KT-09", "EDR, sao lưu, kiểm thử xâm nhập", "Công nghệ"),
]


MAX_TEXT, MAX_TEXTAREA = 500, 10_000  # giới hạn độ dài: chặn gửi dữ liệu khổng lồ làm phình DB


def _check(f: Field, v: Any) -> Any:
    if v in (None, "", []):
        return None
    t = f.type
    if t == "number":
        return float(v) if not float(v).is_integer() else int(float(v))
    if t == "bool":
        return bool(v) if not isinstance(v, str) else v.lower() in ("1", "true", "yes", "có")
    if t == "date":
        return date.fromisoformat(str(v)[:10]).isoformat()
    if t == "datetime":
        return datetime.fromisoformat(str(v)).isoformat(timespec="minutes")
    if t == "select":
        if str(v) not in f.options:
            raise ValueError(f"'{f.label}': giá trị '{v}' không nằm trong danh sách")
        return str(v)
    if t == "multiselect":
        vals = [str(x) for x in (v if isinstance(v, list) else [v])]
        bad = [x for x in vals if x not in f.options]
        if bad:
            raise ValueError(f"'{f.label}': {bad} không nằm trong danh sách")
        return vals
    if t == "ref":
        return int(v)
    s = str(v).strip()
    limit = MAX_TEXTAREA if t == "textarea" else MAX_TEXT
    if len(s) > limit:
        raise ValueError(f"'{f.label}': dài quá {limit} ký tự")
    return s


def validate(kind: str, data: dict) -> dict:
    """Trả về dữ liệu đã chuẩn hóa; bỏ trường lạ; ValueError nếu sai kiểu hoặc thiếu trường bắt buộc."""
    res = RESOURCES[kind]
    out = {}
    for f in res.fields:
        try:
            v = _check(f, data.get(f.name))
        except (TypeError, ValueError) as e:
            raise ValueError(str(e) if f.label in str(e) else f"'{f.label}': giá trị không hợp lệ") from e
        if v is None and f.required:
            raise ValueError(f"Thiếu trường bắt buộc '{f.label}'")
        if v is not None:
            out[f.name] = v
    return out
