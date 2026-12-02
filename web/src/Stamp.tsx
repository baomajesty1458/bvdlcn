import { useEffect, useState } from "react";

// Con dấu son hiện ở góc khi lưu thành công: stamp("Đã lưu") từ bất kỳ đâu.
export const stamp = (text: string) => window.dispatchEvent(new CustomEvent("dpms:stamp", { detail: text }));

const ANGLES = [0, 45, 90, 135, 180, 225, 270, 315];

export function StampLayer() {
  const [s, setS] = useState<{ text: string; key: number } | null>(null);
  useEffect(() => {
    let timer = 0;
    const on = (e: Event) => {
      setS({ text: (e as CustomEvent).detail, key: Date.now() });
      clearTimeout(timer);
      timer = window.setTimeout(() => setS(null), 2000);
    };
    window.addEventListener("dpms:stamp", on);
    return () => window.removeEventListener("dpms:stamp", on);
  }, []);
  const now = new Date();
  return (
    <div className="stamp-layer" role="status" aria-live="polite">
      {s && (
        <div key={s.key} className="stamp">
          <span className="stamp-ring" />
          <span className="stamp-lines">
            {ANGLES.map((a) => (
              <i key={a} style={{ ["--a" as any]: `${a}deg` }} />
            ))}
          </span>
          <span>
            {s.text}
            <small>
              {String(now.getDate()).padStart(2, "0")}.{String(now.getMonth() + 1).padStart(2, "0")}.{now.getFullYear()}
            </small>
          </span>
        </div>
      )}
    </div>
  );
}
