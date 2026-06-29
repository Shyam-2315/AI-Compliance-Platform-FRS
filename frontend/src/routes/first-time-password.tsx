import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useMemo, useState, type FormEvent } from "react";
import { clearToken, api, getApiErrorMessage, getToken } from "@/lib/api";
import { Button, Card, ErrorBox, Field, inputCls } from "@/components/ui-bits";

export const Route = createFileRoute("/first-time-password")({
  head: () => ({ meta: [{ title: "First-Time Password Setup" }] }),
  component: FirstTimePasswordPage,
});

function FirstTimePasswordPage() {
  const navigate = useNavigate();
  const hasToken = useMemo(() => Boolean(getToken()), []);
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await api.post("/auth/first-time-password", {
        new_password: newPassword,
        confirm_password: confirmPassword,
      });
      navigate({ to: "/dashboard" });
    } catch (err) {
      setError(getApiErrorMessage(err, "Password setup failed"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-[linear-gradient(180deg,_#f8fbff_0%,_#eef6ff_45%,_#f8fafc_100%)] px-4 py-10 sm:px-6">
      <div className="mx-auto max-w-xl">
        <Card className="rounded-[2rem] p-8 shadow-xl shadow-slate-200/70">
          <div className="text-sm font-semibold uppercase tracking-[0.22em] text-sky-700">
            Invitation Activation
          </div>
          <h1 className="mt-3 text-3xl font-semibold tracking-tight text-slate-950">
            First-Time Password Setup
          </h1>
          <p className="mt-3 text-sm leading-6 text-slate-600">
            Set your permanent password to activate your invitation-based access.
          </p>

          {!hasToken && (
            <div className="mt-6 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
              Your invitation session is missing or expired. Return to login to continue.
            </div>
          )}
          {error && <div className="mt-6"><ErrorBox error={error} /></div>}

          <form onSubmit={onSubmit} className="mt-6 space-y-4">
            <Field label="New password">
              <input type="password" className={inputCls} required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
            </Field>
            <Field label="Confirm password">
              <input type="password" className={inputCls} required value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} />
            </Field>
            <div className="flex flex-col gap-3 pt-2 sm:flex-row sm:justify-end">
              <button
                type="button"
                onClick={() => {
                  clearToken();
                  navigate({ to: "/login" });
                }}
                className="inline-flex items-center justify-center rounded-2xl border border-slate-200 px-4 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
              >
                Cancel
              </button>
              <Button type="submit" disabled={loading || !hasToken} className="rounded-2xl px-5 py-2.5">
                {loading ? "Saving..." : "Save Password"}
              </Button>
            </div>
          </form>

          <div className="mt-6 text-sm text-slate-500">
            Need to start over? <Link to="/login" className="font-semibold text-sky-700 hover:underline">Return to login</Link>
          </div>
        </Card>
      </div>
    </div>
  );
}
