import { createFileRoute, redirect, useNavigate } from "@tanstack/react-router";
import { useState, type FormEvent } from "react";
import { api, getApiErrorMessage, getToken, setToken } from "@/lib/api";
import { Button, Card, ErrorBox, Field, inputCls } from "@/components/ui-bits";

export const Route = createFileRoute("/mfa")({
  beforeLoad: () => {
    if (typeof window !== "undefined" && getToken()) throw redirect({ to: "/dashboard" });
  },
  component: MfaPage,
});

function MfaPage() {
  const navigate = useNavigate();
  const [code, setCode] = useState("");
  const [debugOtp, setDebugOtp] = useState(() => window.sessionStorage.getItem("debug_otp"));
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const mfaToken = window.sessionStorage.getItem("mfa_token");
      if (!mfaToken) throw new Error("MFA session expired. Please log in again.");
      const { data } = await api.post<{ access_token: string }>("/auth/mfa/verify", {
        mfa_token: mfaToken,
        code,
      });
      setToken(data.access_token);
      const firstLogin = window.sessionStorage.getItem("mfa_first_login") === "true";
      window.sessionStorage.removeItem("mfa_token");
      window.sessionStorage.removeItem("mfa_first_login");
      window.sessionStorage.removeItem("debug_otp");
      navigate({ to: firstLogin ? "/first-time-password" : "/dashboard" });
    } catch (err) {
      setError(getApiErrorMessage(err, "MFA verification failed"));
    } finally {
      setLoading(false);
    }
  }

  async function resend() {
    setError(null);
    try {
      const mfaToken = window.sessionStorage.getItem("mfa_token");
      if (!mfaToken) throw new Error("MFA session expired. Please log in again.");
      const { data } = await api.post<{ mfa_token: string; debug_otp?: string | null }>(
        "/auth/mfa/resend",
        { mfa_token: mfaToken },
      );
      window.sessionStorage.setItem("mfa_token", data.mfa_token);
      if (data.debug_otp) {
        window.sessionStorage.setItem("debug_otp", data.debug_otp);
        setDebugOtp(data.debug_otp);
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not resend MFA code"));
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center px-4">
      <Card className="w-full max-w-md p-8">
        <h1 className="text-xl font-semibold text-slate-900">MFA Verification</h1>
        <p className="mt-1 text-sm text-slate-500">Enter the 6-digit code sent to your email.</p>
        {debugOtp && (
          <div className="mt-4 rounded-md bg-blue-50 border border-blue-200 px-3 py-2 text-sm text-blue-700">
            Local debug OTP: <span className="font-mono font-semibold">{debugOtp}</span>
          </div>
        )}
        {error && <div className="mt-4"><ErrorBox error={error} /></div>}
        <form onSubmit={onSubmit} className="mt-5 space-y-4">
          <Field label="Verification code">
            <input className={inputCls} required value={code} onChange={(e) => setCode(e.target.value)} maxLength={6} />
          </Field>
          <Button type="submit" className="w-full" disabled={loading}>{loading ? "Verifying..." : "Verify"}</Button>
          <Button type="button" variant="secondary" className="w-full" onClick={resend}>Resend code</Button>
        </form>
      </Card>
    </div>
  );
}
