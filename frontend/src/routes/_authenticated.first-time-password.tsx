import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useState, type FormEvent } from "react";
import { api, clearToken, getApiErrorMessage } from "@/lib/api";
import { Button, Card, ErrorBox, Field, PageHeader, inputCls } from "@/components/ui-bits";

export const Route = createFileRoute("/_authenticated/first-time-password")({
  component: FirstTimePasswordPage,
});

function FirstTimePasswordPage() {
  const navigate = useNavigate();
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await api.post("/auth/first-time-password", { new_password: newPassword, confirm_password: confirmPassword });
      navigate({ to: "/dashboard" });
    } catch (err) {
      setError(getApiErrorMessage(err, "Password setup failed"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <PageHeader title="First-Time Password Setup" description="Set your permanent password to activate the invitation." />
      <Card className="max-w-xl p-6">
        {error && <div className="mb-4"><ErrorBox error={error} /></div>}
        <form onSubmit={onSubmit} className="space-y-4">
          <Field label="New password">
            <input type="password" className={inputCls} required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
          </Field>
          <Field label="Confirm password">
            <input type="password" className={inputCls} required value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} />
          </Field>
          <div className="flex gap-2 justify-end">
            <Button type="button" variant="secondary" onClick={() => { clearToken(); navigate({ to: "/login" }); }}>Cancel</Button>
            <Button type="submit" disabled={loading}>{loading ? "Saving..." : "Save Password"}</Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
