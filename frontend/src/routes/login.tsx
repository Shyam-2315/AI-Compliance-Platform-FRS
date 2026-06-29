import { createFileRoute, redirect, useNavigate } from "@tanstack/react-router";
import { useState, type FormEvent } from "react";
import { api, getApiErrorMessage, getToken, setToken } from "@/lib/api";
import { Shield, Activity } from "lucide-react";

export const Route = createFileRoute("/login")({
  head: () => ({ meta: [{ title: "Sign in — AI Compliance Platform" }] }),
  beforeLoad: () => {
    if (typeof window !== "undefined" && getToken()) {
      throw redirect({ to: "/dashboard" });
    }
  },
  component: LoginPage,
});

function LoginPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("admin@example.com");
  const [password, setPassword] = useState("Admin123!");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const { data } = await api.post<{
        access_token?: string | null;
        requires_mfa?: boolean;
        mfa_token?: string | null;
        debug_otp?: string | null;
        is_first_login?: boolean;
      }>("/auth/login", { email, password });
      if (data.requires_mfa && data.mfa_token) {
        window.sessionStorage.setItem("mfa_token", data.mfa_token);
        window.sessionStorage.setItem("mfa_first_login", data.is_first_login ? "true" : "false");
        if (data.debug_otp) window.sessionStorage.setItem("debug_otp", data.debug_otp);
        navigate({ to: "/mfa" });
        return;
      }
      if (!data?.access_token) throw new Error("No access token returned");
      setToken(data.access_token);
      navigate({ to: data.is_first_login ? "/first-time-password" : "/dashboard" });
    } catch (err) {
      setError(getApiErrorMessage(err, "Login failed"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-50 via-blue-50 to-teal-50 px-4">
      <div className="w-full max-w-md">
        <div className="flex items-center justify-center gap-2 mb-6">
          <div className="h-11 w-11 rounded-xl bg-gradient-to-br from-blue-600 to-teal-500 flex items-center justify-center shadow-lg shadow-blue-200">
            <Shield className="h-6 w-6 text-white" />
          </div>
          <div>
            <h1 className="text-lg font-semibold text-slate-900 leading-tight">AI Compliance Platform</h1>
            <p className="text-xs text-slate-500">Healthcare Audit & Documentation</p>
          </div>
        </div>

        <div className="bg-white rounded-2xl shadow-xl shadow-slate-200/60 border border-slate-200/60 p-8">
          <h2 className="text-xl font-semibold text-slate-900">Welcome back</h2>
          <p className="text-sm text-slate-500 mt-1">Sign in to access your compliance dashboard.</p>

          <form onSubmit={onSubmit} className="mt-6 space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1.5">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                placeholder="you@hospital.com"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1.5">Password</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                placeholder="••••••••"
              />
            </div>

            {error && (
              <div className="rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm px-3 py-2">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-lg bg-gradient-to-r from-blue-600 to-teal-500 text-white font-medium py-2.5 text-sm shadow-md hover:opacity-95 disabled:opacity-60 transition flex items-center justify-center gap-2"
            >
              {loading ? <Activity className="h-4 w-4 animate-pulse" /> : null}
              {loading ? "Signing in..." : "Sign in"}
            </button>
          </form>

          <div className="mt-4 text-center">
            <a href="/forgot-password" className="text-sm font-medium text-blue-600 hover:underline">
              Forgot password?
            </a>
          </div>

          <div className="mt-4 flex flex-wrap items-center justify-center gap-x-4 gap-y-2 text-sm">
            <a href="/signup" className="font-medium text-slate-700 hover:underline">
              Sign Up / Request Access
            </a>
            <a href="/create-organization" className="font-medium text-slate-700 hover:underline">
              Create Organization
            </a>
          </div>

          <div className="mt-6 text-xs text-slate-500 bg-slate-50 border border-slate-200 rounded-lg p-3">
            <div className="font-medium text-slate-700 mb-1">Test credentials</div>
            <div>admin@example.com</div>
            <div>Admin123!</div>
          </div>
        </div>
      </div>
    </div>
  );
}
