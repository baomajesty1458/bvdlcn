import { t } from "./i18n";
// Gọi REST API (src/bvdlcn/api.py). Phiên đăng nhập nằm trong cookie HttpOnly, trình duyệt tự gửi kèm.
export type FieldType = "text" | "textarea" | "number" | "date" | "datetime" | "bool" | "select" | "multiselect" | "ref";

export interface Field {
  name: string;
  label: string;
  type: FieldType;
  required: boolean;
  options: string[];
  ref: string | null;
  help: string;
  list: boolean;
}

export interface Resource {
  kind: string;
  label: string;
  pillar: string;
  title_field: string;
  singleton: boolean;
  exports: string[];
  fields: Field[];
}

export interface Meta {
  pillars: string[];
  resources: Resource[];
  forms: Record<string, string>;
  exporters: Record<string, string>; // mẫu -> module điền tự động
}

export type Rec = Record<string, any> & { id: number; _computed: Record<string, any> };

export interface User {
  username: string;
  role: "admin" | "consultant" | "viewer";
  tenants: string[];
}

// Gọi khi API trả 401 (phiên hết hạn) để App quay về trang đăng nhập.
export let onUnauthorized = () => {};
export const setOnUnauthorized = (fn: () => void) => (onUnauthorized = fn);

function headers(json = false): HeadersInit {
  return json ? { "Content-Type": "application/json" } : {};
}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const r = await fetch(`/api${path}`, {
    method,
    headers: headers(body !== undefined),
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (r.status === 401 && !path.startsWith("/auth/login")) onUnauthorized();
  if (!r.ok) {
    let msg = `${r.status} ${r.statusText}`;
    try {
      const j = await r.json();
      msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch {
      /* không phải JSON */
    }
    throw new Error(t(msg)); // thông báo tiếng Việt từ backend được dịch khi chọn tiếng Anh
  }
  return r.status === 204 ? (undefined as T) : r.json();
}

const tp = (tenant: string) => `/t/${encodeURIComponent(tenant)}`;

export const api = {
  login: (username: string, password: string) => call<User>("POST", "/auth/login", { username, password }),
  logout: () => call<void>("POST", "/auth/logout"),
  me: () => call<User>("GET", "/auth/me"),
  users: () => call<User[]>("GET", "/users"),
  createUser: (body: object) => call<User>("POST", "/users", body),
  updateUser: (username: string, body: object) => call<User>("PUT", `/users/${encodeURIComponent(username)}`, body),
  deleteUser: (username: string) => call<void>("DELETE", `/users/${encodeURIComponent(username)}`),
  securityLog: () => call<any[]>("GET", "/security-log"),
  meta: () => call<Meta>("GET", "/meta"),
  tenants: () => call<string[]>("GET", "/tenants"),
  createTenant: (name: string) => call<{ name: string }>("POST", "/tenants", { name }),
  dashboard: (tenant: string) => call<any>("GET", `${tp(tenant)}/dashboard`),
  audit: (tenant: string) => call<any[]>("GET", `${tp(tenant)}/audit`),
  list: (tenant: string, kind: string) => call<Rec[]>("GET", `${tp(tenant)}/${kind}`),
  create: (tenant: string, kind: string, data: object) => call<Rec>("POST", `${tp(tenant)}/${kind}`, data),
  update: (tenant: string, kind: string, id: number, data: object) => call<Rec>("PUT", `${tp(tenant)}/${kind}/${id}`, data),
  remove: (tenant: string, kind: string, id: number) => call<void>("DELETE", `${tp(tenant)}/${kind}/${id}`),
  download: (tenant: string, path: string, fallbackName: string) => api.save(`/api${tp(tenant)}/export/${path}`, fallbackName),
  async save(url: string, fallbackName: string) {
    const r = await fetch(url);
    if (r.status === 401) onUnauthorized();
    if (!r.ok) throw new Error(t((await r.json().catch(() => ({}))).detail || r.statusText));
    const cd = r.headers.get("content-disposition") || "";
    const m = /filename\*=UTF-8''([^;]+)/.exec(cd);
    const a = document.createElement("a");
    a.href = URL.createObjectURL(await r.blob());
    a.download = m ? decodeURIComponent(m[1]) : fallbackName;
    a.click();
    URL.revokeObjectURL(a.href);
  },
};
