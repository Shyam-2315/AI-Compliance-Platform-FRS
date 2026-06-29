import axios, { AxiosError } from "axios";

export const TOKEN_KEY = "access_token";

const baseURL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8001/api";

export const api = axios.create({
  baseURL,
});
const PUBLIC_SESSION_ROUTES = [
  "/",
  "/login",
  "/signup",
  "/create-organization",
  "/forgot-password",
  "/reset-password",
  "/mfa",
  "/first-time-password",
];

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string) {
  window.localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  window.localStorage.removeItem(TOKEN_KEY);
}

export function getApiErrorMessage(error: unknown, fallback = "Request failed") {
  if (axios.isAxiosError(error)) {
    if (!error.response) {
      return "Network/CORS/API connection error. Confirm the backend is running at http://localhost:8001 and CORS allows the frontend origin.";
    }
    const data = error.response?.data as { detail?: unknown; message?: unknown } | string | undefined;
    if (typeof data === "string") return data;
    if (typeof data?.detail === "string") return data.detail;
    if (Array.isArray(data?.detail)) {
      return data.detail
        .map((item) => {
          if (item && typeof item === "object" && "msg" in item) return String(item.msg);
          return String(item);
        })
        .join(", ");
    }
    if (typeof data?.message === "string") return data.message;
    if (error.response?.status) return `${fallback} (${error.response.status})`;
  }
  if (error instanceof Error) return error.message;
  return fallback;
}

api.interceptors.request.use((config) => {
  const token = getToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      clearToken();
      if (typeof window !== "undefined") {
        const isPublicRoute = PUBLIC_SESSION_ROUTES.some((route) =>
          route === "/"
            ? window.location.pathname === route
            : window.location.pathname.startsWith(route),
        );
        if (!isPublicRoute) {
          window.location.href = "/login";
        }
      }
    }
    return Promise.reject(error);
  },
);
