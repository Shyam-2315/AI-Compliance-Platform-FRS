import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState, type FormEvent } from "react";
import { toast } from "sonner";
import { api, getApiErrorMessage } from "@/lib/api";
import { Button, Card, EmptyState, ErrorBox, Field, Modal, PageHeader, Spinner, StatusBadge, inputCls } from "@/components/ui-bits";
import { Plus, Pencil, RefreshCw, Trash2 } from "lucide-react";

export const Route = createFileRoute("/_authenticated/organizations")({
  component: OrganizationsPage,
});

type Organization = {
  id: number;
  code?: string | null;
  name: string;
  email?: string | null;
  contact_number?: string | null;
  contact_person_first_name?: string | null;
  contact_person_last_name?: string | null;
  city?: string | null;
  state?: string | null;
  status: string;
  invitation_status: string;
};

const empty = {
  name: "",
  email: "",
  contact_number: "",
  contact_person_first_name: "",
  contact_person_last_name: "",
  city: "",
  state: "",
  zip_code: "",
  address: "",
};

function OrganizationsPage() {
  const [list, setList] = useState<Organization[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modal, setModal] = useState<{ open: boolean; editing?: Organization | null }>({ open: false });
  const [form, setForm] = useState(empty);
  const [submitting, setSubmitting] = useState(false);

  function load() {
    setLoading(true);
    setError(null);
    api.get<Organization[]>("/admin/organizations")
      .then((res) => setList(res.data))
      .catch((err) => setError(getApiErrorMessage(err, "Failed to load organizations")))
      .finally(() => setLoading(false));
  }

  useEffect(load, []);

  function openCreate() {
    setForm(empty);
    setModal({ open: true, editing: null });
  }

  function openEdit(org: Organization) {
    setForm({
      name: org.name,
      email: org.email ?? "",
      contact_number: org.contact_number ?? "",
      contact_person_first_name: org.contact_person_first_name ?? "",
      contact_person_last_name: org.contact_person_last_name ?? "",
      city: org.city ?? "",
      state: org.state ?? "",
      zip_code: "",
      address: "",
    });
    setModal({ open: true, editing: org });
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    try {
      if (modal.editing) {
        await api.patch(`/admin/organizations/${modal.editing.id}`, form);
        toast.success("Organization updated.");
      } else {
        await api.post("/admin/organizations", form);
        toast.success("Organization created.");
      }
      setModal({ open: false });
      load();
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Save failed"));
    } finally {
      setSubmitting(false);
    }
  }

  async function remove(org: Organization) {
    if (!confirm("Delete this organization?")) return;
    try {
      await api.delete(`/admin/organizations/${org.id}`);
      toast.success("Organization deleted.");
      load();
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Delete failed"));
    }
  }

  async function resend(org: Organization) {
    try {
      await api.post(`/admin/organizations/${org.id}/resend-invite`);
      toast.success("Invitation resent.");
      load();
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Resend failed"));
    }
  }

  return (
    <div>
      <PageHeader title="Organizations" description="Super Admin organization management." action={<Button onClick={openCreate}><Plus className="h-4 w-4" /> Add Organization</Button>} />
      <Card className="overflow-hidden">
        {loading ? <Spinner /> : error ? <div className="p-4"><ErrorBox error={error} onRetry={load} /></div> : list.length === 0 ? (
          <EmptyState title="No organizations" description="Create the first customer organization." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 border-b border-slate-200">
                <tr className="text-left text-xs font-medium text-slate-500 uppercase">
                  <th className="px-4 py-3">Organization</th>
                  <th className="px-4 py-3">Contact</th>
                  <th className="px-4 py-3">Location</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Invite</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {list.map((org) => (
                  <tr key={org.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3"><div className="font-medium text-slate-900">{org.name}</div><div className="text-xs text-slate-500">{org.code}</div></td>
                    <td className="px-4 py-3 text-slate-600">{org.email}</td>
                    <td className="px-4 py-3 text-slate-600">{[org.city, org.state].filter(Boolean).join(", ") || "—"}</td>
                    <td className="px-4 py-3"><StatusBadge status={org.status} /></td>
                    <td className="px-4 py-3"><StatusBadge status={org.invitation_status} /></td>
                    <td className="px-4 py-3 text-right space-x-2">
                      <button onClick={() => resend(org)} className="text-slate-500 hover:text-blue-600"><RefreshCw className="h-4 w-4 inline" /></button>
                      <button onClick={() => openEdit(org)} className="text-slate-500 hover:text-blue-600"><Pencil className="h-4 w-4 inline" /></button>
                      <button onClick={() => remove(org)} className="text-slate-500 hover:text-red-600"><Trash2 className="h-4 w-4 inline" /></button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal open={modal.open} onClose={() => setModal({ open: false })} title={modal.editing ? "Edit Organization" : "Add Organization"}>
        <form onSubmit={onSubmit} className="space-y-3">
          <Field label="Name"><input className={inputCls} required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
          <Field label="Email"><input type="email" className={inputCls} required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Field label="Contact first name"><input className={inputCls} required value={form.contact_person_first_name} onChange={(e) => setForm({ ...form, contact_person_first_name: e.target.value })} /></Field>
            <Field label="Contact last name"><input className={inputCls} required value={form.contact_person_last_name} onChange={(e) => setForm({ ...form, contact_person_last_name: e.target.value })} /></Field>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <Field label="Phone"><input className={inputCls} value={form.contact_number} onChange={(e) => setForm({ ...form, contact_number: e.target.value })} /></Field>
            <Field label="City"><input className={inputCls} value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} /></Field>
            <Field label="State"><input className={inputCls} value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })} /></Field>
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
