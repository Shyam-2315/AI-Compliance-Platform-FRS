import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useState, type FormEvent } from "react";
import { api, clearToken, getApiErrorMessage } from "@/lib/api";
import { Button, Card, ErrorBox, Field, PageHeader, inputCls } from "@/components/ui-bits";

export const Route = createFileRoute("/_authenticated/settings/change-password")({
  component: ChangePasswordPage,
});

function ChangePasswordPage() {
  const navigate = useNavigate();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await api.post("/auth/change-password", {
        current_password: currentPassword,
        new_password: newPassword,
        confirm_password: confirmPassword,
      });
      clearToken();
      navigate({ to: "/login" });
    } catch (err) {
      setError(getApiErrorMessage(err, "Password change failed"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <PageHeader title="Change Password" description="Update your account password." />
      <Card className="max-w-xl p-6">
        {error && <div className="mb-4"><ErrorBox error={error} /></div>}
        <form onSubmit={onSubmit} className="space-y-4">
          <Field label="Current password">
            <input type="password" className={inputCls} required value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} />
          </Field>
          <Field label="New password">
            <input type="password" className={inputCls} required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
          </Field>
          <Field label="Confirm password">
            <input type="password" className={inputCls} required value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} />
          </Field>
          <div className="flex justify-end">
            <Button type="submit" disabled={loading}>{loading ? "Changing..." : "Change Password"}</Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
