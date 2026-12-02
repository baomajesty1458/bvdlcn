// Áp dụng giao diện sáng/tối đã lưu trước khi vẽ để không nháy màu (file riêng thay cho script nội tuyến, hợp với CSP).
try { var t = localStorage.getItem("dpms.theme"); if (t === "light" || t === "dark") document.documentElement.setAttribute("data-theme", t); } catch (e) {}
