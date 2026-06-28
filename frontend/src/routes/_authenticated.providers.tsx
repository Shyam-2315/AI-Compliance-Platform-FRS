import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState, type FormEvent } from "react";
import { toast } from "sonner";
import { api, getApiErrorMessage } from "@/lib/api";
import { Button, Card, EmptyState, ErrorBox, Field, Modal, PageHeader, Spinner, StatusBadge, inputCls } from "@/components/ui-bits";
import { Plus, Pencil, Trash2 } from "lucide-react";

export const Route = createFileRoute("/_authenticated/providers")({
  component: ProvidersPage,
});

type Provider = {
  id: number;
  name: string;
  npi: string;
  license_number: string;
  license_type?: string | null;
  license_state: string;
  specialty?: string | null;
  is_active: boolean;
};

type ProviderForm = {
  name: string;
  npi: string;
  license_number: string;
  license_type: string;
  license_state: string;
  specialty: string;
  is_active: boolean;
};

const empty: ProviderForm = {
  name: "",
  npi: "",
  license_number: "",
  license_type: "",
  license_state: "CA",
  specialty: "",
  is_active: true,
};

function ProvidersPage() {
  const [list, setList] = useState<Provider[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modal, setModal] = useState<{ open: boolean; editing?: Provider | null }>({ open: false });
  const [form, setForm] = useState<ProviderForm>(empty);
  const [submitting, setSubmitting] = useState(false);

  function load() {
    setLoading(true);
    setError(null);
    api
      .get<Provider[]>("/providers")
      .then((res) => setList(res.data))
      .catch((e) => setError(getApiErrorMessage(e, "Failed to load providers")))
      .finally(() => setLoading(false));
  }

  useEffect(load, []);

  function openCreate() {
    setForm(empty);
    setModal({ open: true, editing: null });
  }

  function openEdit(provider: Provider) {
    setForm({
      name: provider.name,
      npi: provider.npi,
      license_number: provider.license_number,
      license_type: provider.license_type ?? "",
      license_state: provider.license_state,
      specialty: provider.specialty ?? "",
      is_active: provider.is_active,
    });
    setModal({ open: true, editing: provider });
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    const payload = {
      ...form,
      license_state: form.license_state.trim().toUpperCase(),
      license_type: form.license_type.trim().toUpperCase() || null,
      specialty: form.specialty.trim() || null,
    };
    try {
      if (modal.editing) {
        await api.patch(`/providers/${modal.editing.id}`, payload);
        toast.success("Provider updated.");
      } else {
        await api.post("/providers", payload);
        toast.success("Provider created.");
      }
      setModal({ open: false });
      load();
    } catch (e) {
      toast.error(getApiErrorMessage(e, "Save failed"));
    } finally {
      setSubmitting(false);
    }
  }

  async function onDelete(provider: Provider) {
    if (!confirm("Delete this provider?")) return;
    try {
      await api.delete(`/providers/${provider.id}`);
      toast.success("Provider deleted.");
      load();
    } catch (e) {
      toast.error(getApiErrorMessage(e, "Delete failed"));
    }
  }

  return (
    <div>
      <PageHeader
        title="Providers"
        description="Manage healthcare providers and licensure records."
        action={
          <Button onClick={openCreate}>
            <Plus className="h-4 w-4" /> Add Provider
          </Button>
        }
      />

      <Card className="overflow-hidden">
        {loading ? (
          <Spinner />
        ) : error ? (
          <div className="p-4"><ErrorBox error={error} onRetry={load} /></div>
        ) : list.length === 0 ? (
          <EmptyState title="No providers yet" description="Add your first provider to get started." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 border-b border-slate-200">
                <tr className="text-left text-xs font-medium text-slate-500 uppercase">
                  <th className="px-4 py-3">Name</th>
                  <th className="px-4 py-3">NPI</th>
                  <th className="px-4 py-3">Designation</th>
                  <th className="px-4 py-3">License</th>
                  <th className="px-4 py-3">Credential</th>
                  <th className="px-4 py-3">State</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {list.map((provider) => (
                  <tr key={provider.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-medium text-slate-900">{provider.name}</td>
                    <td className="px-4 py-3 text-slate-600">{provider.npi}</td>
                    <td className="px-4 py-3 text-slate-600">{provider.specialty || "—"}</td>
                    <td className="px-4 py-3 text-slate-600">{provider.license_number}</td>
                    <td className="px-4 py-3 text-slate-600">{provider.license_type || "—"}</td>
                    <td className="px-4 py-3 text-slate-600">{provider.license_state}</td>
                    <td className="px-4 py-3"><StatusBadge status={provider.is_active ? "ACTIVE" : "INACTIVE"} /></td>
                    <td className="px-4 py-3 text-right space-x-2">
                      <button aria-label="Edit provider" onClick={() => openEdit(provider)} className="text-slate-500 hover:text-blue-600">
                        <Pencil className="h-4 w-4 inline" />
                      </button>
                      <button aria-label="Delete provider" onClick={() => onDelete(provider)} className="text-slate-500 hover:text-red-600">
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

      <Modal open={modal.open} onClose={() => setModal({ open: false })} title={modal.editing ? "Edit Provider" : "Add Provider"}>
        <form onSubmit={onSubmit} className="space-y-3">
          <Field label="Provider name">
            <input className={inputCls} required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </Field>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Field label="NPI">
              <input className={inputCls} required value={form.npi} onChange={(e) => setForm({ ...form, npi: e.target.value })} />
            </Field>
            <Field label="Designation">
              <input className={inputCls} value={form.specialty} onChange={(e) => setForm({ ...form, specialty: e.target.value })} />
            </Field>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
            <Field label="License">
              <input className={inputCls} required value={form.license_number} onChange={(e) => setForm({ ...form, license_number: e.target.value })} />
            </Field>
            <Field label="Credential">
              <input className={inputCls} placeholder="LICSW" value={form.license_type} onChange={(e) => setForm({ ...form, license_type: e.target.value })} />
            </Field>
            <Field label="State">
              <input className={inputCls} required maxLength={2} value={form.license_state} onChange={(e) => setForm({ ...form, license_state: e.target.value })} />
            </Field>
            <Field label="Status">
              <select className={inputCls} value={form.is_active ? "ACTIVE" : "INACTIVE"} onChange={(e) => setForm({ ...form, is_active: e.target.value === "ACTIVE" })}>
                <option value="ACTIVE">ACTIVE</option>
                <option value="INACTIVE">INACTIVE</option>
              </select>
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
