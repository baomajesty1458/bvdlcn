import { useEffect, useState } from "react";
import { t, tv } from "./i18n";
import { api, Field, Rec, Resource } from "./api";
import { stamp } from "./Stamp";

interface Props {
  tenant: string;
  resource: Resource;
  resources: Resource[];
  record: Rec | null; // null = tạo mới
  readOnly?: boolean; // viewer: chỉ xem, không có nút Lưu
  onSaved: (r: Rec) => void;
  onCancel?: () => void;
}

// Form dựng từ danh sách trường của resource (xem src/bvdlcn/schema.py).
export function RecordForm({ tenant, resource, resources, record, readOnly, onSaved, onCancel }: Props) {
  const [data, setData] = useState<Record<string, any>>({});
  const [refs, setRefs] = useState<Record<string, Rec[]>>({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setData(record ? { ...record } : {});
    setError("");
  }, [record, resource.kind]);

  useEffect(() => {
    const kinds = [...new Set(resource.fields.filter((f) => f.type === "ref").map((f) => f.ref!))];
    Promise.all(kinds.map((k) => api.list(tenant, k).then((rows) => [k, rows] as const)))
      .then((pairs) => setRefs(Object.fromEntries(pairs)))
      .catch((e) => setError(e.message));
  }, [tenant, resource.kind]);

  const set = (name: string, v: any) => setData((d) => ({ ...d, [name]: v }));

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const body = Object.fromEntries(resource.fields.map((f) => [f.name, data[f.name] ?? null]));
      const saved = record
        ? await api.update(tenant, resource.kind, record.id, body)
        : await api.create(tenant, resource.kind, body);
      stamp(t(record ? "Đã lưu" : "Đã vào sổ"));
      onSaved(saved);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const titleOf = (kind: string, r: Rec) => {
    const res = resources.find((x) => x.kind === kind);
    return (res && r[res.title_field]) || `#${r.id}`;
  };

  function input(f: Field) {
    const v = data[f.name];
    const id = `f-${f.name}`;
    switch (f.type) {
      case "textarea":
        return <textarea id={id} rows={3} value={v ?? ""} onChange={(e) => set(f.name, e.target.value)} />;
      case "number":
        return <input id={id} type="number" value={v ?? ""} onChange={(e) => set(f.name, e.target.value)} />;
      case "date":
        return <input id={id} type="date" value={(v ?? "").slice(0, 10)} onChange={(e) => set(f.name, e.target.value)} />;
      case "datetime":
        return (
          <input id={id} type="datetime-local" value={(v ?? "").slice(0, 16)} onChange={(e) => set(f.name, e.target.value)} />
        );
      case "bool":
        return (
          <label className="check">
            <input id={id} type="checkbox" checked={!!v} onChange={(e) => set(f.name, e.target.checked)} /> {t("Có")}
          </label>
        );
      case "select":
        return (
          <select id={id} value={v ?? ""} onChange={(e) => set(f.name, e.target.value)}>
            <option value="">{t("Chọn")}</option>
            {f.options.map((o) => (
              <option key={o} value={o}>
                {tv(o)}
              </option>
            ))}
          </select>
        );
      case "multiselect": {
        const cur: string[] = Array.isArray(v) ? v : [];
        return (
          <div className="chips" role="group" aria-labelledby={`l-${f.name}`}>
            {f.options.map((o) => (
              <label key={o} className={cur.includes(o) ? "chip on" : "chip"}>
                <input
                  type="checkbox"
                  checked={cur.includes(o)}
                  onChange={() => set(f.name, cur.includes(o) ? cur.filter((x) => x !== o) : [...cur, o])}
                />
                {tv(o)}
              </label>
            ))}
          </div>
        );
      }
      case "ref":
        return (
          <select id={id} value={v ?? ""} onChange={(e) => set(f.name, e.target.value ? Number(e.target.value) : null)}>
            <option value="">{t("Chọn")}</option>
            {(refs[f.ref!] || []).map((r) => (
              <option key={r.id} value={r.id}>
                {titleOf(f.ref!, r)}
              </option>
            ))}
          </select>
        );
      default:
        return <input id={id} value={v ?? ""} onChange={(e) => set(f.name, e.target.value)} />;
    }
  }

  return (
    <form className="record-form" onSubmit={submit}>
      <fieldset disabled={readOnly} style={{ border: 0, padding: 0, margin: 0, minWidth: 0 }}>
      <div className="grid">
        {resource.fields.map((f) => (
          <div key={f.name} className={f.type === "textarea" || f.type === "multiselect" ? "fld wide" : "fld"}>
            <label id={`l-${f.name}`} htmlFor={`f-${f.name}`}>
              {t(f.label)}
              {f.required && <span className="req"> *</span>}
            </label>
            {input(f)}
            {f.help && <small>{t(f.help)}</small>}
          </div>
        ))}
      </div>
      </fieldset>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <div className="actions">
        {!readOnly && (
          <button type="submit" className="primary" disabled={busy}>
            {t(busy ? "Đang lưu" : "Lưu")}
          </button>
        )}
        {onCancel && (
          <button type="button" onClick={onCancel}>
            {t(readOnly ? "Đóng" : "Hủy")}
          </button>
        )}
      </div>
    </form>
  );
}
