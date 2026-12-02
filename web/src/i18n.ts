// Song ngữ Việt/Anh. Chuỗi tiếng Việt chính là khóa: t("Lưu") -> "Save" khi chọn tiếng Anh.
// Áp dụng cho chữ giao diện và cả nhãn/giá trị lựa chọn/thông báo lấy từ backend (khớp nguyên văn).
// shortcut: đổi ngôn ngữ thì tải lại trang thay vì truyền context; đủ dùng vì hiếm khi đổi.
export type Lang = "vi" | "en";

const read = (): Lang => {
  try {
    return localStorage.getItem("dpms.lang") === "en" ? "en" : "vi";
  } catch {
    return "vi";
  }
};

export const lang: Lang = read();
document.documentElement.lang = lang;

export function setLang(l: Lang) {
  try {
    localStorage.setItem("dpms.lang", l);
  } catch {
    /* chế độ riêng tư */
  }
  location.reload();
}

const EN: Record<string, string> = {
  // khung, điều hướng
  "Tổng quan": "Home", "Tìm kiếm": "Search", "Tìm trang": "Find a page", "Khách hàng": "Client", "Đổi": "Switch",
  "Thêm khách hàng": "Add client", "Tên khách hàng/dự án mới:": "New client/project name:",
  "Hồ sơ & hệ thống": "Records & system", "Danh mục biểu mẫu": "Form catalog", "Nhật ký thay đổi": "Change log",
  "Việc cần xử lý": "To-dos", "Hoạt động gần đây": "Recent activity", "Cài đặt": "Settings", "Giao diện": "Appearance",
  "Sáng": "Light", "Tối": "Dark", "Ngôn ngữ": "Language", "Đăng xuất": "Sign out", "Tài khoản": "Account",
  "Thu gọn thanh bên": "Collapse sidebar", "Mở rộng thanh bên": "Expand sidebar", "Mở menu": "Open menu", "Đóng": "Close",
  "Quản trị viên": "Administrator", "Tư vấn viên": "Consultant", "Chỉ xem": "Viewer",
  "Đang tải": "Loading", "Đang mở sổ": "Opening the ledger", "Không kết nối được API: {e}": "Cannot reach the API: {e}",
  "Chưa được gán khách hàng nào": "No client assigned yet", "Không có trang “{p}”": "Page “{p}” not found",
  "Không có việc quá hạn": "Nothing overdue", "Chưa có thao tác nào": "No activity yet", "Mở nhật ký đầy đủ": "Open full log",
  "Xem tất cả ở Tổng quan": "See all on Home", "vừa xong": "just now", "{n} phút trước": "{n} min ago",
  "{n} giờ trước": "{n} h ago", "{n} ngày trước": "{n} days ago", "thêm": "added", "sửa": "edited", "xóa": "deleted",
  "Chia sẻ khách hàng": "Share a client", "Giao khách hàng cho tư vấn viên bằng lệnh quản lý tài khoản.":
    "Assign clients to consultants with the account management command.",
  "Biểu mẫu Nghị định 356": "Decree 356 forms", "6 mẫu điền tự động từ dữ liệu, 13 mẫu trống.":
    "6 forms filled from your data, 13 blank templates.", "Mở danh mục": "Open catalog", "Mở": "Open",
  "Không có kết quả": "No results",
  "Quản lý tài khoản": "Accounts", "Thêm tài khoản": "Add account", "Sửa tài khoản {u}": "Edit account {u}",
  "Tạo tài khoản cho tư vấn viên và đối tác, gán khách hàng được truy cập.": "Create accounts for consultants and partners and choose which clients they can open.",
  "3–64 ký tự: chữ, số, dấu chấm, gạch dưới, gạch ngang, @": "3–64 characters: letters, digits, dot, underscore, hyphen, @",
  "Xem và sửa mọi khách hàng, quản lý tài khoản": "View and edit every client, manage accounts",
  "Xem và sửa các khách hàng được gán": "View and edit assigned clients",
  "Chỉ xem các khách hàng được gán (phù hợp cho đối tác)": "Read-only access to assigned clients (suits partners)",
  "Đặt lại mật khẩu (để trống nếu giữ nguyên)": "Reset password (leave blank to keep)", "Tạo ngẫu nhiên": "Generate",
  "Sao chép": "Copy", "Sao chép mật khẩu": "Copy password",
  "Tối thiểu 10 ký tự, không dễ đoán, không chứa tên đăng nhập. Đặt lại mật khẩu sẽ đăng xuất mọi phiên của người đó.": "At least 10 characters, not guessable, not containing the username. Resetting signs the user out everywhere.",
  "Khách hàng được truy cập": "Client access", "Chưa gán khách hàng nào: người này đăng nhập sẽ không thấy dữ liệu.": "No client assigned: this user will see no data.",
  "Xóa tài khoản \"{u}\"? Người này sẽ bị đăng xuất ngay.": "Delete account \"{u}\"? They will be signed out immediately.",
  "bạn": "you", "Tất cả": "All", "Chưa gán": "None", "Nhật ký bảo mật": "Security log", "100 sự kiện gần nhất": "Latest 100 events",
  "Sự kiện": "Event", "Chưa có sự kiện": "No events yet", "Đăng nhập sai": "Failed sign-in", "Bị khóa tạm": "Locked out",
  "Bị chặn quyền": "Access denied", "Tạo tài khoản": "Account created", "Sửa tài khoản": "Account updated", "Xóa tài khoản": "Account deleted",
  "Không tự hạ quyền quản trị của chính mình": "You cannot remove your own admin role",
  "Phải còn ít nhất một quản trị viên": "At least one administrator must remain",
  "Không tự xóa tài khoản của chính mình": "You cannot delete your own account",
  "Tài khoản mới cần mật khẩu": "A new account needs a password",
  "Tên đăng nhập 3–64 ký tự: chữ, số, '.', '_', '-', '@'": "Username: 3–64 characters, letters, digits, '.', '_', '-', '@'",
  "Mật khẩu quá dễ đoán, hãy chọn mật khẩu khác": "Password is too easy to guess, choose another",
  "Mật khẩu không được chứa tên đăng nhập": "Password must not contain the username", "Mật khẩu tối thiểu 10 ký tự": "Password must be at least 10 characters", "Đổi ngôn ngữ": "Change language",
  "Chuyển giao diện sáng": "Switch to light mode", "Chuyển giao diện tối": "Switch to dark mode",
  // tổng quan
  "Quản lý bảo vệ dữ liệu cá nhân,": "Run personal data protection,", "mọi hồ sơ cho {t}.": "every record for {t}.",
  "Thêm hoạt động xử lý": "Add processing activity", "Mới": "New", "Cần làm ngay": "Act now",
  "{n} việc quá hạn hoặc sắp đến hạn theo Nghị định 356/2025/NĐ-CP.": "{n} items overdue or due soon under Decree 356/2025/ND-CP.",
  "Mở việc cần xử lý": "Open to-dos", "Mức tuân thủ": "Compliance", "Mức tuân thủ chung": "Overall compliance",
  "Biện pháp đang triển khai tính một nửa": "Controls in progress count as half", "Chưa chỉ định DPO": "No DPO appointed",
  "Theo trụ cột": "By pillar", "Cập nhật": "Update", "Đã triển khai": "Implemented", "Đang triển khai": "In progress",
  "Chỉ số": "Key figures", "Hoạt động xử lý": "Processing activities", "Hồ sơ DPIA": "DPIA records",
  "Sự cố đang mở": "Open incidents", "Yêu cầu chủ thể đang mở": "Open subject requests", "Đồng ý còn hiệu lực": "Active consents",
  "Nhân sự cần đào tạo": "Staff needing training", "Diễn biến 6 tháng": "Last 6 months", "Sự đồng ý": "Consents",
  "Yêu cầu chủ thể": "Subject requests", "Sự cố": "Incidents", "Tháng {m}/{y}": "{m}/{y}", "T{m}": "M{m}",
  "Hoạt động theo mức dữ liệu": "Activities by data level", "Chưa có hoạt động xử lý": "No processing activities yet",
  "Bộ quét phân loại tự động: {n} lần quét": "Automatic classifier: {n} scans", "Chưa phân loại": "Unclassified",
  "Tất cả việc cần xử lý": "All to-dos", "{n} hồ sơ DPIA": "{n} DPIA records", "Thông báo trong 72 giờ": "Notify within 72 h",
  "Trả lời trong 72 giờ": "Reply within 72 h", "{n} nhân sự cần đào tạo": "{n} staff need training",
  "Tổng quan tuân thủ Nghị định 356/2025/NĐ-CP": "Decree 356/2025/ND-CP compliance overview",
  // danh sách, form
  "Có": "Yes", "Không": "No", "Quá hạn": "Overdue", "Còn {n} giờ": "{n} h left", "Rủi ro {l}": "{l} risk",
  "Cần đào tạo": "Training due", "Hiệu lực": "Active", "Đã rút": "Withdrawn",
  "Xóa \"{x}\"? Thao tác được ghi vào nhật ký.": "Delete \"{x}\"? This is recorded in the change log.",
  "Đã xóa": "Deleted", "Đã lưu": "Saved", "Đã vào sổ": "Recorded", "Đang lưu": "Saving", "Lưu": "Save", "Hủy": "Cancel",
  "Chọn": "Select", "Thêm mới": "Add new", "Sửa": "Edit", "Xem": "View", "Xóa": "Delete", "Tìm": "Search", "Cảnh báo": "Alerts",
  "Xuất sổ RoPA (Excel)": "Export RoPA (Excel)", "Xuất Mẫu {f} (.docx)": "Export Form {f} (.docx)", "Hạn: {d}": "Due: {d}",
  "Hạn đào tạo lại: {d}": "Retraining due: {d}", "Trụ cột {p} · {n} bản ghi": "{p} pillar · {n} records",
  "Chưa có bản ghi, bấm “Thêm mới” để bắt đầu": "No records yet, click “Add new” to start", "Chưa có bản ghi": "No records yet",
  "Thông tin dùng để điền tự động vào các biểu mẫu Nghị định 356/2025/NĐ-CP":
    "Used to fill in Decree 356/2025/ND-CP forms automatically",
  // nhật ký
  "Mọi thao tác thêm, sửa, xóa đều được ghi lại, không sửa hay xóa được từ giao diện.":
    "Every add, edit and delete is recorded and cannot be changed from the interface.",
  "Thời điểm": "Time", "Người thao tác": "User", "Hành động": "Action", "Module": "Module", "Bản ghi": "Record",
  "Chi tiết": "Details", "Thêm": "Add", "{n} trường": "{n} fields",
  // biểu mẫu
  "Danh mục hồ sơ và biểu mẫu": "Records and form catalog", "Phụ lục Nghị định 356/2025/NĐ-CP · {n} mẫu":
    "Appendix to Decree 356/2025/ND-CP · {n} forms", "Mẫu số {c}": "Form {c}", "Điền tự động từ {m}": "Filled from {m}",
  "Chọn hồ sơ để điền": "Choose a record to fill", "Tải mẫu trống": "Download blank",
  "Thông báo gửi hồ sơ đánh giá tác động chuyển dữ liệu cá nhân xuyên biên giới đối với tổ chức":
    "Notice submitting a cross-border transfer impact assessment (organisations)",
  "Thông báo gửi hồ sơ đánh giá tác động chuyển dữ liệu cá nhân xuyên biên giới đối với cá nhân":
    "Notice submitting a cross-border transfer impact assessment (individuals)",
  "Thông báo gửi hồ sơ đánh giá tác động xử lý dữ liệu cá nhân đối với tổ chức":
    "Notice submitting a processing impact assessment (organisations)",
  "Thông báo gửi hồ sơ đánh giá tác động xử lý dữ liệu cá nhân đối với cá nhân":
    "Notice submitting a processing impact assessment (individuals)",
  "Thông báo cập nhật hồ sơ đánh giá tác động đối với tổ chức": "Notice updating an impact assessment (organisations)",
  "Thông báo cập nhật hồ sơ đánh giá tác động đối với cá nhân": "Notice updating an impact assessment (individuals)",
  "Đơn đề nghị cấp Giấy chứng nhận đủ điều kiện kinh doanh dịch vụ xử lý dữ liệu cá nhân":
    "Application for a personal data processing service licence",
  "Quyết định cấp Giấy chứng nhận đủ điều kiện kinh doanh dịch vụ xử lý dữ liệu cá nhân":
    "Decision granting a personal data processing service licence",
  "Đơn đề nghị cấp lại, cấp đổi Giấy chứng nhận đủ điều kiện kinh doanh dịch vụ xử lý dữ liệu cá nhân":
    "Application to reissue or replace a personal data processing service licence",
  "Quyết định thu hồi Giấy chứng nhận đủ điều kiện kinh doanh dịch vụ xử lý dữ liệu cá nhân":
    "Decision revoking a personal data processing service licence",
  "Thông báo vi phạm quy định về bảo vệ dữ liệu cá nhân": "Personal data breach notification",
  "Báo cáo đánh giá tác động chuyển dữ liệu cá nhân xuyên biên giới": "Cross-border transfer impact assessment report",
  "Báo cáo đánh giá tác động xử lý dữ liệu cá nhân": "Processing impact assessment report",
  // đăng nhập
  "Mở sổ bảo vệ dữ liệu của khách hàng": "Open your clients’ data protection ledger",
  "Đăng nhập để quản lý hồ sơ, sự cố và biểu mẫu Nghị định 356 cho các khách hàng được giao.":
    "Sign in to manage records, incidents and Decree 356 forms for your clients.",
  "Tên đăng nhập": "Username", "Mật khẩu": "Password", "Hiện mật khẩu": "Show password", "Ẩn mật khẩu": "Hide password",
  "Đăng nhập": "Sign in", "Đang kiểm tra": "Checking", "Đã mở sổ": "Signed in",
  "Quên mật khẩu? Liên hệ quản trị viên để đặt lại.": "Forgot your password? Ask an administrator to reset it.",
  // thông báo backend
  "Sai tên đăng nhập hoặc mật khẩu": "Wrong username or password",
  "Dữ liệu gửi lên quá lớn": "Request too large",
  "Tạm khóa đăng nhập 15 phút do nhập sai nhiều lần": "Too many failed attempts; sign-in is locked for 15 minutes",
  "Tên dự án chỉ gồm chữ, số, khoảng trắng, '-' và '_' (tối đa 64 ký tự)": "Project names use letters, digits, spaces, '-' and '_' (max 64)", "Chưa đăng nhập hoặc phiên đã hết hạn": "Not signed in or session expired",
  "Chỉ quản trị viên được thực hiện": "Administrators only", "Tài khoản chỉ đọc": "Read-only account",
  "Có dữ liệu nhạy cảm": "Sensitive data", "Chuyển dữ liệu xuyên biên giới – cần hồ sơ Mẫu 01a": "Cross-border transfer – Form 01a needed",
  "Thiếu mô tả cơ chế lấy sự đồng ý": "Consent mechanism not described", "Chưa ký thỏa thuận xử lý dữ liệu (DPA)": "No data processing agreement (DPA)",
  "Nhận dữ liệu ở nước ngoài": "Receives data abroad", "Quá hạn rà soát/hoàn thành": "Review/completion overdue",
  "Chưa có hồ sơ đánh giá tác động (DPIA)": "No impact assessment (DPIA)",
  "Chưa khai báo thông tin tổ chức (cần để xuất biểu mẫu)": "Organisation details missing (needed for forms)",
  // trụ cột, module
  "Quy trình": "Process", "Chính sách": "Policy", "Con người": "People", "Công nghệ": "Technology",
  "Hồ sơ tổ chức": "Organisation", "Hoạt động xử lý (RoPA)": "Processing activities (RoPA)",
  "Đánh giá tác động (DPIA)": "Impact assessments (DPIA)", "Chính sách & quy trình": "Policies & procedures",
  "Yêu cầu của chủ thể": "Subject requests", "Sự cố / vi phạm": "Incidents / breaches", "Nhân sự & vai trò": "People & roles",
  "Bên thứ ba / nhà cung cấp": "Third parties / vendors", "Biện pháp kiểm soát": "Controls",
  // nhãn trường
  "Biện pháp bảo vệ": "Safeguards", "Biện pháp giảm thiểu": "Mitigations", "Biện pháp đã áp dụng": "Measures taken",
  "Bên nhận dữ liệu": "Data recipients", "Bằng chứng": "Evidence", "Bằng chứng (mã log, file)": "Evidence (log ID, file)",
  "Bộ phận bảo vệ dữ liệu cá nhân": "Data protection unit", "Bộ phận chủ trì": "Owning department",
  "Chuyển ra nước ngoài": "Transferred abroad", "Chức danh": "Job title", "Chức vụ người đại diện": "Representative’s title",
  "Căn cứ xử lý": "Legal basis", "Cơ chế lấy sự đồng ý": "Consent mechanism", "Cơ quan cấp": "Issued by",
  "Dịch vụ cung cấp": "Service provided", "Dữ liệu cá nhân cơ bản": "Basic personal data",
  "Dữ liệu cá nhân nhạy cảm": "Sensitive personal data", "Dữ liệu được chia sẻ": "Data shared", "Email": "Email",
  "Hành vi vi phạm": "Violation", "Hình thức chuyển ra nước ngoài": "Transfer type", "Hạn hoàn thành": "Due date",
  "Hạn rà soát": "Review due", "Hạn đánh giá lại": "Reassessment due", "Hậu quả": "Consequences",
  "Hệ thống/ứng dụng xử lý": "Systems/applications", "Họ và tên": "Full name", "Kênh": "Channel", "Kênh tiếp nhận": "Channel",
  "Kết quả trả lời": "Response", "Loại": "Type", "Loại dữ liệu bị ảnh hưởng": "Data affected", "Loại hình doanh nghiệp": "Business type",
  "Loại yêu cầu": "Request type", "Lý do thay đổi": "Reason for change", "Mã": "Code", "Mã chủ thể": "Subject ID",
  "Mã số thuế": "Tax ID", "Mã văn bản": "Document code", "Mô tả": "Description", "Mục đích xử lý": "Purpose",
  "Mục đích được đồng ý": "Consented purpose", "Mức phân loại": "Classification level", "Mức rủi ro": "Risk level",
  "Mức độ": "Severity", "Mức độ ảnh hưởng (1–5)": "Impact (1–5)", "Khả năng xảy ra (1–5)": "Likelihood (1–5)",
  "Khả năng sau giảm thiểu": "Residual likelihood", "Ảnh hưởng sau giảm thiểu": "Residual impact", "Ngày cấp": "Issue date",
  "Ngày hiệu lực": "Effective date", "Ngày nộp": "Submitted on", "Ngày đào tạo gần nhất": "Last training",
  "Ngày đánh giá": "Assessed on", "Người phê duyệt": "Approved by", "Người phụ trách": "Owner", "Người xử lý": "Assignee",
  "Người đánh giá": "Assessor", "Người đại diện theo pháp luật": "Legal representative",
  "Nhân sự phụ trách BVDLCN (DPO)": "Data protection officer (DPO)", "Nơi cấp": "Place of issue", "Nội dung thay đổi": "Changes",
  "Phiên bản": "Version", "Phòng ban": "Department", "Quốc gia": "Country", "Quốc gia nhận": "Destination country",
  "Rủi ro chính": "Key risks", "Số GCN đăng ký doanh nghiệp": "Business registration no.", "Số chủ thể bị ảnh hưởng": "Subjects affected",
  "Số hợp đồng/DPA": "Contract/DPA no.", "Số lượng chủ thể": "Number of subjects", "Thời hạn lưu trữ": "Retention period",
  "Thời điểm hoàn thành": "Completed at", "Thời điểm phát hiện": "Detected at", "Thời điểm rút lại": "Withdrawn at",
  "Thời điểm thông báo cơ quan chức năng": "Authority notified at", "Thời điểm tiếp nhận": "Received at",
  "Thời điểm xảy ra": "Occurred at", "Thời điểm đồng ý": "Consented at", "Trạng thái": "Status", "Trụ cột": "Pillar",
  "Tài liệu kèm theo": "Attachments", "Tên biện pháp": "Control name", "Tên hoạt động xử lý": "Activity name",
  "Tên hồ sơ đánh giá": "Assessment title", "Tên sự cố": "Incident title", "Tên tiếng Anh": "English name",
  "Tên tổ chức": "Organisation name", "Tên tổ chức (tiếng Việt)": "Organisation name (Vietnamese)", "Tên viết tắt": "Short name",
  "Tên văn bản": "Document title", "Tóm tắt": "Summary", "Tổ chức, cá nhân liên quan": "Parties involved", "Vai trò": "Role",
  "Vai trò BVDLCN": "Data protection role", "Website": "Website", "Điện thoại": "Phone", "Đã ký DPA": "DPA signed",
  "Đơn vị/người chịu trách nhiệm": "Responsible unit/person", "Đường dẫn tài liệu": "Document link", "Địa chỉ trụ sở chính": "Head office address",
  "Địa chỉ trụ sở giao dịch": "Business address", "Địa danh ghi trên văn bản": "Place shown on documents",
  "Địa điểm/hệ thống": "Location/system", "Đối tượng chủ thể": "Data subjects", "Ở nước ngoài": "Abroad",
  // gợi ý
  "Dùng cho Mẫu 03a": "Used for Form 03a", "Dùng cho Mẫu 09": "Used for Form 09",
  "Dùng mã khách hàng/mã giả danh, không nhập họ tên hay CCCD": "Use a customer or pseudonymous ID, not names or ID numbers",
  "Khi cập nhật hồ sơ đã nộp; dùng cho Mẫu 03a": "When updating a submitted record; used for Form 03a",
  "Không nhập dữ liệu định danh đầy đủ": "Do not enter full identifying data",
  "Mỗi dòng một tài liệu; dùng khi xuất Mẫu 02a, 03a, 10": "One document per line; used for Forms 02a, 03a, 10",
  "Mỗi dòng một tài liệu; dùng khi xuất Mẫu 08": "One document per line; used for Form 08",
  "P3/P4: dữ liệu nhạy cảm hoặc số lượng lớn": "P3/P4: sensitive data or large volumes",
  "Ví dụ: Ban Bảo vệ dữ liệu cá nhân (nội bộ)": "E.g. Data Protection Committee (internal)", "Ví dụ: CS-01, QT-03": "E.g. CS-01, QT-03",
  "Ví dụ: Hà Nội": "E.g. Hanoi",
  // lựa chọn
  "Bên kiểm soát": "Controller", "Bên kiểm soát và xử lý": "Controller and processor", "Bên thứ ba": "Third party",
  "Bên xử lý": "Processor", "Đồng kiểm soát": "Joint controller", "Sự đồng ý của chủ thể": "Data subject consent",
  "Thực hiện hợp đồng": "Contract", "Nghĩa vụ pháp lý": "Legal obligation", "Bảo vệ tính mạng, sức khỏe": "Vital interests",
  "Nhiệm vụ của cơ quan nhà nước": "Public authority task", "Khác": "Other",
  "Người lao động": "Employees", "Ứng viên": "Job applicants", "Đối tác": "Partners", "Trẻ em": "Children",
  "Người dùng ứng dụng/website": "App/website users", "Họ tên": "Full name", "Ngày sinh": "Date of birth", "Giới tính": "Gender",
  "Nơi sinh": "Place of birth", "Quốc tịch": "Nationality", "Địa chỉ liên hệ": "Contact address",
  "Nơi thường trú/tạm trú": "Permanent/temporary residence", "Số điện thoại": "Phone number", "Số định danh cá nhân": "Personal ID number",
  "Số hộ chiếu": "Passport number", "Số giấy phép lái xe": "Driving licence number", "Biển số xe": "Vehicle plate",
  "Hình ảnh cá nhân": "Photo", "Tình trạng hôn nhân": "Marital status", "Quan hệ gia đình": "Family relationships",
  "Tài khoản số": "Digital accounts", "Nguồn gốc chủng tộc, dân tộc": "Racial or ethnic origin", "Quan điểm chính trị": "Political opinions",
  "Tôn giáo, tín ngưỡng": "Religion or belief", "Đời sống riêng tư": "Private life", "Sức khỏe": "Health",
  "Sinh trắc học, di truyền": "Biometric or genetic data", "Đời sống/xu hướng tình dục": "Sex life or orientation",
  "Tội phạm, vi phạm pháp luật": "Criminal records", "Vị trí định vị": "Location data", "Tài khoản định danh điện tử": "e-ID account",
  "Ảnh thẻ căn cước": "ID card image", "Tài khoản ngân hàng": "Bank account", "Thẻ ngân hàng, lịch sử giao dịch": "Bank card, transactions",
  "Tài chính, tín dụng, bảo hiểm": "Finance, credit, insurance", "Hành vi trên không gian mạng": "Online behaviour",
  "Nháp": "Draft", "Đang hoạt động": "Active", "Ngừng": "Stopped", "Đã phê duyệt": "Approved", "Đã nộp Bộ Công an": "Submitted to MPS",
  "Cần cập nhật": "Needs update", "Dự thảo": "Draft", "Chờ duyệt": "Pending approval", "Đã ban hành": "Issued",
  "Hết hiệu lực": "Expired", "Biểu mẫu": "Template", "Hướng dẫn": "Guideline", "Quy chế": "Regulation",
  "Ứng dụng": "App", "Giấy": "Paper", "Tổng đài": "Call centre", "Truy cập": "Access", "Chỉnh sửa": "Rectification",
  "Hạn chế xử lý": "Restriction", "Phản đối xử lý": "Objection", "Rút lại sự đồng ý": "Withdraw consent",
  "Cung cấp dữ liệu": "Data portability", "Khiếu nại": "Complaint", "Hoàn thành": "Completed", "Từ chối": "Rejected",
  "Đang xử lý": "In progress", "Đã thông báo": "Notified", "Đã đóng": "Closed", "Thấp": "Low", "Trung bình": "Medium",
  "Cao": "High", "Nghiêm trọng": "Critical", "Chưa bắt đầu": "Not started", "Không áp dụng": "Not applicable",
  "DPO": "DPO", "Thành viên Ban BVDLCN": "Data protection committee member", "Chủ sở hữu dữ liệu": "Data owner",
  "Đầu mối phòng ban": "Department contact", "Nhân viên": "Staff",
  "Chuyển đến máy chủ đặt ở nước ngoài": "Transfer to servers abroad",
  "Lưu trữ, xử lý trên đám mây của nhà cung cấp nước ngoài": "Stored/processed on a foreign cloud provider",
  "Thu thập tại Việt Nam, chuyển đến nền tảng ở nước ngoài": "Collected in Vietnam, sent to a foreign platform",
  "Qua đối tác, đại lý trung gian tại Việt Nam": "Via a partner or agent in Vietnam", "Trường hợp khác": "Other case",
  // biện pháp kiểm soát mặc định (dữ liệu tạo sẵn)
  "Lập và duy trì sổ đăng ký hoạt động xử lý (RoPA)": "Maintain the record of processing activities (RoPA)",
  "Đánh giá tác động xử lý dữ liệu và nộp hồ sơ theo quy định": "Run impact assessments and file them as required",
  "Quy trình xử lý sự cố, thông báo trong 72 giờ": "Incident handling with 72-hour notification",
  "Tiếp nhận và xử lý yêu cầu của chủ thể dữ liệu": "Receive and handle data subject requests",
  "Quản lý và lưu bằng chứng sự đồng ý": "Manage and keep consent evidence",
  "Ban hành Chính sách bảo vệ dữ liệu cá nhân": "Issue the personal data protection policy",
  "Quy định phân loại dữ liệu và thời hạn lưu trữ": "Data classification and retention rules",
  "Thông báo xử lý dữ liệu cho khách hàng và người lao động": "Privacy notices for customers and employees",
  "Bổ nhiệm DPO và thành lập Ban BVDLCN": "Appoint a DPO and a data protection committee",
  "Đào tạo nhận thức BVDLCN hằng năm": "Annual data protection awareness training",
  "Đánh giá bên thứ ba và ký thỏa thuận xử lý dữ liệu": "Assess third parties and sign processing agreements",
  "Phân loại dữ liệu tự động": "Automatic data classification", "Quản lý tài khoản đặc quyền (PAM)": "Privileged access management (PAM)",
  "Mã hóa và quản lý khóa": "Encryption and key management", "Chống thất thoát dữ liệu (DLP)": "Data loss prevention (DLP)",
  "Che giấu dữ liệu ở môi trường kiểm thử": "Data masking in test environments", "Nhật ký và giám sát (Log, SIEM)": "Logging and monitoring (SIEM)",
  "Kiểm soát luồng dữ liệu xuyên biên giới": "Cross-border data flow controls", "EDR, sao lưu, kiểm thử xâm nhập": "EDR, backup, penetration testing",
};
// "Khách hàng" vừa là nhãn khung (Client) vừa là lựa chọn đối tượng chủ thể (Customers): tv() dùng nghĩa dữ liệu.
const OPTION: Record<string, string> = { "Khách hàng": "Customers" };

// Chuỗi có phần thay đổi (ngày giờ, tên) từ backend.
const PATTERNS: [RegExp, string][] = [
  [/^Quá hạn thông báo 72 giờ \(hạn (.+)\)$/, "72-hour notification overdue (due $1)"],
  [/^Còn (.+) giờ để thông báo \(hạn (.+)\)$/, "$1 h left to notify (due $2)"],
  [/^Quá hạn trả lời \(hạn (.+)\)$/, "Reply overdue (due $1)"],
  [/^Không có quyền với khách hàng '(.+)'$/, "No access to client '$1'"],
  [/^Không có khách hàng\/dự án '(.+)'$/, "Client/project '$1' not found"],
  [/^Không tìm thấy (.+) #(\d+)$/, "$1 #$2 not found"],
  [/^Không xóa được: đang được tham chiếu bởi (.+)$/, "Cannot delete: referenced by $1"],
  [/^'(.+)' chỉ có một bản ghi; hãy cập nhật bản ghi đang có$/, "'$1' has a single record; edit the existing one"],
  [/^Thiếu trường bắt buộc '(.+)'$/, "Missing required field '$1'"],
  [/^'(.+)': giá trị '(.+)' không nằm trong danh sách$/, "'$1': value '$2' is not an allowed option"],
  [/^'(.+)': (.+) không nằm trong danh sách$/, "'$1': $2 not in the allowed options"],
  [/^'(.+)': giá trị không hợp lệ$/, "'$1': invalid value"],
  [/^'(.+)': dài quá (\d+) ký tự$/, "'$1': longer than $2 characters"],
  [/^Dự án '(.+)' đã tồn tại$/, "Project '$1' already exists"],
  [/^Tài khoản '(.+)' đã tồn tại$/, "Account '$1' already exists"],
  [/^Không có tài khoản '(.+)'$/, "Account '$1' not found"],
  [/^Không có khách hàng: (.+)$/, "Unknown client: $1"],
  [/^Hoạt động này không chuyển dữ liệu ra nước ngoài, không dùng Mẫu (.+)$/, "This activity has no transfer abroad; Form $1 does not apply"],
];

export function t(vi: string, vars?: Record<string, string | number>): string {
  let s = vi;
  if (lang === "en") {
    s = EN[vi] ?? vi;
    if (s === vi) for (const [re, en] of PATTERNS) if (re.test(vi)) s = vi.replace(re, en);
  }
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.split(`{${k}}`).join(String(v));
  return s;
}

// Giá trị lựa chọn (dữ liệu) có thể trùng chữ giao diện, như "Khách hàng": ưu tiên nghĩa dữ liệu.
export const tv = (vi: string) => (lang === "en" && OPTION[vi]) || t(vi);
