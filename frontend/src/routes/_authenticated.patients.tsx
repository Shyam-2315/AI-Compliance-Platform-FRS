import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState, type FormEvent } from "react";
import { toast } from "sonner";
import { api, getApiErrorMessage } from "@/lib/api";
import { Button, Card, EmptyState, ErrorBox, Field, Modal, PageHeader, Spinner, inputCls } from "@/components/ui-bits";
import { Plus, Pencil, Trash2 } from "lucide-react";

export const Route = createFileRoute("/_authenticated/patients")({
  component: PatientsPage,
});

type Patient = {
  id: number;
  first_name: string;
  last_name: string;
  date_of_birth: string;
  member_id: string;
};

type PatientForm = {
  first_name: string;
  last_name: string;
  date_of_birth: string;
  member_id: string;
};

const empty: PatientForm = {
  first_name: "",
  last_name: "",
  date_of_birth: "",
  member_id: "",
};

function PatientsPage() {
  const [list, setList] = useState<Patient[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modal, setModal] = useState<{ open: boolean; editing?: Patient | null }>({ open: false });
  const [form, setForm] = useState<PatientForm>(empty);
  const [submitting, setSubmitting] = useState(false);

  function load() {
    setLoading(true);
    setError(null);
    api
      .get<Patient[]>("/patients")
      .then((res) => setList(res.data))
      .catch((e) => setError(getApiErrorMessage(e, "Failed to load patients")))
      .finally(() => setLoading(false));
  }

  useEffect(load, []);

  function openCreate() {
    setForm(empty);
    setModal({ open: true, editing: null });
  }

  function openEdit(patient: Patient) {
    setForm({
      first_name: patient.first_name,
      last_name: patient.last_name,
      date_of_birth: patient.date_of_birth,
      member_id: patient.member_id,
    });
    setModal({ open: true, editing: patient });
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    try {
      if (modal.editing) {
        await api.patch(`/patients/${modal.editing.id}`, form);
        toast.success("Patient updated.");
      } else {
        await api.post("/patients", form);
        toast.success("Patient created.");
      }
      setModal({ open: false });
      load();
    } catch (e) {
      toast.error(getApiErrorMessage(e, "Save failed"));
    } finally {
      setSubmitting(false);
    }
  }

  async function onDelete(patient: Patient) {
    if (!confirm("Delete this patient?")) return;
    try {
      await api.delete(`/patients/${patient.id}`);
      toast.success("Patient deleted.");
      load();
    } catch (e) {
      toast.error(getApiErrorMessage(e, "Delete failed"));
    }
  }

  return (
    <div>
      <PageHeader
        title="Patients"
        description="Patient registry for claim and documentation review."
        action={<Button onClick={openCreate}><Plus className="h-4 w-4" /> Add Patient</Button>}
      />

      <Card className="overflow-hidden">
        {loading ? <Spinner /> : error ? <div className="p-4"><ErrorBox error={error} onRetry={load} /></div> : list.length === 0 ? (
          <EmptyState title="No patients yet" description="Add your first patient to begin documentation." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 border-b border-slate-200">
                <tr className="text-left text-xs font-medium text-slate-500 uppercase">
                  <th className="px-4 py-3">Name</th>
                  <th className="px-4 py-3">DOB</th>
                  <th className="px-4 py-3">Member ID</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {list.map((patient) => (
                  <tr key={patient.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-medium text-slate-900">{patient.first_name} {patient.last_name}</td>
                    <td className="px-4 py-3 text-slate-600">{patient.date_of_birth}</td>
                    <td className="px-4 py-3 text-slate-600">{patient.member_id}</td>
                    <td className="px-4 py-3 text-right space-x-2">
                      <button aria-label="Edit patient" onClick={() => openEdit(patient)} className="text-slate-500 hover:text-blue-600">
                        <Pencil className="h-4 w-4 inline" />
                      </button>
                      <button aria-label="Delete patient" onClick={() => onDelete(patient)} className="text-slate-500 hover:text-red-600">
                        <Trash2 className="h-4 w-4 inline" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal open={modal.open} onClose={() => setModal({ open: false })} title={modal.editing ? "Edit Patient" : "Add Patient"}>
        <form onSubmit={onSubmit} className="space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Field label="First name">
              <input className={inputCls} required value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} />
            </Field>
            <Field label="Last name">
              <input className={inputCls} required value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} />
            </Field>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Field label="Date of birth">
              <input type="date" className={inputCls} required value={form.date_of_birth} onChange={(e) => setForm({ ...form, date_of_birth: e.target.value })} />
            </Field>
            <Field label="Member ID">
              <input className={inputCls} required value={form.member_id} onChange={(e) => setForm({ ...form, member_id: e.target.value })} />
            </Field>
          </div>
          <div className="flex justify-end gap-2 pt-3">
            <Button type="button" variant="secondary" onClick={() => setModal({ open: false })}>Cancel</Button>
            <Button type="submit" disabled={submitting}>{submitting ? "Saving..." : "Save"}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
