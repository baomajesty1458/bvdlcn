import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { api, Meta, User } from "./api";
import { Icon } from "./Icon";
import { Logo } from "./Logo";
import { lang, setLang, t } from "./i18n";

export const ROLE_LABEL = { admin: "Quản trị viên", consultant: "Tư vấn viên", viewer: "Chỉ xem" };

export const KIND_ICON: Record<string, string> = {
  dashboard: "dashboard", audit: "audit", forms: "policy", users: "person", ropa: "ropa", dpia: "dpia", consent: "consent", dsr: "dsr",
  incident: "incident", org: "org", policy: "policy", person: "person", vendor: "vendor", control: "control",
};

const store = {
  get: (k: string) => {
    try {
      return localStorage.getItem(k) || "";
    } catch {
      return "";
    }
  },
  set: (k: string, v: string) => {
    try {
      localStorage.setItem(k, v);
    } catch {
      /* chế độ riêng tư */
    }
  },
};

// Đóng khi bấm ra ngoài hoặc nhấn Esc.
function useDismiss(open: boolean, close: () => void) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const down = (e: MouseEvent) => ref.current && !ref.current.contains(e.target as Node) && close();
    const key = (e: KeyboardEvent) => e.key === "Escape" && close();
    document.addEventListener("mousedown", down);
    document.addEventListener("keydown", key);
    return () => {
      document.removeEventListener("mousedown", down);
      document.removeEventListener("keydown", key);
    };
  }, [open]);
  return ref;
}

// Sáng/tối: nút mặt trời-mặt trăng ở thanh trên; lựa chọn lưu ở localStorage (index.html áp dụng trước khi vẽ).
function useTheme(): [boolean, () => void] {
  const sys = () => matchMedia("(prefers-color-scheme: dark)").matches;
  const [dark, setDark] = useState(() => (store.get("dpms.theme") || (sys() ? "dark" : "light")) === "dark");
  useEffect(() => {
    document.documentElement.setAttribute("data-theme", dark ? "dark" : "light");
  }, [dark]);
  return [dark, () => (store.set("dpms.theme", dark ? "light" : "dark"), setDark(!dark))];
}

interface SideProps {
  meta: Meta;
  page: string;
  tenant: string;
  tenants: string[];
  user: User;
  open: boolean;
  go: (page: string) => void;
  onNewTenant: () => void;
}

export function Sidebar({ meta, page, tenant, tenants, user, open, go, onNewTenant }: SideProps) {
  const [mini, setMini] = useState(store.get("dpms.mini") === "1");
  const [shut, setShut] = useState<string[]>(() => store.get("dpms.shut").split("|").filter(Boolean));
  const toggle = (p: string) => {
    const next = shut.includes(p) ? shut.filter((x) => x !== p) : [...shut, p];
    setShut(next);
    store.set("dpms.shut", next.join("|"));
  };
  const item = (kind: string, label: string) => (
    <button key={kind} className={page === kind ? "nav on" : "nav"} onClick={() => go(kind)} title={mini ? label : undefined}>
      <Icon name={KIND_ICON[kind]} />
      <span>{label}</span>
    </button>
  );
  return (
    <aside className={`side${mini ? " mini" : ""}${open ? " open" : ""}`}>
      <div className="side-top">
        <div className="brand">
          <Logo size={34} />
          <strong>Sổ BVDLCN</strong>
        </div>
        <button
          className="icon-btn side-toggle"
          onClick={() => (setMini(!mini), store.set("dpms.mini", mini ? "" : "1"))}
          aria-label={t(mini ? "Mở rộng thanh bên" : "Thu gọn thanh bên")}
        >
          <Icon name="panel" />
        </button>
      </div>
      <div className="tenant">
        <span className="tenant-head">
          <label htmlFor="tenant-select">{t("Khách hàng")}</label>
          {user.role === "admin" && (
            <button className="tenant-add" onClick={onNewTenant} aria-label={t("Thêm khách hàng")}>
              <Icon name="plus" size={14} />
            </button>
          )}
        </span>
        <select id="tenant-select" value={tenant} onChange={(e) => (location.hash = `#/${encodeURIComponent(e.target.value)}/dashboard`)}>
          {tenants.map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
      </div>
      <nav>
        {item("dashboard", t("Tổng quan"))}
        {meta.pillars.map((p) => (
          <div key={p} className={shut.includes(p) ? "nav-group shut" : "nav-group"}>
            <button className="nav-title" onClick={() => toggle(p)} aria-expanded={!shut.includes(p)}>
              <span>{t(p)}</span>
              <Icon name="chevron" size={14} />
            </button>
            <div className="nav-items">
              <div>{meta.resources.filter((r) => r.pillar === p).map((r) => item(r.kind, t(r.label)))}</div>
            </div>
          </div>
        ))}
        <div className="nav-group">
          <span className="nav-title static">{t("Hồ sơ & hệ thống")}</span>
          {item("forms", t("Danh mục biểu mẫu"))}
          {item("audit", t("Nhật ký thay đổi"))}
          {user.role === "admin" && item("users", t("Quản lý tài khoản"))}
        </div>
      </nav>
    </aside>
  );
}

const rel = (iso: string) => {
  const m = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
  if (m < 1) return t("vừa xong");
  if (m < 60) return t("{n} phút trước", { n: m });
  if (m < 1440) return t("{n} giờ trước", { n: Math.round(m / 60) });
  return t("{n} ngày trước", { n: Math.round(m / 1440) });
};

interface TopProps {
  meta: Meta;
  title: string;
  tenant: string;
  user: User;
  go: (page: string, id?: number | null) => void;
  onMenu: () => void;
  onLogout: () => void;
}

export function Topbar({ meta, title, tenant, user, go, onMenu, onLogout }: TopProps) {
  const [dark, toggleTheme] = useTheme();
  const [menu, setMenu] = useState<"" | "bell" | "user" | "search">("");
  const [drawer, setDrawer] = useState(false);
  const [alerts, setAlerts] = useState<any[]>([]);
  const [log, setLog] = useState<any[] | null>(null);
  const [q, setQ] = useState("");
  const close = () => setMenu("");
  const bellRef = useDismiss(menu === "bell", close);
  const userRef = useDismiss(menu === "user", close);
  const searchRef = useDismiss(menu === "search", close);
  const label = (kind: string) => t(meta.resources.find((r) => r.kind === kind)?.label || kind);

  useEffect(() => {
    if (!tenant) return;
    api.dashboard(tenant).then((d) => setAlerts(d.attention)).catch(() => setAlerts([]));
  }, [tenant, title]);
  useEffect(() => {
    if (drawer && tenant) api.audit(tenant).then((r) => setLog(r.slice(0, 30))).catch(() => setLog([]));
  }, [drawer, tenant]);
  useEffect(() => {
    if (!drawer) return;
    const key = (e: KeyboardEvent) => e.key === "Escape" && setDrawer(false);
    document.addEventListener("keydown", key);
    return () => document.removeEventListener("keydown", key);
  }, [drawer]);

  const pages = [
    { kind: "dashboard", label: t("Tổng quan") },
    ...meta.resources.map((r) => ({ kind: r.kind, label: t(r.label) })),
    { kind: "forms", label: t("Danh mục biểu mẫu") },
    { kind: "audit", label: t("Nhật ký thay đổi") },
    ...(user.role === "admin" ? [{ kind: "users", label: t("Quản lý tài khoản") }] : []),
  ];
  const hits = pages.filter((p) => p.label.toLowerCase().includes(q.trim().toLowerCase())).slice(0, 6);
  const danger = alerts.filter((a) => a.severity === "danger").length;
  const initials = user.username.slice(0, 2).toUpperCase();

  return (
    <header className="topbar">
      <button className="icon-btn menu-btn" onClick={onMenu} aria-label={t("Mở menu")}>
        <Icon name="menu" />
      </button>
      <div className="crumb">
        <span>{tenant}</span>
        <strong>{title}</strong>
      </div>
      <div className="top-search" ref={searchRef}>
        <Icon name="search" size={16} />
        <input
          placeholder={t("Tìm trang")}
          value={q}
          onChange={(e) => (setQ(e.target.value), setMenu("search"))}
          onFocus={() => setMenu("search")}
          onKeyDown={(e) => {
            if (e.key === "Enter" && hits[0]) (go(hits[0].kind), setQ(""), close());
          }}
          aria-label={t("Tìm trang")}
        />
        {menu === "search" && hits.length > 0 && (
          <div className="pop pop-search">
            {hits.map((h) => (
              <button key={h.kind} className="pop-row" onMouseDown={() => (go(h.kind), setQ(""), close())}>
                <span className="tile t-slate">
                  <Icon name={KIND_ICON[h.kind]} size={16} />
                </span>
                {h.label}
              </button>
            ))}
          </div>
        )}
      </div>
      <div className="top-actions">
        <button className="icon-btn lang-btn" onClick={() => setLang(lang === "vi" ? "en" : "vi")} aria-label={t("Đổi ngôn ngữ")} title={t("Đổi ngôn ngữ")}>
          {lang === "vi" ? "VI" : "EN"}
        </button>
        <button className="icon-btn" onClick={toggleTheme} aria-label={t(dark ? "Chuyển giao diện sáng" : "Chuyển giao diện tối")}>
          <span className="swap-icon" key={String(dark)}>
            <Icon name={dark ? "sun" : "moon"} />
          </span>
        </button>
        <button className="icon-btn" onClick={() => setDrawer(true)} aria-label={t("Hoạt động gần đây")}>
          <Icon name="activity" />
        </button>
        <div className="pop-anchor" ref={bellRef}>
          <button
            className="icon-btn"
            onClick={() => setMenu(menu === "bell" ? "" : "bell")}
            aria-label={`${t("Việc cần xử lý")}: ${alerts.length}`}
            aria-expanded={menu === "bell"}
          >
            <Icon name="bell" />
            {alerts.length > 0 && <span className={danger ? "dot-count hot" : "dot-count"}>{alerts.length > 9 ? "9+" : alerts.length}</span>}
          </button>
          {menu === "bell" && (
            <div className="pop pop-bell">
              <div className="pop-head">
                <strong>{t("Việc cần xử lý")}</strong>
                <span className="num muted">{alerts.length}</span>
              </div>
              {alerts.length === 0 && <p className="muted pop-empty">{t("Không có việc quá hạn")}</p>}
              <div className="pop-list">
                {alerts.slice(0, 8).map((a, i) => (
                  <button key={i} className="pop-row" onClick={() => (go(a.kind, a.id), close())}>
                    <span className={a.severity === "danger" ? "tile t-red" : "tile t-amber"}>
                      <Icon name={KIND_ICON[a.kind]} size={16} />
                    </span>
                    <span className="pop-text">
                      <strong>{t(a.title)}</strong>
                      <small>{t(a.why)}</small>
                    </span>
                  </button>
                ))}
              </div>
              <button className="pop-foot" onClick={() => (go("dashboard"), close())}>
                {t("Xem tất cả ở Tổng quan")}
              </button>
            </div>
          )}
        </div>
        <div className="pop-anchor" ref={userRef}>
          <button className="avatar" onClick={() => setMenu(menu === "user" ? "" : "user")} aria-label={t("Tài khoản")} aria-expanded={menu === "user"}>
            {initials}
          </button>
          {menu === "user" && (
            <div className="pop pop-user">
              <div className="pop-head col">
                <strong>{user.username}</strong>
                <small className="muted">{t(ROLE_LABEL[user.role])}</small>
              </div>
              <div className="seg-label">{t("Ngôn ngữ")}</div>
              <div className="seg" role="group" aria-label={t("Ngôn ngữ")}>
                <button aria-pressed={lang === "vi"} onClick={() => lang !== "vi" && setLang("vi")}>
                  Tiếng Việt
                </button>
                <button aria-pressed={lang === "en"} onClick={() => lang !== "en" && setLang("en")}>
                  English
                </button>
              </div>
              <button className="pop-row" onClick={onLogout}>
                <span className="tile t-slate">
                  <Icon name="logout" size={16} />
                </span>
                {t("Đăng xuất")}
              </button>
            </div>
          )}
        </div>
      </div>

      {drawer &&
        createPortal(
          // gắn vào body: thanh trên có backdrop-filter nên phần tử fixed bên trong sẽ bị giam trong nó
          <div className="drawer-layer" onMouseDown={(e) => e.target === e.currentTarget && setDrawer(false)}>
            <aside className="drawer" role="dialog" aria-label={t("Hoạt động gần đây")}>
              <div className="drawer-head">
                <strong>{t("Hoạt động gần đây")}</strong>
                <button className="icon-btn on-accent" onClick={() => setDrawer(false)} aria-label={t("Đóng")}>
                  <Icon name="x" />
                </button>
              </div>
              <div className="drawer-body">
                {log === null && <p className="muted">{t("Đang tải")}</p>}
                {log?.length === 0 && <p className="muted">{t("Chưa có thao tác nào")}</p>}
                <ol className="timeline">
                  {log?.map((r, i) => {
                    const [icon, tone, verb] =
                      r.action === "create" ? ["plus", "t-green", "thêm"] : r.action === "delete" ? ["trash", "t-red", "xóa"] : ["pencil", "t-blue", "sửa"];
                    return (
                      <li key={r.id} style={{ animationDelay: `${Math.min(i, 12) * 30}ms` }}>
                        <span className={`tile ${tone}`}>
                          <Icon name={icon} size={16} />
                        </span>
                        <div>
                          <p>
                            <strong>{r.actor}</strong> {t(verb)} {label(r.kind)}
                            {r.record_id ? ` #${r.record_id}` : ""}
                          </p>
                          <small className="muted">{rel(r.at)}</small>
                        </div>
                      </li>
                    );
                  })}
                </ol>
                <button className="pop-foot" onClick={() => (go("audit"), setDrawer(false))}>
                  {t("Mở nhật ký đầy đủ")}
                </button>
              </div>
            </aside>
          </div>,
          document.body,
        )}
    </header>
  );
}
