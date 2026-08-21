const BASE_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
const TOKEN_KEY = "rdip_token";

export const getToken = () => localStorage.getItem(TOKEN_KEY);

export const setToken = (token: string | null) => {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
};

export async function apiFetch(path: string, init: RequestInit = {}) {
  const token = getToken();
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (!(init.body instanceof FormData) && init.body)
    headers.set("Content-Type", "application/json");

  const res = await fetch(`${BASE_URL}${path}`, { ...init, headers });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error(detail.detail ?? `Request failed: ${res.status}`);
  }
  const contentType = res.headers.get("content-type") ?? "";
  return contentType.includes("application/json") ? res.json() : res;
}

export const apiGet = (path: string) => apiFetch(path);

export const apiPost = (path: string, body: unknown) =>
  apiFetch(path, { method: "POST", body: JSON.stringify(body) });

export const apiPatch = (path: string, body: unknown) =>
  apiFetch(path, { method: "PATCH", body: JSON.stringify(body) });

export const apiUpload = (path: string, form: FormData) =>
  apiFetch(path, { method: "POST", body: form });

export async function login(email: string, password: string): Promise<string> {
  const form = new URLSearchParams({ username: email, password });
  const res = await fetch(`${BASE_URL}/auth/token`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: form,
  });
  if (!res.ok) throw new Error("Incorrect email or password");
  const { access_token } = await res.json();
  return access_token;
}

async function downloadBlob(path: string, filename: string) {
  const token = getToken();
  const headers = new Headers();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(`${BASE_URL}${path}`, { headers });
  if (!res.ok) throw new Error("Download failed");
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export async function downloadReport(params: Record<string, string>, filename: string) {
  const query = new URLSearchParams(params);
  await downloadBlob(`/reports/export?${query.toString()}`, filename);
}

export const downloadSubmission = (id: number, filename: string) =>
  downloadBlob(`/submissions/${id}/download`, filename);

export const downloadDocument = (id: number, filename: string) =>
  downloadBlob(`/documents/${id}/download`, filename);
