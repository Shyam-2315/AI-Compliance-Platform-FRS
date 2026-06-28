import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useMemo, useState, type FormEvent } from "react";
import { toast } from "sonner";
import { api, getApiErrorMessage } from "@/lib/api";
import { Button, Card, EmptyState, ErrorBox, Field, Modal, PageHeader, Spinner, StatusBadge, inputCls } from "@/components/ui-bits";
import { Plus, Eye } from "lucide-react";

export const Route = createFileRoute("/_authenticated/claims")({
  component: ClaimsPage,
});

type Claim = {
  id: number;
  provider_id: number;
  patient_id: number;
  claim_number: string;
  cpt_code?: string | null;
  diagnosis_code?: string | null;
  status: string;
  ai_status: string;
  review_status: string;
  compliance_score?: number | null;
  created_at?: string;
};

type Provider = { id: number; name: string };
type Patient = { id: number; first_name: string; last_name: string };

type ClaimForm = {
  provider_id: string;
  patient_id: string;
  claim_date: string;
  claim_number: string;
  cpt_code: string;
  diagnosis_code: string;
  place_of_service: string;
  units: string;
  duration_minutes: string;
  signature_present: boolean;
  dla20_alignment_present: boolean;
};

const today = new Date().toISOString().slice(0, 10);

const emptyClaimForm: ClaimForm = {
  provider_id: "",
  patient_id: "",
  claim_date: today,
  claim_number: "",
  cpt_code: "",
  diagnosis_code: "",
  place_of_service: "",
  units: "",
  duration_minutes: "",
  signature_present: false,
  dla20_alignment_present: false,
};

function ClaimsPage() {
  const [list, setList] = useState<Claim[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [providers, setProviders] = useState<Provider[]>([]);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [modal, setModal] = useState(false);
  const [form, setForm] = useState<ClaimForm>(emptyClaimForm);
  const [submitting, setSubmitting] = useState(false);

  const providerNames = useMemo(() => new Map(providers.map((provider) => [provider.id, provider.name])), [providers]);
  const patientNames = useMemo(
    () => new Map(patients.map((patient) => [patient.id, `${patient.first_name} ${patient.last_name}`])),
    [patients],
  );

  function load() {
    setLoading(true);
    setError(null);
    Promise.all([
      api.get<Claim[]>("/claims"),
      api.get<Provider[]>("/providers"),
      api.get<Patient[]>("/patients"),
    ])
      .then(([claimsRes, providersRes, patientsRes]) => {
        setList(claimsRes.data);
        setProviders(providersRes.data);
        setPatients(patientsRes.data);
      })
      .catch((e) => setError(getApiErrorMessage(e, "Failed to load claims")))
      .finally(() => setLoading(false));
  }

  useEffect(load, []);

  function openCreate() {
    setForm({ ...emptyClaimForm, claim_date: new Date().toISOString().slice(0, 10) });
    setModal(true);
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    const stamp = form.claim_date.replaceAll("-", "");
    const payload = {
      provider_id: Number(form.provider_id),
      patient_id: Number(form.patient_id),
      claim_date: form.claim_date,
      claim_number: form.claim_number.trim() || `CLM-${stamp}-${Date.now().toString().slice(-5)}`,
      cpt_code: form.cpt_code.trim() || null,
      diagnosis_code: form.diagnosis_code.trim() || null,
      place_of_service: form.place_of_service.trim() || null,
      units: form.units ? Number(form.units) : null,
      duration_minutes: form.duration_minutes ? Number(form.duration_minutes) : null,
      signature_present: form.signature_present,
      dla20_alignment_present: form.dla20_alignment_present,
    };
    try {
      await api.post("/claims", payload);
      toast.success("Claim created.");
      setModal(false);
      load();
    } catch (e) {
      toast.error(getApiErrorMessage(e, "Create failed"));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Claims"
        description="AI-validated documentation and compliance audit queue."
        action={<Button onClick={openCreate}><Plus className="h-4 w-4" /> Create Claim</Button>}
      />

      <Card className="overflow-hidden">
        {loading ? <Spinner /> : error ? <div className="p-4"><ErrorBox error={error} onRetry={load} /></div> : list.length === 0 ? (
          <EmptyState title="No claims yet" description="Create your first claim to begin AI validation." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 border-b border-slate-200">
                <tr className="text-left text-xs font-medium text-slate-500 uppercase">
                  <th className="px-4 py-3">Claim</th>
                  <th className="px-4 py-3">Provider</th>
                  <th className="px-4 py-3">Patient</th>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">AI Status</th>
                  <th className="px-4 py-3">Review</th>
                  <th className="px-4 py-3">Score</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {list.map((claim) => (
                  <tr key={claim.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-900">{claim.claim_number}</div>
                      <div className="text-xs text-slate-500 font-mono">#{claim.id}</div>
                    </td>
                    <td className="px-4 py-3 text-slate-700">{providerNames.get(claim.provider_id) || `Provider #${claim.provider_id}`}</td>
                    <td className="px-4 py-3 text-slate-700">{patientNames.get(claim.patient_id) || `Patient #${claim.patient_id}`}</td>
                    <td className="px-4 py-3 text-slate-600">{claim.created_at?.slice(0, 10) || "—"}</td>
                    <td className="px-4 py-3"><StatusBadge status={claim.ai_status || claim.status} /></td>
                    <td className="px-4 py-3"><StatusBadge status={claim.review_status} /></td>
                    <td className="px-4 py-3 text-slate-700 font-medium">{claim.compliance_score != null ? `${claim.compliance_score}%` : "—"}</td>
                    <td className="px-4 py-3 text-right">
                      <Link to="/claims/$claimId" params={{ claimId: String(claim.id) }} className="text-blue-600 hover:underline text-sm font-medium inline-flex items-center gap-1">
                        <Eye className="h-4 w-4" /> View Details
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal open={modal} onClose={() => setModal(false)} title="Create Claim">
        <form onSubmit={onSubmit} className="space-y-3">
          <Field label="Provider">
            <select className={inputCls} required value={form.provider_id} onChange={(e) => setForm({ ...form, provider_id: e.target.value })}>
              <option value="">Select provider...</option>
              {providers.map((provider) => <option key={provider.id} value={provider.id}>{provider.name}</option>)}
            </select>
          </Field>
          <Field label="Patient">
            <select className={inputCls} required value={form.patient_id} onChange={(e) => setForm({ ...form, patient_id: e.target.value })}>
              <option value="">Select patient...</option>
              {patients.map((patient) => <option key={patient.id} value={patient.id}>{patient.first_name} {patient.last_name}</option>)}
            </select>
          </Field>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Field label="Claim date">
              <input type="date" className={inputCls} required value={form.claim_date} onChange={(e) => setForm({ ...form, claim_date: e.target.value })} />
            </Field>
            <Field label="Claim number">
              <input className={inputCls} value={form.claim_number} onChange={(e) => setForm({ ...form, claim_number: e.target.value })} placeholder="Auto-generated if blank" />
            </Field>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <Field label="CPT code">
              <input className={inputCls} value={form.cpt_code} onChange={(e) => setForm({ ...form, cpt_code: e.target.value })} />
            </Field>
            <Field label="Diagnosis code">
              <input className={inputCls} value={form.diagnosis_code} onChange={(e) => setForm({ ...form, diagnosis_code: e.target.value })} />
            </Field>
            <Field label="Place of service">
              <input className={inputCls} value={form.place_of_service} onChange={(e) => setForm({ ...form, place_of_service: e.target.value })} />
            </Field>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Field label="Units">
              <input type="number" min={0} className={inputCls} value={form.units} onChange={(e) => setForm({ ...form, units: e.target.value })} />
            </Field>
            <Field label="Duration minutes">
              <input type="number" min={0} className={inputCls} value={form.duration_minutes} onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })} />
            </Field>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm text-slate-700">
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={form.signature_present} onChange={(e) => setForm({ ...form, signature_present: e.target.checked })} />
              Signature present
            </label>
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={form.dla20_alignment_present} onChange={(e) => setForm({ ...form, dla20_alignment_present: e.target.checked })} />
              DLA-20 alignment present
            </label>
          </div>
          <div className="flex justify-end gap-2 pt-3">
            <Button type="button" variant="secondary" onClick={() => setModal(false)}>Cancel</Button>
            <Button type="submit" disabled={submitting}>{submitting ? "Creating..." : "Create Claim"}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
