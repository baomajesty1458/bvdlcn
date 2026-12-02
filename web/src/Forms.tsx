import { useState } from "react";
import { t } from "./i18n";
import { api, Meta } from "./api";
import { Icon } from "./Icon";
import { KIND_ICON } from "./Shell";

// Danh mục hồ sơ và biểu mẫu theo Phụ lục Nghị định 356/2025/NĐ-CP.
export function Forms({ meta, go }: { meta: Meta; go: (page: string) => void }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  const label = (kind: string) => meta.resources.find((r) => r.kind === kind)?.label || kind;
  async function blank(code: string) {
    setBusy(code);
    setError("");
    try {
      await api.save(`/api/forms/${code}/blank`, `Mau so ${code}.docx`);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setBusy("");
    }
  }
  return (
    <section>
      <header className="page-head">
        <div>
          <h1>{t("Danh mục hồ sơ và biểu mẫu")}</h1>
          <p className="sub">{t("Phụ lục Nghị định 356/2025/NĐ-CP · {n} mẫu", { n: Object.keys(meta.forms).length })}</p>
        </div>
      </header>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <div className="card forms">
        {/* sort: JS đưa khóa dạng số nguyên ("10") lên trước các khóa khác */}
        {Object.entries(meta.forms)
          .sort(([a], [b]) => a.localeCompare(b))
          .map(([code, title], i) => {
          const kind = meta.exporters[code];
          return (
            <div key={code} className="form-row rise" style={{ animationDelay: `${i * 30}ms` }}>
              <span className={kind ? "form-code auto" : "form-code"}>{code}</span>
              <div className="form-text">
                <strong>{t("Mẫu số {c}", { c: code })}</strong>
                <span>{t(title)}</span>
                {kind && (
                  <small>
                    <Icon name={KIND_ICON[kind]} size={14} /> {t("Điền tự động từ {m}", { m: t(label(kind)) })}
                  </small>
                )}
              </div>
              <div className="form-actions">
                {kind && (
                  <button className="primary" onClick={() => go(kind)}>
                    {t("Chọn hồ sơ để điền")}
                  </button>
                )}
                <button onClick={() => blank(code)} disabled={busy === code}>
                  {t(busy === code ? "Đang tải" : "Tải mẫu trống")}
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
