import { useEffect, useMemo, useState } from "react";
import { t, tv } from "./i18n";
import { api, Field, Meta, Rec, Resource } from "./api";
import { RecordForm } from "./RecordForm";
import { stamp } from "./Stamp";

interface Props {
  tenant: string;
  meta: Meta;
  resource: Resource;
  canEdit: boolean; // viewer: chỉ xem
  openId: number | null;
  onOpen: (id: number | null) => void;
}

function show(f: Field, v: any, refTitle: (kind: string, id: number) => string): string {
  if (v === null || v === undefined || v === "") return "";
  if (f.type === "bool") return t(v ? "Có" : "Không");
  if (f.type === "multiselect") return (v as string[]).map(tv).join(", ");
  if (f.type === "datetime") return String(v).replace("T", " ");
  if (f.type === "ref") return refTitle(f.ref!, v);
  if (f.type === "number") return Number(v).toLocaleString("vi-VN");
  return tv(String(v)); // lựa chọn và dữ liệu tạo sẵn (tên biện pháp kiểm soát) có bản dịch
}

// Nhãn trạng thái từ các trường tự tính (_computed) của backend.
export function Badges({ c }: { c: Record<string, any> }) {
  const out: JSX.Element[] = [];
  if (c.overdue) out.push(<span key="o" className="badge danger">{t("Quá hạn")}</span>);
  if (typeof c.hours_left === "number" && !c.overdue)
    out.push(
      <span key="h" className={c.hours_left < 24 ? "badge danger" : "badge warn"}>
        {t("Còn {n} giờ", { n: c.hours_left })}
      </span>,
    );
  if (c.residual_level || c.inherent_level) {
    const lvl = c.residual_level || c.inherent_level;
    out.push(
      <span key="r" className={`badge ${lvl === "Cao" ? "danger" : lvl === "Trung bình" ? "warn" : "ok"}`}>
        {t("Rủi ro {l}", { l: t(lvl).toLowerCase() })}
      </span>,
    );
  }
  if (c.training_overdue) out.push(<span key="t" className="badge warn">{t("Cần đào tạo")}</span>);
  if (c.active === true) out.push(<span key="a" className="badge ok">{t("Hiệu lực")}</span>);
  if (c.active === false) out.push(<span key="a" className="badge muted">{t("Đã rút")}</span>);
  (c.flags || []).forEach((f: string) =>
    out.push(
      <span key={f} className="badge warn">
        {t(f)}
      </span>,
    ),
  );
  return <>{out}</>;
}

export function ResourcePage({ tenant, meta, resource, canEdit, openId, onOpen }: Props) {
  const [rows, setRows] = useState<Rec[]>([]);
  const [refRows, setRefRows] = useState<Record<string, Rec[]>>({});
  const [q, setQ] = useState("");
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const reload = () => {
    setLoading(true);
    api
      .list(tenant, resource.kind)
      .then(setRows)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    setCreating(false);
    setQ("");
    setError("");
    reload();
    const kinds = [...new Set(resource.fields.filter((f) => f.type === "ref").map((f) => f.ref!))];
    Promise.all(kinds.map((k) => api.list(tenant, k).then((r) => [k, r] as const))).then((p) =>
      setRefRows(Object.fromEntries(p)),
    );
  }, [tenant, resource.kind]);

  const refTitle = (kind: string, id: number) => {
    const res = meta.resources.find((r) => r.kind === kind);
    const row = (refRows[kind] || []).find((r) => r.id === id);
    return (row && res && row[res.title_field]) || `#${id}`;
  };

  const cols = resource.fields.filter((f) => f.list);
  const filtered = useMemo(() => {
    const s = q.trim().toLowerCase();
    if (!s) return rows;
    return rows.filter((r) => JSON.stringify(r).toLowerCase().includes(s));
  }, [rows, q]);

  const current = openId ? rows.find((r) => r.id === openId) || null : null;

  async function del(r: Rec) {
    if (!confirm(t('Xóa "{x}"? Thao tác được ghi vào nhật ký.', { x: r[resource.title_field] || r.id }))) return;
    try {
      await api.remove(tenant, resource.kind, r.id);
      stamp(t("Đã xóa"));
      onOpen(null);
      reload();
    } catch (e: any) {
      setError(e.message);
    }
  }

  async function download(path: string, name: string) {
    try {
      await api.download(tenant, path, name);
    } catch (e: any) {
      setError(e.message);
    }
  }

  if (resource.singleton) {
    const rec = rows[0] || null;
    return (
      <section>
        <header className="page-head">
          <div>
            <h1>{t(resource.label)}</h1>
            <p className="sub">{t("Thông tin dùng để điền tự động vào các biểu mẫu Nghị định 356/2025/NĐ-CP")}</p>
          </div>
        </header>
        {error && <p className="error">{error}</p>}
        {!loading && (
          <div className="card">
            <RecordForm
              tenant={tenant}
              resource={resource}
              resources={meta.resources}
              record={rec}
              readOnly={!canEdit}
              onSaved={() => reload()}
            />
          </div>
        )}
      </section>
    );
  }

  return (
    <section>
      <header className="page-head">
        <div>
          <h1>{t(resource.label)}</h1>
          <p className="sub">
            {t("Trụ cột {p} · {n} bản ghi", { p: t(resource.pillar), n: rows.length })}
          </p>
        </div>
        <div className="head-actions">
          {resource.kind === "ropa" && (
            <button onClick={() => download("ropa.xlsx", "RoPA.xlsx")}>{t("Xuất sổ RoPA (Excel)")}</button>
          )}
          {canEdit && (
            <button
              className="primary"
              onClick={() => {
                onOpen(null);
                setCreating(true);
              }}
            >
              {t("Thêm mới")}
            </button>
          )}
        </div>
      </header>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      {(creating || current) && (
        <div className="card">
          <div className="card-head">
            <h2>{current ? `${t(canEdit ? "Sửa" : "Xem")}: ${current[resource.title_field] || "#" + current.id}` : t("Thêm mới")}</h2>
            {current && (
              <div className="head-actions">
                {resource.exports.filter((f) => !["01a", "09"].includes(f) || current.cross_border).map((f) => (
                  <button key={f} onClick={() => download(`${f}/${current.id}`, `Mau so ${f}.docx`)} title={meta.forms[f]}>
                    {t("Xuất Mẫu {f} (.docx)", { f })}
                  </button>
                ))}
                {canEdit && (
                  <button className="danger" onClick={() => del(current)}>
                    {t("Xóa")}
                  </button>
                )}
              </div>
            )}
          </div>
          {current && (
            <p className="badges">
              <Badges c={current._computed} />
              {current._computed.due_at && <span className="muted"> {t("Hạn: {d}", { d: current._computed.due_at.replace("T", " ") })}</span>}
              {current._computed.training_due && <span className="muted"> {t("Hạn đào tạo lại: {d}", { d: current._computed.training_due })}</span>}
            </p>
          )}
          <RecordForm
            tenant={tenant}
            resource={resource}
            resources={meta.resources}
            record={current}
            readOnly={!canEdit}
            onSaved={(r) => {
              setCreating(false);
              onOpen(r.id);
              reload();
            }}
            onCancel={() => {
              setCreating(false);
              onOpen(null);
            }}
          />
        </div>
      )}

      <div className="card">
        <input
          className="search"
          placeholder={t("Tìm")}
          value={q}
          onChange={(e) => setQ(e.target.value)}
          aria-label={t("Tìm kiếm")}
        />
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                {cols.map((f) => (
                  <th key={f.name}>{t(f.label)}</th>
                ))}
                <th>{t("Cảnh báo")}</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((r) => (
                <tr key={r.id} className={r.id === openId ? "sel" : ""} onClick={() => (setCreating(false), onOpen(r.id))}>
                  {cols.map((f) => (
                    <td key={f.name}>{show(f, r[f.name], refTitle)}</td>
                  ))}
                  <td>
                    <Badges c={r._computed} />
                  </td>
                </tr>
              ))}
              {!loading && filtered.length === 0 && (
                <tr>
                  <td colSpan={cols.length + 1} className="empty">
                    {t(canEdit ? "Chưa có bản ghi, bấm “Thêm mới” để bắt đầu" : "Chưa có bản ghi")}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}
