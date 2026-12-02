import axios from "axios";

export function resolveApiBase(override?: string): string {
  const raw = (override ?? import.meta.env.VITE_API_BASE_URL ?? "").trim();
  if (!raw) return "/api/v1";
  if (raw.startsWith("http://") || raw.startsWith("https://")) {
    return raw.endsWith("/api/v1") ? raw : `${raw.replace(/\/+$/, "")}/api/v1`;
  }
  const hostWithoutPort = raw.replace(/\/+$/, "").split(":")[0];
  const resolvedHost =
    hostWithoutPort.includes(".") || hostWithoutPort === "localhost"
      ? hostWithoutPort
      : `${hostWithoutPort}.onrender.com`;
  return `https://${resolvedHost}/api/v1`;
}

export const API_BASE = resolveApiBase();

export const api = axios.create({
  baseURL: API_BASE,
  timeout: 90000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("copilot_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (resp) => resp,
  (err) => {
    if (err.response?.status === 401 && !err.config?.url?.includes("/auth/login")) {
      localStorage.removeItem("copilot_token");
    }
    return Promise.reject(err);
  }
);

export function getApiError(err: unknown, fallback = "Something went wrong"): string {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg;
  }
  if (err instanceof Error) return err.message;
  return fallback;
}

export async function downloadProtectedFile(url: string, filename: string): Promise<void> {
  const resp = await api.get(url, { responseType: "blob" });
  const blobUrl = window.URL.createObjectURL(new Blob([resp.data]));
  const link = document.createElement("a");
  link.href = blobUrl;
  link.setAttribute("download", filename);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(blobUrl);
}
