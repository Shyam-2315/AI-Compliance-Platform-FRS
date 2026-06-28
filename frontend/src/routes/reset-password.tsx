import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useState, type FormEvent } from "react";
import { api, getApiErrorMessage } from "@/lib/api";
import { Button, Card, ErrorBox, Field, inputCls } from "@/components/ui-bits";

export const Route = createFileRoute("/reset-password")({
  component: ResetPasswordPage,
});

function ResetPasswordPage() {
  const navigate = useNavigate();
  const [token, setToken] = useState(() => new URLSearchParams(window.location.search).get("token") ?? "");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await api.post("/auth/reset-password", { token, new_password: newPassword, confirm_password: confirmPassword });
      navigate({ to: "/login" });
    } catch (err) {
      setError(getApiErrorMessage(err, "Password reset failed"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center px-4">
      <Card className="w-full max-w-md p-8">
        <h1 className="text-xl font-semibold text-slate-900">Reset Password</h1>
        {error && <div className="mt-4"><ErrorBox error={error} /></div>}
        <form onSubmit={onSubmit} className="mt-5 space-y-4">
          <Field label="Reset token">
            <input className={inputCls} required value={token} onChange={(e) => setToken(e.target.value)} />
          </Field>
          <Field label="New password">
            <input type="password" className={inputCls} required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
          </Field>
          <Field label="Confirm password">
            <input type="password" className={inputCls} required value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} />
          </Field>
          <Button type="submit" className="w-full" disabled={loading}>{loading ? "Resetting..." : "Reset Password"}</Button>
        </form>
        <Link to="/login" className="mt-4 inline-block text-sm text-blue-600 hover:underline">Back to login</Link>
      </Card>
    </div>
  );
}
