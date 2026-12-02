import { useEffect, useState } from "react";
import { api, User } from "./api";
import { Icon } from "./Icon";
import { ROLE_LABEL } from "./Shell";
import { stamp } from "./Stamp";
import { t } from "./i18n";

type Role = User["role"];
const ROLES: Role[] = ["admin", "consultant", "viewer"];
const ROLE_HELP: Record<Role, string> = {
  admin: "Xem và sửa mọi khách hàng, quản lý tài khoản",
  consultant: "Xem và sửa các khách hàng được gán",
  viewer: "Chỉ xem các khách hàng được gán (phù hợp cho đối tác)",
};
const EVENT: Record<string, string> = {
  login_ok: "Đăng nhập", login_failed: "Đăng nhập sai", login_locked: "Bị khóa tạm", forbidden: "Bị chặn quyền",
  user_created: "Tạo tài khoản", user_updated: "Sửa tài khoản", user_deleted: "Xóa tài khoản",
};

// Mật khẩu ngẫu nhiên đủ mạnh để gửi cho đối tác (crypto.getRandomValues, không dùng Math.random).
function randomPassword() {
  const chars = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789-_!@#";
  const buf = new Uint32Array(16);
  crypto.getRandomValues(buf);
  return Array.from(buf, (n) => chars[n % chars.length]).join("");
}

interface Draft {
  username: string;
  role: Role;
  tenants: string[];
  password: string;
}

function AccountForm({ initial, tenants, editing, onDone, onCancel }: {
  initial: Draft; tenants: string[]; editing: boolean; onDone: () => void; onCancel: () => void;
}) {
  const [d, setD] = useState<Draft>(initial);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [shown, setShown] = useState(false);
  const set = (patch: Partial<Draft>) => setD({ ...d, ...patch });

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const body = { role: d.role, tenants: d.tenants, password: d.password || undefined };
      if (editing) await api.updateUser(d.username, body);
      else await api.createUser({ username: d.username, ...body });
      stamp(t("Đã lưu"));
      onDone();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="card record-form rise" onSubmit={submit}>
      <div className="card-head">
        <h2>{editing ? t("Sửa tài khoản {u}", { u: d.username }) : t("Thêm tài khoản")}</h2>
      </div>
      <div className="grid">
        <div className="fld">
          <label htmlFor="u-name">{t("Tên đăng nhập")}</label>
          <input id="u-name" value={d.username} onChange={(e) => set({ username: e.target.value })} disabled={editing} required autoComplete="off" />
          <small>{t("3–64 ký tự: chữ, số, dấu chấm, gạch dưới, gạch ngang, @")}</small>
        </div>
        <div className="fld">
          <label htmlFor="u-role">{t("Vai trò")}</label>
          <select id="u-role" value={d.role} onChange={(e) => set({ role: e.target.value as Role })}>
            {ROLES.map((r) => (
              <option key={r} value={r}>
                {t(ROLE_LABEL[r])}
              </option>
            ))}
          </select>
          <small>{t(ROLE_HELP[d.role])}</small>
        </div>
        <div className="fld wide">
          <label htmlFor="u-pw">{editing ? t("Đặt lại mật khẩu (để trống nếu giữ nguyên)") : t("Mật khẩu")}</label>
          <div className="pw-row">
            <input
              id="u-pw"
              type={shown ? "text" : "password"}
              value={d.password}
              onChange={(e) => set({ password: e.target.value })}
              required={!editing}
              autoComplete="new-password"
            />
            <button type="button" onClick={() => (set({ password: randomPassword() }), setShown(true))}>
              {t("Tạo ngẫu nhiên")}
            </button>
            {d.password && (
              <button type="button" onClick={() => navigator.clipboard?.writeText(d.password)} aria-label={t("Sao chép mật khẩu")}>
                {t("Sao chép")}
              </button>
            )}
          </div>
          <small>{t("Tối thiểu 10 ký tự, không dễ đoán, không chứa tên đăng nhập. Đặt lại mật khẩu sẽ đăng xuất mọi phiên của người đó.")}</small>
        </div>
        {d.role !== "admin" && (
          <div className="fld wide">
            <span className="label-like" id="u-tenants">
              {t("Khách hàng được truy cập")}
            </span>
            <div className="chips" role="group" aria-labelledby="u-tenants">
              {tenants.map((x) => (
                <label key={x} className={d.tenants.includes(x) ? "chip on" : "chip"}>
                  <input
                    type="checkbox"
                    checked={d.tenants.includes(x)}
                    onChange={() => set({ tenants: d.tenants.includes(x) ? d.tenants.filter((y) => y !== x) : [...d.tenants, x] })}
                  />
                  {x}
                </label>
              ))}
            </div>
            {d.tenants.length === 0 && <small className="warn-text">{t("Chưa gán khách hàng nào: người này đăng nhập sẽ không thấy dữ liệu.")}</small>}
          </div>
        )}
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <div className="actions">
        <button type="submit" className="primary" disabled={busy}>
          {t(busy ? "Đang lưu" : "Lưu")}
        </button>
        <button type="button" onClick={onCancel}>
          {t("Hủy")}
        </button>
      </div>
    </form>
  );
}

export function Users({ me }: { me: User }) {
  const [list, setList] = useState<User[]>([]);
  const [tenants, setTenants] = useState<string[]>([]);
  const [log, setLog] = useState<any[]>([]);
  const [editing, setEditing] = useState<Draft | null>(null);
  const [isNew, setIsNew] = useState(false);
  const [error, setError] = useState("");

  const reload = () => {
    Promise.all([api.users(), api.tenants(), api.securityLog()])
      .then(([u, tn, lg]) => (setList(u), setTenants(tn), setLog(lg.slice(0, 100))))
      .catch((e) => setError(e.message));
  };
  useEffect(reload, []);

  async function remove(u: User) {
    if (!confirm(t('Xóa tài khoản "{u}"? Người này sẽ bị đăng xuất ngay.', { u: u.username }))) return;
    try {
      await api.deleteUser(u.username);
      stamp(t("Đã xóa"));
      reload();
    } catch (e: any) {
      setError(e.message);
    }
  }

  return (
    <section>
      <header className="page-head">
        <div>
          <h1>{t("Quản lý tài khoản")}</h1>
          <p className="sub">{t("Tạo tài khoản cho tư vấn viên và đối tác, gán khách hàng được truy cập.")}</p>
        </div>
        <div className="head-actions">
          <button className="primary" onClick={() => (setIsNew(true), setEditing({ username: "", role: "viewer", tenants: [], password: "" }))}>
            <Icon name="plus" size={16} /> {t("Thêm tài khoản")}
          </button>
        </div>
      </header>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {editing && (
        <AccountForm
          key={editing.username + isNew}
          initial={editing}
          tenants={tenants}
          editing={!isNew}
          onDone={() => (setEditing(null), reload())}
          onCancel={() => setEditing(null)}
        />
      )}
      <div className="card table-wrap">
        <table>
          <thead>
            <tr>
              <th>{t("Tên đăng nhập")}</th>
              <th>{t("Vai trò")}</th>
              <th>{t("Khách hàng được truy cập")}</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {list.map((u) => (
              <tr key={u.username} className="static">
                <td>
                  <strong>{u.username}</strong>
                  {u.username.toLowerCase() === me.username.toLowerCase() && <span className="muted"> · {t("bạn")}</span>}
                </td>
                <td>
                  <span className={`role-tag r-${u.role}`}>{t(ROLE_LABEL[u.role])}</span>
                </td>
                <td>{u.role === "admin" ? <span className="muted">{t("Tất cả")}</span> : u.tenants.join(", ") || <span className="warn-text">{t("Chưa gán")}</span>}</td>
                <td className="row-actions">
                  <button onClick={() => (setIsNew(false), setEditing({ username: u.username, role: u.role, tenants: u.tenants, password: "" }))}>
                    {t("Sửa")}
                  </button>
                  {u.username.toLowerCase() !== me.username.toLowerCase() && (
                    <button className="danger" onClick={() => remove(u)}>
                      {t("Xóa")}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card table-wrap">
        <div className="card-head">
          <h2>{t("Nhật ký bảo mật")}</h2>
          <span className="muted small">{t("100 sự kiện gần nhất")}</span>
        </div>
        <table>
          <thead>
            <tr>
              <th>{t("Thời điểm")}</th>
              <th>{t("Sự kiện")}</th>
              <th>{t("Tài khoản")}</th>
              <th>IP</th>
              <th>{t("Chi tiết")}</th>
            </tr>
          </thead>
          <tbody>
            {log.length === 0 && (
              <tr className="static">
                <td colSpan={5} className="empty">
                  {t("Chưa có sự kiện")}
                </td>
              </tr>
            )}
            {log.map((e, i) => (
              <tr key={i} className="static">
                <td className="at">{e.at.replace("T", " ")}</td>
                <td>
                  <span className={["login_failed", "login_locked", "forbidden"].includes(e.event) ? "badge danger" : "badge ok"}>
                    {t(EVENT[e.event] || e.event)}
                  </span>
                </td>
                <td>{e.username || "—"}</td>
                <td className="at">{e.ip || "—"}</td>
                <td className="detail">{e.detail}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
