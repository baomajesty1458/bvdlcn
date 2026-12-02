import { useEffect, useState } from "react";
import { api, Meta } from "./api";
import { Icon, IconName } from "./Icon";
import { KIND_ICON } from "./Shell";
import { t } from "./i18n";

interface Props {
  tenant: string;
  meta: Meta;
  go: (kind: string, id?: number | null) => void;
}

const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

// Số tăng dần từ 0 khi mở trang.
function useCount(target: number, ms = 800) {
  const [v, setV] = useState(target);
  useEffect(() => {
    if (still() || target === 0) return setV(target);
    let raf = 0;
    const t0 = performance.now();
    const tick = (now: number) => {
      const k = Math.min(1, (now - t0) / ms);
      setV(Math.round(target * (1 - Math.pow(1 - k, 3))));
      if (k < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target]);
  return v;
}

function Kpi({ icon, tone, label, value, sub, alert, onClick, i }: {
  icon: IconName; tone: string; label: string; value: number; sub: string; alert?: boolean; onClick: () => void; i: number;
}) {
  const v = useCount(value);
  return (
    <button className="card kpi rise" style={{ animationDelay: `${i * 60}ms` }} onClick={onClick}>
      <span className={`tile big ${tone}`}>
        <Icon name={icon} size={20} />
      </span>
      <span className="kpi-body">
        <span className="kpi-label">{label}</span>
        <span className={alert && value > 0 ? "kpi-value hot" : "kpi-value"}>{v}</span>
        <span className="kpi-sub">{sub}</span>
      </span>
    </button>
  );
}

// Cột: sự đồng ý; đường: yêu cầu chủ thể và sự cố.
function Trend({ rows }: { rows: { month: string; consent: number; dsr: number; incident: number }[] }) {
  const [hover, setHover] = useState<number | null>(null);
  const W = 640, H = 240, L = 32, B = 28, T = 12;
  const max = Math.max(4, ...rows.flatMap((r) => [r.consent, r.dsr, r.incident]));
  const step = (W - L) / rows.length;
  const y = (v: number) => T + (H - T - B) * (1 - v / max);
  const x = (i: number) => L + step * i + step / 2;
  const line = (k: "dsr" | "incident") => rows.map((r, i) => `${i ? "L" : "M"}${x(i)},${y(r[k])}`).join(" ");
  const ticks = [...new Set([0, 0.25, 0.5, 0.75, 1].map((f) => Math.round(max * f)))];
  const m = (r: { month: string }) => Number(r.month.slice(5));
  return (
    <div className="trend">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={t("Diễn biến 6 tháng")} onMouseLeave={() => setHover(null)}>
        {ticks.map((tk) => (
          <g key={tk}>
            <line x1={L} x2={W} y1={y(tk)} y2={y(tk)} className="grid" />
            <text x={L - 8} y={y(tk) + 4} className="axis" textAnchor="end">
              {tk}
            </text>
          </g>
        ))}
        {rows.map((r, i) => (
          <g key={r.month} onMouseEnter={() => setHover(i)}>
            <rect x={x(i) - step / 2} y={T} width={step} height={H - T - B} className={hover === i ? "col on" : "col"} />
            <rect x={x(i) - 14} y={y(r.consent)} width={28} height={Math.max(0, H - B - y(r.consent))} rx={6} className="bar" style={{ animationDelay: `${i * 70}ms` }} />
            <text x={x(i)} y={H - 8} className="axis" textAnchor="middle">
              {t("T{m}", { m: m(r) })}
            </text>
          </g>
        ))}
        <path d={line("dsr")} className="ln ln-blue" pathLength={1} />
        <path d={line("incident")} className="ln ln-red" pathLength={1} />
        {rows.map((r, i) => (
          <g key={i} className="pts" style={{ animationDelay: `${700 + i * 60}ms` }}>
            <circle cx={x(i)} cy={y(r.dsr)} r={hover === i ? 5 : 3.5} className="pt pt-blue" />
            <circle cx={x(i)} cy={y(r.incident)} r={hover === i ? 5 : 3.5} className="pt pt-red" />
          </g>
        ))}
      </svg>
      {hover !== null && (
        <div className="tip" style={{ left: `${(x(hover) / W) * 100}%` }}>
          <strong>{t("Tháng {m}/{y}", { m: m(rows[hover]), y: rows[hover].month.slice(0, 4) })}</strong>
          <span><i className="sw sw-accent" /> {t("Sự đồng ý")}: {rows[hover].consent}</span>
          <span><i className="sw sw-blue" /> {t("Yêu cầu chủ thể")}: {rows[hover].dsr}</span>
          <span><i className="sw sw-red" /> {t("Sự cố")}: {rows[hover].incident}</span>
        </div>
      )}
    </div>
  );
}

// Đồng hồ nửa vòng gồm các vạch, vạch sáng lần lượt tới mức tuân thủ.
function Gauge({ value }: { value: number }) {
  const v = useCount(value, 1000);
  const N = 36, R = 92, cx = 110, cy = 108;
  const on = Math.round((value / 100) * N);
  return (
    <div className="gauge">
      <svg viewBox="0 0 220 124" role="img" aria-label={`${t("Mức tuân thủ")} ${value}%`}>
        {Array.from({ length: N }, (_, i) => {
          const a = Math.PI * (1 - i / (N - 1));
          return (
            <line
              key={i}
              x1={cx + (R - 18) * Math.cos(a)}
              y1={cy - (R - 18) * Math.sin(a)}
              x2={cx + R * Math.cos(a)}
              y2={cy - R * Math.sin(a)}
              className={i < on ? "tick on" : "tick"}
              style={{ animationDelay: `${i * 22}ms` }}
            />
          );
        })}
      </svg>
      <div className="gauge-num">
        <strong>{v}%</strong>
        <span>{t("Mức tuân thủ chung")}</span>
      </div>
    </div>
  );
}

function Skeleton() {
  return (
    <div className="dash" aria-busy>
      <div className="dash-a">
        <div className="kpis">{[0, 1, 2, 3].map((i) => <div key={i} className="card skel" style={{ height: 112 }} />)}</div>
        <div className="card skel" style={{ height: 320 }} />
      </div>
      <div className="dash-b">{[0, 1, 2].map((i) => <div key={i} className="card skel" style={{ height: 260 }} />)}</div>
    </div>
  );
}

export function Dashboard({ tenant, meta, go }: Props) {
  const [d, setD] = useState<any>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setD(null);
    api.dashboard(tenant).then(setD).catch((e) => setError(e.message));
  }, [tenant]);

  if (error) return <p className="error">{error}</p>;

  const head = (
    <header className="page-head">
      <div>
        <h1>{tenant}</h1>
        <p className="sub">{t("Tổng quan tuân thủ Nghị định 356/2025/NĐ-CP")}</p>
      </div>
    </header>
  );
  if (!d)
    return (
      <section>
        {head}
        <Skeleton />
      </section>
    );

  const levels = Object.entries(d.ropa_by_level as Record<string, number>).sort();
  const maxLevel = Math.max(1, ...levels.map(([, v]) => v));
  const kpis: [IconName, string, string, number, string, string, boolean?][] = [
    ["ropa", "t-accent", t("Hoạt động xử lý"), d.counts.ropa, t("{n} hồ sơ DPIA", { n: d.counts.dpia }), "ropa"],
    ["incident", "t-red", t("Sự cố đang mở"), d.open_incidents, t("Thông báo trong 72 giờ"), "incident", true],
    ["dsr", "t-blue", t("Yêu cầu chủ thể đang mở"), d.open_dsr, t("Trả lời trong 72 giờ"), "dsr", true],
    ["consent", "t-green", t("Đồng ý còn hiệu lực"), d.active_consents, t("{n} nhân sự cần đào tạo", { n: d.untrained }), "consent"],
  ];

  return (
    <section>
      {head}
      <div className="dash">
        <div className="dash-a">
          <div className="kpis">
            {kpis.map(([icon, tone, label, value, sub, kind, alert], i) => (
              <Kpi key={kind} i={i} icon={icon} tone={tone} label={label} value={value} sub={sub} alert={alert} onClick={() => go(kind)} />
            ))}
          </div>
          <div className="card rise" style={{ animationDelay: "120ms" }}>
            <div className="card-head">
              <h2>{t("Diễn biến 6 tháng")}</h2>
              <div className="legend">
                <span><i className="sw sw-accent" /> {t("Sự đồng ý")}</span>
                <span><i className="sw sw-blue" /> {t("Yêu cầu chủ thể")}</span>
                <span><i className="sw sw-red" /> {t("Sự cố")}</span>
              </div>
            </div>
            <Trend rows={d.monthly} />
          </div>
        </div>

        <div className="dash-b">
          <div className="card rise" style={{ animationDelay: "180ms" }}>
            <div className="card-head">
              <h2>{t("Mức tuân thủ")}</h2>
              {!d.has_dpo && <span className="badge danger">{t("Chưa chỉ định DPO")}</span>}
            </div>
            <Gauge value={d.score} />
            <p className="small muted center">{t("Biện pháp đang triển khai tính một nửa")}</p>
          </div>
          <div className="card rise" style={{ animationDelay: "240ms" }}>
            <div className="card-head">
              <h2>{t("Theo trụ cột")}</h2>
              <button className="link small" onClick={() => go("control")}>
                {t("Cập nhật")}
              </button>
            </div>
            <div className="pillars">
              {meta.pillars.map((p, n) => {
                const v = d.pillars[p];
                const pct = (k: number) => (v.total ? (100 * k) / v.total : 0);
                return (
                  <div key={p}>
                    <div className="pillar-head">
                      <span>{t(p)}</span>
                      <span className="num">{v.score}%</span>
                    </div>
                    <div className="stack">
                      <i className="s-done" style={{ width: `${pct(v.done)}%`, animationDelay: `${300 + n * 90}ms` }} />
                      <i className="s-part" style={{ width: `${pct(v.in_progress)}%`, animationDelay: `${380 + n * 90}ms` }} />
                    </div>
                  </div>
                );
              })}
              <div className="legend">
                <span><i className="sw sw-green" /> {t("Đã triển khai")}</span>
                <span><i className="sw sw-amber" /> {t("Đang triển khai")}</span>
              </div>
            </div>
          </div>
          <div className="card rise" style={{ animationDelay: "300ms" }}>
            <h2>{t("Hoạt động theo mức dữ liệu")}</h2>
            {levels.length === 0 ? (
              <p className="muted">{t("Chưa có hoạt động xử lý")}</p>
            ) : (
              <ul className="levels">
                {levels.map(([k, v], i) => (
                  <li key={k}>
                    <span>{t(k)}</span>
                    <div className="track">
                      <div style={{ width: `${(100 * v) / maxLevel}%`, animationDelay: `${400 + i * 80}ms` }} />
                    </div>
                    <span className="num">{v}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>

        <div className="card rise" style={{ animationDelay: "360ms" }}>
          <div className="card-head">
            <h2>{t("Việc cần xử lý")}</h2>
            <span className="count-pill">{d.attention.length}</span>
          </div>
          {d.attention.length === 0 && <p className="muted">{t("Không có việc quá hạn")}</p>}
          <ul className="tasks">
            {d.attention.slice(0, 30).map((a: any, i: number) => (
              <li key={i}>
                <button onClick={() => go(a.kind, a.id)}>
                  <span className={a.severity === "danger" ? "tile t-red" : "tile t-amber"}>
                    <Icon name={KIND_ICON[a.kind]} size={16} />
                  </span>
                  <span className="task-text">
                    <strong>{t(a.title)}</strong>
                    <small>{t(a.why)}</small>
                  </span>
                  <span className="task-kind">{t(a.kind_label)}</span>
                  <Icon name="arrow" size={16} />
                </button>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
