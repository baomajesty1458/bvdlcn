"""Tạo khách hàng "Công ty Mẫu" với dữ liệu BVDLCN hư cấu để thử giao diện.

  .venv\\Scripts\\python.exe scripts\\seed_demo.py            # tạo nếu chưa có
  .venv\\Scripts\\python.exe scripts\\seed_demo.py --name "Demo 2"

Mọi tên, mã số, email đều bịa (email dùng miền .example). Ngày tháng tính theo thời điểm chạy
để hạn 72 giờ, hạn rà soát... luôn có cả việc quá hạn lẫn sắp đến hạn. Xóa: xóa thư mục projects/<tên>."""
import argparse
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bvdlcn.config import create_project, list_projects  # noqa: E402
from bvdlcn.store import PrivacyStore  # noqa: E402

ACTOR = "dữ liệu mẫu"


def seed(name: str = "Công ty Mẫu") -> PrivacyStore:
    if name in list_projects():
        raise ValueError(f"'{name}' đã có, chọn tên khác bằng --name hoặc xóa thư mục cũ")
    create_project(name)
    s = PrivacyStore.for_tenant(name)
    now = datetime.now()
    dt = lambda **kw: (now + timedelta(**kw)).isoformat(timespec="minutes")  # noqa: E731
    d = lambda **kw: (now + timedelta(**kw)).date().isoformat()  # noqa: E731
    add = lambda kind, data: s.create(kind, data, ACTOR)  # noqa: E731

    people = [
        ("Trần Minh Hà", "Pháp chế", "Trưởng phòng Pháp chế", "DPO", d(days=-120)),
        ("Lê Quang Vinh", "Công nghệ", "Giám đốc Công nghệ", "Thành viên Ban BVDLCN", d(days=-200)),
        ("Phạm Thu Trang", "Marketing", "Trưởng nhóm CRM", "Chủ sở hữu dữ liệu", d(days=-400)),
        ("Nguyễn Đức Anh", "Nhân sự", "Chuyên viên tuyển dụng", "Đầu mối phòng ban", d(days=-30)),
        ("Đỗ Hải Yến", "Chăm sóc khách hàng", "Trưởng ca tổng đài", "Đầu mối phòng ban", None),
        ("Vũ Thành Long", "Bán hàng", "Nhân viên bán hàng", "Nhân viên", d(days=-500)),
    ]
    pid = {}
    for name_, dept, title, role, trained in people:
        slug = name_.split()[-1].lower()
        pid[name_] = add("person", {"name": name_, "department": dept, "title": title, "privacy_role": role,
                                    "email": f"{slug}@senvang.example", "last_training": trained})["id"]

    add("org", {"name": "Công ty Cổ phần Bán lẻ Sen Vàng", "short_name": "Sen Vàng", "en_name": "Sen Vang Retail JSC",
                "hq": "Phường Láng, Hà Nội", "org_type": "Công ty cổ phần trong nước", "reg_no": "0100000001",
                "reg_issuer": "Sở Tài chính Hà Nội", "reg_date": "2015-06-01", "tax_code": "0100000001",
                "website": "senvang.example", "email": "dpo@senvang.example", "legal_rep": "Hoàng Văn Nam",
                "legal_rep_title": "Tổng Giám đốc", "city": "Hà Nội", "dpo": pid["Trần Minh Hà"], "dpo_unit": "Phòng Pháp chế"})

    ropa = {}
    for r in [
        {"name": "CRM khách hàng thân thiết", "department": "Marketing", "purpose": "Quản lý thẻ thành viên, tích điểm và gửi ưu đãi",
         "role": "Bên kiểm soát", "legal_basis": "Sự đồng ý của chủ thể", "subjects": ["Khách hàng"], "subject_count": 182000,
         "basic_data": ["Họ tên", "Ngày sinh", "Số điện thoại", "Email"], "level": "P2", "systems": "Salesforce, ứng dụng Sen Vàng",
         "recipients": "Nhà cung cấp SMS, Cloud CRM Asia Pte", "cross_border": True, "country": "Singapore",
         "transfer_type": "Lưu trữ, xử lý trên đám mây của nhà cung cấp nước ngoài", "retention": "3 năm sau lần mua cuối",
         "status": "Đang hoạt động"},
        {"name": "Bán hàng online và giao hàng", "department": "Thương mại điện tử", "purpose": "Xử lý đơn hàng, thanh toán và giao hàng",
         "role": "Bên kiểm soát", "legal_basis": "Thực hiện hợp đồng", "subjects": ["Khách hàng", "Người dùng ứng dụng/website"],
         "subject_count": 64000, "basic_data": ["Họ tên", "Địa chỉ liên hệ", "Số điện thoại"],
         "sensitive_data": ["Thẻ ngân hàng, lịch sử giao dịch"], "level": "P3", "systems": "Website, cổng thanh toán",
         "recipients": "Đơn vị vận chuyển", "retention": "10 năm (chứng từ kế toán)", "status": "Đang hoạt động"},
        {"name": "Tuyển dụng", "department": "Nhân sự", "purpose": "Tiếp nhận hồ sơ, phỏng vấn và lưu hồ sơ ứng viên",
         "role": "Bên kiểm soát", "legal_basis": "Sự đồng ý của chủ thể", "subjects": ["Ứng viên"], "subject_count": 2300,
         "basic_data": ["Họ tên", "Ngày sinh", "Số điện thoại", "Email", "Hình ảnh cá nhân"], "level": "P2",
         "retention": "12 tháng", "status": "Đang hoạt động"},
        {"name": "Camera an ninh cửa hàng", "department": "Vận hành", "purpose": "Bảo đảm an ninh tại 42 cửa hàng",
         "role": "Bên kiểm soát", "legal_basis": "Nghĩa vụ pháp lý", "subjects": ["Khách hàng", "Người lao động"],
         "basic_data": ["Hình ảnh cá nhân"], "sensitive_data": ["Sinh trắc học, di truyền"], "level": "P4",
         "retention": "30 ngày", "status": "Đang hoạt động"},
        {"name": "Khảo sát hài lòng 2025", "department": "Marketing", "purpose": "Khảo sát mức độ hài lòng sau mua",
         "role": "Bên kiểm soát", "legal_basis": "Sự đồng ý của chủ thể", "subjects": ["Khách hàng"], "level": "P1", "status": "Ngừng"},
    ]:
        ropa[r["name"]] = add("ropa", r)["id"]

    add("dpia", {"title": "DPIA CRM khách hàng thân thiết", "activity": ropa["CRM khách hàng thân thiết"], "assessor": "Trần Minh Hà",
                 "assessed_at": d(days=-90), "likelihood": "3", "impact": "4", "residual_likelihood": "2", "residual_impact": "3",
                 "risks": "Lộ dữ liệu liên hệ khi chuyển sang Singapore", "mitigation": "Mã hóa khi truyền, DPA với nhà cung cấp",
                 "status": "Đã nộp Bộ Công an", "submitted_at": d(days=-60), "next_review": d(days=270)})
    add("dpia", {"title": "DPIA camera an ninh", "activity": ropa["Camera an ninh cửa hàng"], "assessor": "Lê Quang Vinh",
                 "likelihood": "4", "impact": "5", "risks": "Nhận diện khuôn mặt ngoài mục đích an ninh", "status": "Nháp"})
    add("dpia", {"title": "DPIA bán hàng online", "activity": ropa["Bán hàng online và giao hàng"], "assessor": "Trần Minh Hà",
                 "assessed_at": d(days=-400), "likelihood": "2", "impact": "4", "residual_likelihood": "1", "residual_impact": "3",
                 "status": "Cần cập nhật", "next_review": d(days=-35)})

    for code, title, typ, status, eff, due in [
        ("CS-01", "Chính sách bảo vệ dữ liệu cá nhân", "Chính sách", "Đã ban hành", -300, 65),
        ("QC-01", "Quy chế phân loại và xử lý dữ liệu", "Quy chế", "Đã ban hành", -280, -10),
        ("QT-01", "Quy trình xử lý sự cố dữ liệu 72 giờ", "Quy trình", "Đã ban hành", -200, 165),
        ("QT-02", "Quy trình tiếp nhận yêu cầu của chủ thể", "Quy trình", "Chờ duyệt", None, None),
        ("BM-01", "Mẫu văn bản đồng ý xử lý dữ liệu", "Biểu mẫu", "Dự thảo", None, None),
    ]:
        add("policy", {"code": code, "title": title, "doc_type": typ, "version": "1.0", "owner": "Phòng Pháp chế", "status": status,
                       "effective_date": d(days=eff) if eff else None, "review_due": d(days=due) if due else None})

    for i, (ch, days, withdrawn) in enumerate([("Ứng dụng", -40, None), ("Website", -35, None), ("Giấy", -120, None),
                                               ("Ứng dụng", -20, -3), ("Tổng đài", -10, None), ("Email", -5, None)], 1):
        add("consent", {"subject_ref": f"KH-{10230 + i}", "purpose": "Nhận ưu đãi qua SMS/Email",
                        "activity": ropa["CRM khách hàng thân thiết"], "channel": ch, "given_at": dt(days=days),
                        "evidence": f"log-{4000 + i}", "withdrawn_at": dt(days=withdrawn) if withdrawn else None})

    add("dsr", {"subject_ref": "KH-10244", "request_type": "Xóa", "channel": "Email", "received_at": dt(hours=-80),
                "assignee": "Đỗ Hải Yến", "status": "Đang xử lý"})
    add("dsr", {"subject_ref": "KH-10251", "request_type": "Truy cập", "channel": "Ứng dụng", "received_at": dt(hours=-20),
                "assignee": "Đỗ Hải Yến", "status": "Mới"})
    add("dsr", {"subject_ref": "UV-0311", "request_type": "Rút lại sự đồng ý", "channel": "Email", "received_at": dt(days=-12),
                "assignee": "Nguyễn Đức Anh", "status": "Hoàn thành", "closed_at": dt(days=-11), "response": "Đã xóa hồ sơ ứng viên"})

    add("incident", {"title": "Gửi nhầm danh sách khuyến mãi", "detected_at": dt(hours=-30), "location": "Hệ thống email marketing",
                     "behavior": "Tệp danh sách khách hàng bị đính kèm nhầm vào email gửi đối tác", "data_types": ["Họ tên", "Email", "Số điện thoại"],
                     "subject_count": 1250, "severity": "Trung bình", "measures": "Yêu cầu đối tác xóa tệp, thu hồi email",
                     "status": "Đang xử lý"})
    add("incident", {"title": "Mất máy tính xách tay nhân viên bán hàng", "detected_at": dt(days=-20), "severity": "Thấp",
                     "data_types": ["Họ tên", "Số điện thoại"], "subject_count": 80, "measures": "Khóa tài khoản, xóa từ xa",
                     "status": "Đã thông báo", "notified_at": dt(days=-19)})
    add("incident", {"title": "Truy cập trái phép camera cửa hàng Cầu Giấy", "detected_at": dt(days=-75), "severity": "Cao",
                     "data_types": ["Hình ảnh cá nhân"], "status": "Đã đóng", "notified_at": dt(days=-74)})

    for v in [
        {"name": "Công ty TNHH Tin nhắn Nhanh", "service": "Gửi SMS chăm sóc khách hàng", "role": "Bên xử lý",
         "data_types": ["Họ tên", "Số điện thoại"], "dpa_signed": True, "dpa_ref": "DPA-2025-03", "risk": "Trung bình", "review_due": d(days=120)},
        {"name": "Cloud CRM Asia Pte", "service": "Nền tảng CRM", "role": "Bên xử lý", "data_types": ["Họ tên", "Email", "Số điện thoại"],
         "cross_border": True, "country": "Singapore", "dpa_signed": True, "dpa_ref": "DPA-2024-11", "risk": "Cao", "review_due": d(days=-15)},
        {"name": "Giao Hàng Lẹ", "service": "Vận chuyển đơn hàng", "role": "Bên thứ ba", "data_types": ["Họ tên", "Địa chỉ liên hệ", "Số điện thoại"],
         "dpa_signed": False, "risk": "Trung bình"},
        {"name": "An Ninh 24/7", "service": "Giám sát camera", "role": "Bên xử lý", "data_types": ["Hình ảnh cá nhân"], "dpa_signed": False, "risk": "Cao"},
    ]:
        add("vendor", v)

    plan = {"QT-01": "Đã triển khai", "QT-02": "Đã triển khai", "QT-03": "Đang triển khai", "CS-01": "Đã triển khai",
            "NS-01": "Đang triển khai", "CN-01": "Đã triển khai", "CN-02": "Đang triển khai"}
    for i, c in enumerate(s.list("control")):
        status = plan.get(c["code"]) or ["Đã triển khai", "Đang triển khai", "Chưa bắt đầu"][i % 3]
        s.update("control", c["id"], {**{k: c[k] for k in ("code", "name", "pillar")}, "status": status,
                                      "owner": "Trần Minh Hà", "due_date": d(days=30 + i * 7)}, ACTOR)
    return s


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="Công ty Mẫu")
    a = ap.parse_args()
    try:
        store = seed(a.name)
    except ValueError as e:
        sys.exit(str(e))
    print(f"Đã tạo '{a.name}' tại {store.path}")
