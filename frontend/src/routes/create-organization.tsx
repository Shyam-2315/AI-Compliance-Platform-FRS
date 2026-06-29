import { createFileRoute, Link } from "@tanstack/react-router";
import { useState, type FormEvent } from "react";
import { Building2, CheckCircle2 } from "lucide-react";
import { api, getApiErrorMessage } from "@/lib/api";
import { Button, Card, ErrorBox, Field, inputCls } from "@/components/ui-bits";

type RegistrationResponse = {
  organization_id: number;
  organization_name: string;
  status: string;
  invitation_status: string;
  message: string;
};

const emptyForm = {
  name: "",
  email: "",
  contact_number: "",
  contact_person_first_name: "",
  contact_person_last_name: "",
  state: "",
  city: "",
  zip_code: "",
  address: "",
};

export const Route = createFileRoute("/create-organization")({
  head: () => ({ meta: [{ title: "Create Organization" }] }),
  component: CreateOrganizationPage,
});

function CreateOrganizationPage() {
  const [form, setForm] = useState(emptyForm);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<RegistrationResponse | null>(null);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const { data } = await api.post<RegistrationResponse>("/public/organizations/register", form);
      setResult(data);
      setForm(emptyForm);
    } catch (err) {
      setError(getApiErrorMessage(err, "Organization registration failed"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-[linear-gradient(180deg,_#f8fbff_0%,_#eef6ff_45%,_#f8fafc_100%)] px-4 py-10 sm:px-6">
      <div className="mx-auto grid max-w-6xl gap-6 lg:grid-cols-[0.95fr_1.05fr]">
        <div className="rounded-[2rem] border border-white/70 bg-slate-900 p-7 text-white shadow-2xl shadow-slate-300/70">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-white/10">
            <Building2 className="h-6 w-6" />
          </div>
          <div className="mt-6 text-sm font-semibold uppercase tracking-[0.22em] text-sky-200">
            Public Organization Registration
          </div>
          <h1 className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">
            Create Organization
          </h1>
          <p className="mt-4 text-sm leading-6 text-slate-300 sm:text-base">
            Submit your organization details for Hopkins Consulting & Co. review. The organization and primary Organization Admin are created as pending and remain inactive until approved.
          </p>
          <div className="mt-8 space-y-3 text-sm text-slate-300">
            <div>Required fields are validated before submission.</div>
            <div>Duplicate organization email requests are rejected.</div>
            <div>Invitation credentials are never shown in production mode.</div>
          </div>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link
              to="/login"
              className="inline-flex items-center rounded-2xl border border-white/15 bg-white/5 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-white/10"
            >
              Login
            </Link>
            <Link
              to="/signup"
              className="inline-flex items-center rounded-2xl border border-white/15 bg-white px-4 py-2.5 text-sm font-semibold text-slate-900 transition hover:bg-slate-100"
            >
              Sign Up / Request Access
            </Link>
          </div>
        </div>

        <Card className="rounded-[2rem] border-white/70 p-6 shadow-xl shadow-slate-200/70 sm:p-8">
          <div className="text-2xl font-semibold text-slate-950">Organization Request Form</div>
          <div className="mt-2 text-sm text-slate-500">
            Complete all fields to submit a registration request.
          </div>

          {result && (
            <div className="mt-6 rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
              <div className="flex items-start gap-3">
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0" />
                <div>
                  <div className="font-semibold">{result.message}</div>
                  <div className="mt-1">
                    Organization: {result.organization_name} | Status: {result.status} | Invitation: {result.invitation_status}
                  </div>
                </div>
              </div>
            </div>
          )}

          {error && <div className="mt-6"><ErrorBox error={error} /></div>}

          <form onSubmit={onSubmit} className="mt-6 space-y-4">
            <Field label="Organization Name">
              <input className={inputCls} required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
            </Field>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Organization Email">
                <input type="email" className={inputCls} required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
              </Field>
              <Field label="Contact Number">
                <input className={inputCls} required value={form.contact_number} onChange={(e) => setForm({ ...form, contact_number: e.target.value })} />
              </Field>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Contact Person First Name">
                <input className={inputCls} required value={form.contact_person_first_name} onChange={(e) => setForm({ ...form, contact_person_first_name: e.target.value })} />
              </Field>
              <Field label="Contact Person Last Name">
                <input className={inputCls} required value={form.contact_person_last_name} onChange={(e) => setForm({ ...form, contact_person_last_name: e.target.value })} />
              </Field>
            </div>
            <div className="grid gap-4 sm:grid-cols-3">
              <Field label="State">
                <input className={inputCls} required value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })} />
              </Field>
              <Field label="City">
                <input className={inputCls} required value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} />
              </Field>
              <Field label="Zip Code">
                <input className={inputCls} required value={form.zip_code} onChange={(e) => setForm({ ...form, zip_code: e.target.value })} />
              </Field>
            </div>
            <Field label="Address">
              <input className={inputCls} required value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} />
            </Field>

            <div className="flex flex-col gap-3 pt-2 sm:flex-row sm:justify-end">
              <Link
                to="/"
                className="inline-flex items-center justify-center rounded-2xl border border-slate-200 px-4 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
              >
                Back to Landing
              </Link>
              <Button type="submit" className="rounded-2xl px-5 py-2.5" disabled={loading}>
                {loading ? "Submitting..." : "Submit Registration"}
              </Button>
            </div>
          </form>
        </Card>
      </div>
    </div>
  );
}
