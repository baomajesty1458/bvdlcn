import { Logo } from "./Logo";
import { useState } from "react";
import { t } from "./i18n";
import { api, User } from "./api";

// Tranh vẽ tay bằng SVG: cuốn sổ BVDLCN, mèo ngủ, con dấu, cốc cà phê, chậu cây.
// Vẽ hai lớp: lớp dưới xám, lớp trên có màu bị cắt (clip-path) theo tiến độ điền form.
function Scene({ stamped }: { stamped: boolean }) {
  const ink = "#2d2a26";
  return (
    <svg viewBox="0 0 520 600" className="scene" aria-hidden>
      <g stroke={ink} strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
        {/* nền loang */}
        <path d="M70 120C140 40 330 30 430 90s110 230 60 330-190 150-300 120S10 360 20 250 30 160 70 120Z" fill="#f4ead6" stroke="none" />

        {/* chậu cây */}
        <path d="M58 470h70l-10 70H68Z" fill="#c8693f" />
        <path d="M93 470c-6-40-40-60-60-62 8 22 28 50 60 62Z" fill="#5b9a6e" />
        <path d="M93 470c4-48 34-74 58-78-6 28-26 60-58 78Z" fill="#6fb383" />
        <path d="M93 470c-2-36 4-70 18-92 8 30 2 62-18 92Z" fill="#4a8a5d" />

        {/* sổ mở */}
        <path d="M110 330 260 300 410 330 404 498 260 470 116 498Z" fill="#1f6f7a" />
        <path d="M124 318 258 292 258 462 128 488Z" fill="#fffaf0" />
        <path d="M262 292 396 318 392 488 262 462Z" fill="#fffdf6" />
        <path d="M260 292v172" />
        <g strokeWidth="2" stroke="#b9ad97">
          <path d="M146 350l92-17M146 374l92-17M146 398l92-17M146 422l92-17M146 446l70-13" />
          <path d="M282 333l92 17M282 357l92 17M282 381l92 17M282 405l60 11" />
        </g>
        <text x="286" y="321" fontSize="15" fontWeight="700" fill={ink} stroke="none" transform="rotate(10 286 321)" fontFamily="Geist, sans-serif">
          SỔ BVDLCN
        </text>
        {/* dấu son đóng lên trang phải khi đăng nhập thành công */}
        {stamped && (
          <g className="imprint" transform="translate(338 430) rotate(-12)">
            <circle r="30" fill="none" stroke="#d4441f" strokeWidth="4" />
            <circle r="24" fill="none" stroke="#d4441f" strokeWidth="1.5" />
            <text y="5" textAnchor="middle" fontSize="11" fontWeight="800" fill="#d4441f" stroke="none" fontFamily="Geist, sans-serif">
              ĐÃ MỞ
            </text>
          </g>
        )}

        {/* mèo ngủ cuộn tròn trên trang trái */}
        <g className="cat">
          <path className="tail" d="M228 268c30 6 44 30 30 46-10 12-34 8-42-4" fill="none" strokeWidth="11" stroke={ink} />
          <path className="tail" d="M228 268c30 6 44 30 30 46-10 12-34 8-42-4" fill="none" strokeWidth="6" stroke="#f08a3c" />
          <ellipse cx="180" cy="272" rx="62" ry="40" fill="#f08a3c" />
          <path d="M150 248c10 8 12 22 4 34M176 238c8 10 8 24 0 36M202 242c6 10 4 22-4 32" stroke="#c8611f" strokeWidth="4" fill="none" />
          <g className="head">
            <circle cx="128" cy="262" r="30" fill="#f6a160" />
            <path className="ear" d="M108 242l-6-30 24 16Z" fill="#f6a160" />
            <path d="M136 236l14-26 8 30Z" fill="#f6a160" />
            <path d="M112 262c4 4 10 4 14 0M134 262c4 4 10 4 14 0" fill="none" strokeWidth="2.5" />
            <path d="M128 272l-3 3h6Z" fill="#e66a5c" strokeWidth="2" />
            <path d="M96 268l-16-2M96 275l-15 4M160 268l16-2M160 275l15 4" strokeWidth="1.5" />
          </g>
          <text className="zzz" x="88" y="214" fontSize="16" fill={ink} stroke="none" fontFamily="Geist, sans-serif">
            z
          </text>
        </g>

        {/* con dấu gỗ */}
        <g className="stamp-tool">
          <rect x="420" y="372" width="54" height="22" rx="4" fill="#d4441f" />
          <path d="M432 372c0-30 30-30 30 0" fill="#8a5a3c" />
          <circle cx="447" cy="330" r="16" fill="#a8714b" />
          <path d="M440 348h14v22h-14Z" fill="#a8714b" />
        </g>

        {/* cốc cà phê */}
        <g>
          <path className="steam s1" d="M396 120c-10-14 10-22 0-38" fill="none" strokeWidth="2.5" stroke="#9c948a" />
          <path className="steam s2" d="M414 120c-10-14 10-22 0-38" fill="none" strokeWidth="2.5" stroke="#9c948a" />
          <path d="M376 130h56l-6 64h-44Z" fill="#fffaf0" />
          <path d="M430 146c22 0 22 30-2 30" fill="none" />
          <path d="M380 150h48" stroke="#2f6fdc" strokeWidth="6" />
        </g>

        {/* bút */}
        <path d="M300 540l120-58 10 12-118 62-16 2Z" fill="#2f6fdc" />
        <path d="M420 482l18-8 4 10-12 10Z" fill="#f4ead6" />
      </g>
    </svg>
  );
}

export function Login({ onLogin }: { onLogin: (u: User) => void }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [show, setShow] = useState(false);
  const [done, setDone] = useState(false);

  // Màu loang từ trên xuống theo số ô đã điền; còn chút màu sẵn để tranh không xám hẳn.
  const progress = done ? 1 : 0.18 + (username ? 0.36 : 0) + (password ? 0.46 : 0);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const u = await api.login(username, password);
      setDone(true);
      // đợi con dấu đóng xong rồi mới vào app
      setTimeout(() => onLogin(u), matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 900);
    } catch (e: any) {
      setError(e.message);
      setBusy(false);
    }
  }

  return (
    <div className="signup">
      <form className={error ? "signup-form shake" : "signup-form"} onSubmit={submit} key={error}>
        <div className="brand">
          <Logo size={44} />
          <strong>Sổ BVDLCN</strong>
        </div>
        <h1>{t("Mở sổ bảo vệ dữ liệu của khách hàng")}</h1>
        <p className="signup-sub">{t("Đăng nhập để quản lý hồ sơ, sự cố và biểu mẫu Nghị định 356 cho các khách hàng được giao.")}</p>

        <div className="line-fld">
          <label htmlFor="l-user">{t("Tên đăng nhập")}</label>
          <input id="l-user" autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)} required autoFocus />
        </div>
        <div className="line-fld">
          <label htmlFor="l-pw">{t("Mật khẩu")}</label>
          <div className="line-pw">
            <input
              id="l-pw"
              type={show ? "text" : "password"}
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
            <button type="button" className="eye" onClick={() => setShow(!show)} aria-label={t(show ? "Ẩn mật khẩu" : "Hiện mật khẩu")} aria-pressed={show}>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
                <path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z" />
                <circle cx="12" cy="12" r="3" />
                {show && <path d="m3 3 18 18" />}
              </svg>
            </button>
          </div>
        </div>
        {error && (
          <p className="signup-error" role="alert">
            {error}
          </p>
        )}
        <button type="submit" className="pill" disabled={busy || !username || !password}>
          {t(done ? "Đã mở sổ" : busy ? "Đang kiểm tra" : "Đăng nhập")}
        </button>
        <p className="signup-foot">{t("Quên mật khẩu? Liên hệ quản trị viên để đặt lại.")}</p>
      </form>
      <div className="art" style={{ ["--fill" as any]: `${(1 - progress) * 100}%` }}>
        <div className="art-gray">
          <Scene stamped={false} />
        </div>
        <div className="art-color">
          <Scene stamped={done} />
        </div>
      </div>
    </div>
  );
}
