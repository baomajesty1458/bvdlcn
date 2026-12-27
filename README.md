# Sổ BVDLCN

Ứng dụng web quản trị chương trình bảo vệ dữ liệu cá nhân theo Nghị định 356/2025/NĐ-CP, dành cho đơn vị tư vấn
quản lý nhiều khách hàng. Tách ra từ dự án `D:\python\dataclassification` (công cụ phân loại dữ liệu vẫn ở dự án đó).

Mỗi khách hàng có sổ riêng gồm 10 module theo 4 trụ cột (Quy trình, Chính sách, Con người, Công nghệ): hồ sơ tổ chức,
hoạt động xử lý (RoPA), đánh giá tác động (DPIA), sự đồng ý, yêu cầu của chủ thể, sự cố, chính sách, nhân sự,
bên thứ ba, biện pháp kiểm soát. Có trang tổng quan mức tuân thủ và việc quá hạn, nhật ký thay đổi, danh mục 13 biểu mẫu
của Phụ lục Nghị định (tự điền 6 mẫu: 01a, 02a, 03a, 08, 09, 10; tải mẫu trống cho mọi mẫu), giao diện Việt/Anh, sáng/tối.

## Cài đặt

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
cd web
npm install
npm run build
```

## Chạy

```
run.bat
```

(hoặc `.venv\Scripts\python.exe server.py --port 8600`), rồi mở http://127.0.0.1:8600.

Lần đầu, tạo quản trị viên (mật khẩu nhập qua bàn phím):

```
.venv\Scripts\python.exe scripts\manage_users.py add admin --role admin
```

Sau đó quản trị viên tạo tài khoản cho tư vấn viên và đối tác ngay trên web, mục **Quản lý tài khoản**.
Dữ liệu mẫu để thử: `.venv\Scripts\python.exe scripts\seed_demo.py` (tạo khách hàng "Công ty Mẫu").

## Chạy bằng Docker

Cần Docker có Compose v2 trên máy chủ Linux. Không cần cài Python hay Node: ảnh tự build giao diện.

```
git clone https://github.com/baomajesty1458/bvdlcn.git && cd bvdlcn
mkdir -p data projects && sudo chown -R 1000:1000 data projects
docker compose up -d --build
docker compose exec bvdlcn python scripts/manage_users.py add admin --role admin
```

- App nghe ở `127.0.0.1:8600` của máy chủ; để Caddy đứng trước lo HTTPS (`reverse_proxy 127.0.0.1:8600`).
- Dữ liệu nằm ở `data/` và `projects/` trên máy chủ, không nằm trong ảnh. Container chạy bằng uid 1000 nên hai thư mục
  phải thuộc uid đó. Chuyển từ bản đang chạy: dừng app cũ, chép hai thư mục này vào rồi `chown` như trên; không cần tạo lại admin.
- Trong Docker, app luôn thấy IP của mạng Docker chứ không phải IP người dùng, nên cần file `.env` cạnh `compose.yaml`
  để khóa đăng nhập tính đúng từng người: `BVDLCN_CLIENT_IP_HEADER=CF-Connecting-IP` khi có Cloudflare (máy chủ gốc chỉ nhận
  kết nối từ Cloudflare), hoặc `X-Forwarded-For` khi Caddy nhận kết nối trực tiếp. Có thể thêm
  `BVDLCN_SECURITY_CONTACT`, `BVDLCN_PORT`.
- Cập nhật: `git pull && docker compose up -d --build`. Xem log: `docker compose logs -f`.
- Sao lưu: `docker compose stop && tar czf bvdlcn-$(date +%F).tgz data projects && docker compose start`.

## Chạy bằng Arcane

Đã thử với Arcane 2.15.0: kéo mã từ Git, tự build ảnh, tự cập nhật khi có commit mới.

1. **Customization → Git Repositories → Add Repository**: URL `https://github.com/baomajesty1458/bvdlcn.git`.
2. **Projects →** mũi tên cạnh **Create Project → From Git Repo**: chọn **Pull**, tên `bvdlcn`, nhánh `main`,
   Compose File Path `compose.yaml`, và **bật Sync Files** (không bật thì thiếu mã nguồn, không build được).
3. Trước khi chạy, mở dự án và điền phần `.env`:

   ```
   BVDLCN_DATA=bvdlcn-data
   BVDLCN_PROJECTS=bvdlcn-projects
   BVDLCN_CLIENT_IP_HEADER=CF-Connecting-IP
   ```

   Hai dòng đầu đưa dữ liệu vào Docker volume, nằm ngoài thư mục dự án của Arcane. Header IP chọn như mục Docker ở trên.
   Reverse proxy ở máy khác thì thêm `BVDLCN_BIND=<IP nội bộ của máy Arcane>` và chặn cổng 8600 bằng tường lửa, chỉ cho proxy vào.
4. Bấm **Build & Deploy**, rồi mở terminal của container và chạy
   `python scripts/manage_users.py add admin --role admin`.

- Chuyển dữ liệu cũ (thay cho tạo admin): dừng app cũ và dừng dự án trong Arcane, đứng ở thư mục chứa `data/`, `projects/` cũ rồi chạy
  `docker run --rm -u 0 -v "$PWD:/old:ro" -v bvdlcn-data:/app/data -v bvdlcn-projects:/app/projects bvdlcn sh -c "cp -r /old/data /old/projects /app/ && chown -R 1000:1000 data projects"`.
- Khi **Destroy** dự án, đừng chọn xóa volume: hai volume này là toàn bộ dữ liệu khách hàng. Nhớ sao lưu chúng định kỳ.

## Dữ liệu

| Đường dẫn | Nội dung |
|---|---|
| `projects\<khách hàng>\privacy.sqlite` | Sổ của từng khách hàng (đổi thư mục bằng `BVDLCN_PROJECTS_DIR`) |
| `data\users.sqlite` | Tài khoản, phiên đăng nhập, nhật ký bảo mật (đổi bằng `BVDLCN_USERS_DB`) |

Hai thư mục này không đưa vào git (`.gitignore`); hãy sao lưu định kỳ.

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `src\bvdlcn\` | Backend FastAPI: `api.py`, `users.py` (tài khoản, phiên, nhật ký bảo mật), `schema.py` (khai báo module), `store.py`, `dashboard.py`, `forms.py` (xuất biểu mẫu), `config.py` |
| `web\` | Giao diện React + TypeScript (Vite); bản build ở `web\dist` do server phục vụ |
| `config\nd356\` | Văn bản gốc Nghị định 356 và mẫu .docx dùng để điền |
| `scripts\` | `manage_users.py` (tài khoản bằng lệnh), `seed_demo.py` (dữ liệu mẫu) |
| `tests\` | `pytest` |

Phát triển giao diện: chạy server ở cổng 8600 rồi `cd web` và `npm run dev` (Vite ở 5173 chuyển `/api` sang 8600).
Kiểm thử: `.venv\Scripts\python.exe -m pytest -q`.

## Mở rộng

Mỗi module được khai báo một lần trong `src\bvdlcn\schema.py` (trường, kiểu, lựa chọn, trường tự tính); API và giao diện
đọc khai báo này nên thêm trường hay thêm module không cần sửa giao diện. Thời hạn 72 giờ và chu kỳ đào tạo nằm ở đầu file;
hãy đối chiếu với quy định hiện hành. Chữ tiếng Anh nằm trong `web\src\i18n.ts` (khóa là chữ tiếng Việt).

## Bảo mật

- Mặc định server chỉ nghe `127.0.0.1`. Trước khi mở cho máy khác (`--host 0.0.0.0`), đặt sau reverse proxy HTTPS.
- Mọi lệnh gọi `/api` (trừ đăng nhập) cần đăng nhập theo từng người; mật khẩu băm bằng scrypt có salt.
- Vai trò: `admin` thấy và sửa mọi khách hàng, tạo khách hàng, quản lý tài khoản; `consultant` chỉ thấy và sửa khách hàng
  được gán; `viewer` chỉ xem khách hàng được gán (phù hợp cho đối tác). Truy cập khách hàng không được gán trả 403.
- Quản lý tài khoản trên web (chỉ admin): thêm, gán khách hàng, đổi vai trò, đặt lại mật khẩu (có nút tạo mật khẩu ngẫu nhiên),
  xóa, xem nhật ký bảo mật. Không tự xóa hay tự hạ quyền của chính mình; luôn phải còn ít nhất một admin.
  Lệnh tương đương: `scripts\manage_users.py add | set | passwd | remove | list | log`.
- Mật khẩu: tối thiểu 10 ký tự, không nằm trong danh sách mật khẩu phổ biến, không chỉ gồm số, không chứa tên đăng nhập.
- Phiên là cookie `HttpOnly`, `SameSite=Strict`; hết hạn sau 12 giờ hoặc 30 phút không thao tác; DB chỉ lưu băm của token.
  Đổi mật khẩu hoặc xóa người dùng sẽ đăng xuất mọi phiên của người đó. Cookie tự bật cờ `Secure` khi chạy sau HTTPS
  (hoặc reverse proxy gửi `X-Forwarded-Proto: https`); ép bật bằng `BVDLCN_COOKIE_SECURE=1`.
- Đăng nhập sai 5 lần trong 15 phút từ cùng một IP thì cặp (tài khoản, IP) đó bị khóa tạm 15 phút; một IP sai quá 50 lần
  (mọi tài khoản) cũng bị khóa. Người ở IP khác không bị khóa oan. Phản hồi 429 kèm `Retry-After` (giây).
  Bộ đếm nằm trong bộ nhớ một tiến trình: chạy nhiều worker thì cần chuyển sang nơi lưu chung.
- Chạy sau Cloudflare/reverse proxy: đặt `BVDLCN_CLIENT_IP_HEADER=CF-Connecting-IP` (hoặc header proxy của bạn) để lấy
  đúng IP người dùng, nếu không mọi người dùng chung IP của proxy. Chỉ đặt khi máy chủ gốc **chỉ** nhận kết nối từ proxy đó.
- Mọi phản hồi có header bảo mật (CSP chỉ cho script từ chính máy chủ, chặn nhúng iframe, `nosniff`, `no-referrer`,
  `Cross-Origin-Opener-Policy`, `Cross-Origin-Resource-Policy`); khi chạy HTTPS thêm HSTS 1 năm (`includeSubDomains`,
  chưa `preload`). API trả `Cache-Control: no-store`; lỗi dữ liệu 422 chỉ báo chung, không lộ cấu trúc request;
  đường `/api` không tồn tại hay sai phương thức luôn trả 404. Đặt `BVDLCN_SECURITY_CONTACT=mailto:...` để bật
  `/.well-known/security.txt`. Trang `/docs`, `/openapi.json` tắt mặc định, bật bằng `BVDLCN_API_DOCS=1` khi phát triển.
- Giới hạn dữ liệu: request tối đa 1 MB, trường văn bản 500 ký tự, ô mô tả nhiều dòng 10.000 ký tự.
- Xuất sổ RoPA ra Excel luôn lưu chữ người dùng nhập dạng văn bản (chặn chèn công thức `=...`).
- Nhật ký thay đổi dữ liệu ghi theo tài khoản đăng nhập; nhật ký bảo mật (đăng nhập đúng/sai, bị khóa, bị chặn quyền,
  thay đổi tài khoản) lưu trong `data\users.sqlite`.
- Dữ liệu khách hàng lưu SQLite không mã hóa: khi đưa lên máy chủ, bật mã hóa ổ đĩa (BitLocker/LUKS).
- Ở các module sự đồng ý và yêu cầu của chủ thể, chỉ nhập **mã chủ thể** (mã khách hàng, mã giả danh), không nhập họ tên hay CCCD.

### Cấu hình ở máy chủ triển khai (ngoài mã nguồn)

- Cloudflare: bật **Always Use HTTPS** và **Minimum TLS Version = 1.2** (SSL/TLS → Edge Certificates).
- Caddy: giấu header `Via` bằng `header -Via` trong khối site (kiểm tra lại bằng `curl -I` sau khi đổi).
- DNS của tên miền: nâng DMARC từ `p=none` lên `p=quarantine` rồi `p=reject` sau khi xem báo cáo; SPF đổi `~all` thành
  `-all` khi đã liệt kê đủ máy gửi thư; thêm bản ghi CAA chỉ cho CA đang dùng (vd `0 issue "letsencrypt.org"`,
  và CA của Cloudflare nếu dùng chứng chỉ edge của Cloudflare).
