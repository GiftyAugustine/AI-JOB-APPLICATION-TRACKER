/**
 * All communication with the backend goes through this one file.
 *
 * Why one place? The login token, JSON handling and error handling are
 * written ONCE here, instead of repeated in every page. Pages just call
 * e.g. `await getApplications()` and get typed data back.
 */
import type {
  Application,
  ApplicationInput,
  ApplicationStats,
  ApplicationStatus,
  ApplicationUpdate,
  PostingAnalysis,
  User,
} from "./types";

// Where the backend is:
// - locally: "/api", forwarded to FastAPI by the Vite proxy (vite.config.ts)
// - deployed: the backend's public URL, e.g. https://job-tracker-api.onrender.com
//   set as VITE_API_URL when building. Vite replaces import.meta.env.VITE_API_URL
//   with the actual text at BUILD time, so it must be set before `npm run build`.
const BASE_URL = import.meta.env.VITE_API_URL ?? "/api";
const TOKEN_KEY = "token";

// ---------- token storage ----------
// localStorage keeps the token after a page reload. Trade-off: JavaScript on
// the page can read it, so an XSS bug could steal it. The safer alternative
// is an httpOnly cookie, which needs more backend work; fine to mention as a
// next step in an interview.
export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (token: string) => localStorage.setItem(TOKEN_KEY, token);
export const clearToken = () => localStorage.removeItem(TOKEN_KEY);

// Called when the backend says 401 (token expired). auth.tsx sets this to "log out".
let onUnauthorized: (() => void) | null = null;
export function setUnauthorizedHandler(handler: () => void) {
  onUnauthorized = handler;
}

/** An error that also carries the HTTP status code (401, 404, 502 ...). */
export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

/** Turn FastAPI's error "detail" into readable text.
 *  It's a string for our own HTTPExceptions, or a list for 422 validation errors. */
function formatDetail(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((d: { loc?: unknown[]; msg?: string }) => {
        const field = d.loc ? d.loc[d.loc.length - 1] : "";
        return field ? `${String(field)}: ${d.msg}` : String(d.msg);
      })
      .join("; ");
  }
  return "Something went wrong";
}

/**
 * The core function. <T> is a "generic": the caller says what type the
 * response has, e.g. request<User>("/auth/me") returns a Promise<User>.
 */
async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  // JSON bodies need this header; the login form (URLSearchParams) sets its own.
  if (typeof options.body === "string") headers.set("Content-Type", "application/json");

  const response = await fetch(BASE_URL + path, { ...options, headers });

  if (!response.ok) {
    if (response.status === 401 && token) onUnauthorized?.(); // ?.() = call only if set
    let message = response.statusText;
    try {
      message = formatDetail((await response.json()).detail);
    } catch {
      // body wasn't JSON; keep the status text
    }
    throw new ApiError(response.status, message);
  }

  if (response.status === 204) return undefined as T; // DELETE: no body
  return (await response.json()) as T;
}

/** For pages: get a readable message from any caught error. */
export function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong";
}

// ---------- auth ----------
export async function login(email: string, password: string): Promise<string> {
  // OAuth2 login expects FORM fields, not JSON (see backend routers/auth.py)
  const body = new URLSearchParams({ username: email, password });
  const data = await request<{ access_token: string }>("/auth/login", { method: "POST", body });
  return data.access_token;
}

export const register = (email: string, password: string) =>
  request<User>("/auth/register", { method: "POST", body: JSON.stringify({ email, password }) });

export const getMe = () => request<User>("/auth/me");

// ---------- applications ----------
export const getApplications = (status?: ApplicationStatus) =>
  request<Application[]>(status ? `/applications?status=${status}` : "/applications");

export const getStats = () => request<ApplicationStats>("/applications/stats");

export const createApplication = (data: ApplicationInput) =>
  request<Application>("/applications", { method: "POST", body: JSON.stringify(data) });

export const updateApplication = (id: number, changes: ApplicationUpdate) =>
  request<Application>(`/applications/${id}`, { method: "PATCH", body: JSON.stringify(changes) });

export const deleteApplication = (id: number) =>
  request<void>(`/applications/${id}`, { method: "DELETE" });

// ---------- skills ----------
export const getSkills = async () => (await request<{ skills: string[] }>("/profile/skills")).skills;

export const saveSkills = async (skills: string[]) =>
  (await request<{ skills: string[] }>("/profile/skills", {
    method: "PUT",
    body: JSON.stringify({ skills }),
  })).skills;

// ---------- AI analysis ----------
export const analyzePosting = (text: string) =>
  request<PostingAnalysis>("/postings/analyze", { method: "POST", body: JSON.stringify({ text }) });
