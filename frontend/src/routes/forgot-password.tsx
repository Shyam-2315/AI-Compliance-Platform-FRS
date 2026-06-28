import { createFileRoute, Link } from "@tanstack/react-router";
import { useState, type FormEvent } from "react";
import { api, getApiErrorMessage } from "@/lib/api";
import { Button, Card, ErrorBox, Field, inputCls } from "@/components/ui-bits";

export const Route = createFileRoute("/forgot-password")({
  component: ForgotPasswordPage,
});

function ForgotPasswordPage() {
  const [email, setEmail] = useState("admin@example.com");
  const [message, setMessage] = useState<string | null>(null);
  const [debugToken, setDebugToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setMessage(null);
    try {
      const { data } = await api.post<{ message: string; debug_reset_token?: string | null }>("/auth/forgot-password", { email });
      setMessage(data.message);
      setDebugToken(data.debug_reset_token ?? null);
    } catch (err) {
      setError(getApiErrorMessage(err, "Password reset request failed"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center px-4">
      <Card className="w-full max-w-md p-8">
        <h1 className="text-xl font-semibold text-slate-900">Forgot Password</h1>
        <p className="mt-1 text-sm text-slate-500">Request a reset token for your account.</p>
        {error && <div className="mt-4"><ErrorBox error={error} /></div>}
        {message && <div className="mt-4 rounded-md bg-emerald-50 border border-emerald-200 px-3 py-2 text-sm text-emerald-700">{message}</div>}
        {debugToken && (
          <div className="mt-3 rounded-md bg-blue-50 border border-blue-200 px-3 py-2 text-sm text-blue-700 break-all">
            Local reset token: {debugToken}
          </div>
        )}
        <form onSubmit={onSubmit} className="mt-5 space-y-4">
          <Field label="Email">
            <input type="email" className={inputCls} required value={email} onChange={(e) => setEmail(e.target.value)} />
          </Field>
          <Button type="submit" className="w-full" disabled={loading}>{loading ? "Sending..." : "Send Reset Token"}</Button>
        </form>
        <div className="mt-4 flex justify-between text-sm">
          <Link to="/reset-password" className="text-blue-600 hover:underline">Reset password</Link>
          <Link to="/login" className="text-slate-600 hover:underline">Back to login</Link>
        </div>
      </Card>
    </div>
  );
}
