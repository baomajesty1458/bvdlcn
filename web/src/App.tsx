import { useEffect, useState } from "react";
import { api, Meta, setOnUnauthorized, User } from "./api";
import { Dashboard } from "./Dashboard";
import { ResourcePage } from "./ResourcePage";
import { StampLayer } from "./Stamp";
import { Login } from "./Login";
import { Sidebar, Topbar } from "./Shell";
import { t } from "./i18n";
import { Forms } from "./Forms";
import { Users } from "./Users";

// Định tuyến bằng hash: #/<tenant>/<trang>/<id>
function parseHash() {
  const [tenant = "", page = "dashboard", id = ""] = location.hash.replace(/^#\/?/, "").split("/").map(decodeURIComponent);
  return { tenant, page, id: id ? Number(id) : null };
}

function Audit({ tenant }: { tenant: string }) {
  const [rows, setRows] = useState<any[]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    api.audit(tenant).then(setRows).catch((e) => setError(e.message));
  }, [tenant]);
  return (
    <section>
      <header className="page-head">
        <div>
          <h1>{t("Nhật ký thay đổi")}</h1>
          <p className="sub">{t("Mọi thao tác thêm, sửa, xóa đều được ghi lại, không sửa hay xóa được từ giao diện.")}</p>
        </div>
      </header>
      {error && <p className="error">{error}</p>}
      <div className="card table-wrap">
        <table>
          <thead>
            <tr>
              <th>{t("Thời điểm")}</th>
              <th>{t("Người thao tác")}</th>
              <th>{t("Hành động")}</th>
              <th>{t("Module")}</th>
              <th>{t("Bản ghi")}</th>
              <th>{t("Chi tiết")}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td className="at">{r.at.replace("T", " ")}</td>
                <td>{r.actor}</td>
                <td>{t({ create: "Thêm", update: "Sửa", delete: "Xóa" }[r.action as string] || r.action)}</td>
                <td>{r.kind}</td>
                <td>{r.record_id}</td>
                <td className="detail">
                  {r.action === "update"
                    ? Object.entries(r.detail)
                        .map(([k, v]: any) => `${k}: ${JSON.stringify(v[0])} → ${JSON.stringify(v[1])}`)
                        .join("; ")
                    : t("{n} trường", { n: Object.keys(r.detail).length })}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function App() {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [tenants, setTenants] = useState<string[]>([]);
  const [route, setRoute] = useState(parseHash());
  const [error, setError] = useState("");
  const [user, setUser] = useState<User | null | undefined>(undefined); // undefined = đang kiểm tra phiên
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    setOnUnauthorized(() => setUser(null));
    api.me().then(setUser).catch(() => setUser(null));
    const on = () => setRoute(parseHash());
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);

  useEffect(() => {
    if (!user) return;
    setError("");
    Promise.all([api.meta(), api.tenants()])
      .then(([m, t]) => {
        setMeta(m);
        setTenants(t);
        if (!parseHash().tenant && t.length) location.hash = `#/${encodeURIComponent(t[t.length > 1 ? 1 : 0])}/dashboard`;
      })
      .catch((e) => setError(e.message));
  }, [user]);

  useEffect(() => {
    if (user && meta && route.tenant && !tenants.includes(route.tenant)) api.tenants().then(setTenants).catch(() => {});
  }, [route.tenant, meta]);

  const go = (page: string, id?: number | null) => {
    location.hash = `#/${encodeURIComponent(route.tenant)}/${page}${id ? "/" + id : ""}`;
    setMenuOpen(false);
  };

  async function newTenant() {
    const name = prompt(t("Tên khách hàng/dự án mới:"));
    if (!name) return;
    try {
      const t = await api.createTenant(name);
      setTenants(await api.tenants());
      location.hash = `#/${encodeURIComponent(t.name)}/org`;
    } catch (e: any) {
      alert(t(e.message));
    }
  }

  async function logout() {
    await api.logout().catch(() => {});
    setUser(null);
    setMeta(null);
    setTenants([]);
  }

  if (user === null) return <Login onLogin={setUser} />;
  if (!user || !meta)
    return (
      <div className="boot">
        {error ? <p className="error">{t("Không kết nối được API: {e}", { e: error })}</p> : <p className="muted">{t("Đang mở sổ")}</p>}
      </div>
    );
  const canEdit = user.role !== "viewer";

  const resource = meta.resources.find((r) => r.kind === route.page);

  const title =
    route.page === "dashboard" ? t("Tổng quan") : route.page === "audit" ? t("Nhật ký thay đổi") : route.page === "forms" ? t("Danh mục biểu mẫu") : route.page === "users" ? t("Quản lý tài khoản") : t(resource?.label || route.page);

  return (
    <div className="layout">
      <Sidebar
        meta={meta}
        page={route.page}
        tenant={route.tenant}
        tenants={tenants}
        user={user}
        open={menuOpen}
        go={go}
        onNewTenant={newTenant}
      />
      {menuOpen && <div className="scrim" onClick={() => setMenuOpen(false)} />}
      <div className="frame">
        <Topbar meta={meta} title={title} tenant={route.tenant} user={user} go={go} onMenu={() => setMenuOpen(!menuOpen)} onLogout={logout} />
        <main>
        <div className="enter" key={route.tenant + route.page}>
        {!route.tenant ? (
          <p className="muted">{t("Chưa được gán khách hàng nào")}</p>
        ) : route.page === "dashboard" ? (
          <Dashboard tenant={route.tenant} meta={meta} go={go} />
        ) : route.page === "users" && user.role === "admin" ? (
          <Users me={user} />
        ) : route.page === "forms" ? (
          <Forms meta={meta} go={go} />
        ) : route.page === "audit" ? (
          <Audit tenant={route.tenant} />
        ) : resource ? (
          <ResourcePage
            key={route.tenant + resource.kind}
            tenant={route.tenant}
            meta={meta}
            resource={resource}
            canEdit={canEdit}
            openId={route.id}
            onOpen={(id) => go(resource.kind, id)}
          />
        ) : (
          <p className="error">{t("Không có trang “{p}”", { p: route.page })}</p>
        )}
        </div>
        </main>
      </div>
      <StampLayer />
    </div>
  );
}
