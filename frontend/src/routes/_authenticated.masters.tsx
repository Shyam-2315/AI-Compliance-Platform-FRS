import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useMemo, useState, type FormEvent } from "react";
import { Download, FileDown, Pencil, Plus, Trash2, Upload } from "lucide-react";
import { toast } from "sonner";
import { api, getApiErrorMessage } from "@/lib/api";
import { Button, Card, EmptyState, ErrorBox, Field, Modal, PageHeader, Spinner, StatusBadge, inputCls } from "@/components/ui-bits";

export const Route = createFileRoute("/_authenticated/masters")({
  component: MastersPage,
});

type BhsRecord = {
  id: number;
  bhs_id: string;
  service_category: string;
  service: string;
  proc_code: string;
  mod1?: string | null;
  mod2?: string | null;
  mod3?: string | null;
  mod4?: string | null;
  allowed_places_of_service: string;
  icd10: string;
  status: string;
};

type CptCredential = {
  id: number;
  license: string;
  cpt_code: string;
  service_description: string;
  status: string;
};

const emptyBhs = {
  bhs_id: "",
  service_category: "",
  service: "",
  proc_code: "",
  mod1: "",
  mod2: "",
  mod3: "",
  mod4: "",
  allowed_places_of_service: "",
  icd10: "",
  status: "ACTIVE",
};

const emptyCpt = {
  license: "",
  cpt_code: "",
  service_description: "",
  status: "ACTIVE",
};

function MastersPage() {
  const [tab, setTab] = useState<"bhs" | "cpt">("bhs");

  return (
    <div className="space-y-5">
      <PageHeader title="Masters" description="Global reference data used by compliance validation." />
      <div className="inline-flex rounded-lg border border-slate-200 bg-white p-1">
        <button onClick={() => setTab("bhs")} className={tabClass(tab === "bhs")}>BHS Matrix</button>
        <button onClick={() => setTab("cpt")} className={tabClass(tab === "cpt")}>CPT to Credential</button>
      </div>
      {tab === "bhs" ? <BhsMatrixTab /> : <CptCredentialsTab />}
    </div>
  );
}

function BhsMatrixTab() {
  const [records, setRecords] = useState<BhsRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [keyword, setKeyword] = useState("");
  const [status, setStatus] = useState("");
  const [modal, setModal] = useState<{ open: boolean; editing?: BhsRecord | null }>({ open: false });
  const [form, setForm] = useState(emptyBhs);
  const [submitting, setSubmitting] = useState(false);
  const [importing, setImporting] = useState(false);

  function load() {
    setLoading(true);
    setError(null);
    api.get<BhsRecord[]>("/masters/bhs-matrix", { params: compactParams({ keyword, status }) })
      .then((res) => setRecords(res.data))
      .catch((err) => setError(getApiErrorMessage(err, "Failed to load BHS Matrix")))
      .finally(() => setLoading(false));
  }

  useEffect(load, [keyword, status]);

  function openCreate() {
    setForm(emptyBhs);
    setModal({ open: true, editing: null });
  }

  function openEdit(record: BhsRecord) {
    setForm({
      bhs_id: record.bhs_id,
      service_category: record.service_category,
      service: record.service,
      proc_code: record.proc_code,
      mod1: record.mod1 ?? "",
      mod2: record.mod2 ?? "",
      mod3: record.mod3 ?? "",
      mod4: record.mod4 ?? "",
      allowed_places_of_service: record.allowed_places_of_service,
      icd10: record.icd10,
      status: record.status,
    });
    setModal({ open: true, editing: record });
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    try {
      if (modal.editing) {
        await api.patch(`/masters/bhs-matrix/${modal.editing.id}`, form);
        toast.success("BHS Matrix record updated.");
      } else {
        await api.post("/masters/bhs-matrix", form);
        toast.success("BHS Matrix record created.");
      }
      setModal({ open: false });
      load();
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Save failed"));
    } finally {
      setSubmitting(false);
    }
  }

  async function remove(record: BhsRecord) {
    if (!confirm("Delete this BHS Matrix record?")) return;
    try {
      await api.delete(`/masters/bhs-matrix/${record.id}`);
      toast.success("BHS Matrix record deleted.");
      load();
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Delete failed"));
    }
  }

  async function importFile(file?: File) {
    if (!file) return;
    setImporting(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const { data } = await api.post("/masters/bhs-matrix/import", formData, { headers: { "Content-Type": "multipart/form-data" } });
      toast.success(`Imported ${data.imported_rows}; failed ${data.failed_rows}.`);
      load();
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Import failed"));
    } finally {
      setImporting(false);
    }
  }

  return (
    <div className="space-y-4">
      <Toolbar
        keyword={keyword}
        onKeyword={setKeyword}
        status={status}
        onStatus={setStatus}
        onCreate={openCreate}
        onImport={importFile}
        importing={importing}
        exportPath="/masters/bhs-matrix/export"
        samplePath="/masters/bhs-matrix/sample-file"
      />
      <Card className="overflow-hidden">
        {loading ? <Spinner /> : error ? <div className="p-4"><ErrorBox error={error} onRetry={load} /></div> : records.length === 0 ? (
          <EmptyState title="No BHS Matrix records" description="Add or import records to enable master-data validation." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3 text-left">BHS ID</th>
                  <th className="px-4 py-3 text-left">Service</th>
                  <th className="px-4 py-3 text-left">Proc-Code</th>
                  <th className="px-4 py-3 text-left">Modifiers</th>
                  <th className="px-4 py-3 text-left">POS</th>
                  <th className="px-4 py-3 text-left">ICD-10</th>
                  <th className="px-4 py-3 text-left">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {records.map((record) => (
                  <tr key={record.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-mono text-xs">{record.bhs_id}</td>
                    <td className="px-4 py-3"><div className="font-medium text-slate-900">{record.service}</div><div className="text-xs text-slate-500">{record.service_category}</div></td>
                    <td className="px-4 py-3 font-mono">{record.proc_code}</td>
                    <td className="px-4 py-3 text-slate-600">{[record.mod1, record.mod2, record.mod3, record.mod4].filter(Boolean).join(", ") || "—"}</td>
                    <td className="px-4 py-3">{record.allowed_places_of_service}</td>
                    <td className="px-4 py-3 font-mono">{record.icd10}</td>
                    <td className="px-4 py-3"><StatusBadge status={record.status} /></td>
                    <td className="px-4 py-3 text-right space-x-2">
                      <button onClick={() => openEdit(record)} className="text-slate-500 hover:text-blue-600"><Pencil className="h-4 w-4 inline" /></button>
                      <button onClick={() => remove(record)} className="text-slate-500 hover:text-red-600"><Trash2 className="h-4 w-4 inline" /></button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
      <Modal open={modal.open} onClose={() => setModal({ open: false })} title={modal.editing ? "Edit BHS Matrix Record" : "Add BHS Matrix Record"}>
        <form onSubmit={onSubmit} className="space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <TextField label="BHS ID" value={form.bhs_id} onChange={(value) => setForm({ ...form, bhs_id: value })} />
            <TextField label="Proc-Code" value={form.proc_code} onChange={(value) => setForm({ ...form, proc_code: value })} />
          </div>
          <TextField label="Service Category" value={form.service_category} onChange={(value) => setForm({ ...form, service_category: value })} />
          <TextField label="Service" value={form.service} onChange={(value) => setForm({ ...form, service: value })} />
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {(["mod1", "mod2", "mod3", "mod4"] as const).map((key) => (
              <TextField key={key} label={key.toUpperCase()} value={form[key]} required={false} onChange={(value) => setForm({ ...form, [key]: value })} />
            ))}
          </div>
          <TextField label="Places of Service Allowed" value={form.allowed_places_of_service} onChange={(value) => setForm({ ...form, allowed_places_of_service: value })} />
          <TextField label="ICD-10" value={form.icd10} onChange={(value) => setForm({ ...form, icd10: value })} />
          <StatusField value={form.status} onChange={(value) => setForm({ ...form, status: value })} />
          <ModalActions submitting={submitting} onCancel={() => setModal({ open: false })} />
        </form>
      </Modal>
    </div>
  );
}

function CptCredentialsTab() {
  const [records, setRecords] = useState<CptCredential[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [keyword, setKeyword] = useState("");
  const [license, setLicense] = useState("");
  const [status, setStatus] = useState("");
  const [modal, setModal] = useState<{ open: boolean; editing?: CptCredential | null }>({ open: false });
  const [form, setForm] = useState(emptyCpt);
  const [submitting, setSubmitting] = useState(false);
  const [importing, setImporting] = useState(false);

  const licenses = useMemo(() => Array.from(new Set(records.map((record) => record.license))).sort(), [records]);

  function load() {
    setLoading(true);
    setError(null);
    api.get<CptCredential[]>("/masters/cpt-credentials", { params: compactParams({ keyword, license, status }) })
      .then((res) => setRecords(res.data))
      .catch((err) => setError(getApiErrorMessage(err, "Failed to load CPT credentials")))
      .finally(() => setLoading(false));
  }

  useEffect(load, [keyword, license, status]);

  function openCreate() {
    setForm(emptyCpt);
    setModal({ open: true, editing: null });
  }

  function openEdit(record: CptCredential) {
    setForm({
      license: record.license,
      cpt_code: record.cpt_code,
      service_description: record.service_description,
      status: record.status,
    });
    setModal({ open: true, editing: record });
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    try {
      if (modal.editing) {
        await api.patch(`/masters/cpt-credentials/${modal.editing.id}`, form);
        toast.success("CPT credential mapping updated.");
      } else {
        await api.post("/masters/cpt-credentials", form);
        toast.success("CPT credential mapping created.");
      }
      setModal({ open: false });
      load();
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Save failed"));
    } finally {
      setSubmitting(false);
    }
  }

  async function remove(record: CptCredential) {
    if (!confirm("Delete this CPT credential mapping?")) return;
    try {
      await api.delete(`/masters/cpt-credentials/${record.id}`);
      toast.success("CPT credential mapping deleted.");
      load();
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Delete failed"));
    }
  }

  async function importFile(file?: File) {
    if (!file) return;
    setImporting(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const { data } = await api.post("/masters/cpt-credentials/import", formData, { headers: { "Content-Type": "multipart/form-data" } });
      toast.success(`Imported ${data.imported_rows}; failed ${data.failed_rows}.`);
      load();
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Import failed"));
    } finally {
      setImporting(false);
    }
  }

  return (
    <div className="space-y-4">
      <Toolbar
        keyword={keyword}
        onKeyword={setKeyword}
        status={status}
        onStatus={setStatus}
        license={license}
        licenses={licenses}
        onLicense={setLicense}
        onCreate={openCreate}
        onImport={importFile}
        importing={importing}
        exportPath="/masters/cpt-credentials/export"
        samplePath="/masters/cpt-credentials/sample-file"
      />
      <Card className="overflow-hidden">
        {loading ? <Spinner /> : error ? <div className="p-4"><ErrorBox error={error} onRetry={load} /></div> : records.length === 0 ? (
          <EmptyState title="No CPT credential mappings" description="Add mappings to validate provider credentials from master data." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3 text-left">License</th>
                  <th className="px-4 py-3 text-left">CPT Code</th>
                  <th className="px-4 py-3 text-left">Service Description</th>
                  <th className="px-4 py-3 text-left">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {records.map((record) => (
                  <tr key={record.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-medium text-slate-900">{record.license}</td>
                    <td className="px-4 py-3 font-mono">{record.cpt_code}</td>
                    <td className="px-4 py-3 text-slate-600">{record.service_description}</td>
                    <td className="px-4 py-3"><StatusBadge status={record.status} /></td>
                    <td className="px-4 py-3 text-right space-x-2">
                      <button onClick={() => openEdit(record)} className="text-slate-500 hover:text-blue-600"><Pencil className="h-4 w-4 inline" /></button>
                      <button onClick={() => remove(record)} className="text-slate-500 hover:text-red-600"><Trash2 className="h-4 w-4 inline" /></button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
      <Modal open={modal.open} onClose={() => setModal({ open: false })} title={modal.editing ? "Edit CPT Credential Mapping" : "Add CPT Credential Mapping"}>
        <form onSubmit={onSubmit} className="space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <TextField label="License" value={form.license} onChange={(value) => setForm({ ...form, license: value })} />
            <TextField label="CPT Code" value={form.cpt_code} onChange={(value) => setForm({ ...form, cpt_code: value })} />
          </div>
          <TextField label="Service Description" value={form.service_description} onChange={(value) => setForm({ ...form, service_description: value })} />
          <StatusField value={form.status} onChange={(value) => setForm({ ...form, status: value })} />
          <ModalActions submitting={submitting} onCancel={() => setModal({ open: false })} />
        </form>
      </Modal>
    </div>
  );
}

function Toolbar({
  keyword,
  onKeyword,
  status,
  onStatus,
  license,
  licenses,
  onLicense,
  onCreate,
  onImport,
  importing,
  exportPath,
  samplePath,
}: {
  keyword: string;
  onKeyword: (value: string) => void;
  status: string;
  onStatus: (value: string) => void;
  license?: string;
  licenses?: string[];
  onLicense?: (value: string) => void;
  onCreate: () => void;
  onImport: (file?: File) => void;
  importing: boolean;
  exportPath: string;
  samplePath: string;
}) {
  return (
    <Card className="p-4">
      <div className="grid grid-cols-1 lg:grid-cols-[1fr_auto] gap-3">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <input className={inputCls} placeholder="Search" value={keyword} onChange={(event) => onKeyword(event.target.value)} />
          {onLicense ? (
            <select className={inputCls} value={license} onChange={(event) => onLicense(event.target.value)}>
              <option value="">All licenses</option>
              {(licenses ?? []).map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
          ) : <div />}
          <select className={inputCls} value={status} onChange={(event) => onStatus(event.target.value)}>
            <option value="">All statuses</option>
            <option value="ACTIVE">ACTIVE</option>
            <option value="INACTIVE">INACTIVE</option>
          </select>
        </div>
        <div className="flex flex-wrap justify-end gap-2">
          <label className="inline-flex items-center justify-center gap-1.5 rounded-md border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50 cursor-pointer">
            <Upload className="h-4 w-4" /> {importing ? "Importing..." : "Import CSV"}
            <input type="file" accept=".csv,text/csv" className="hidden" disabled={importing} onChange={(event) => onImport(event.target.files?.[0])} />
          </label>
          <Button type="button" variant="secondary" onClick={() => downloadFile(exportPath, "masters_export.csv")}><Download className="h-4 w-4" /> Export</Button>
          <Button type="button" variant="secondary" onClick={() => downloadFile(samplePath, "masters_sample.csv")}><FileDown className="h-4 w-4" /> Sample</Button>
          <Button type="button" onClick={onCreate}><Plus className="h-4 w-4" /> Add</Button>
        </div>
      </div>
    </Card>
  );
}

function TextField({ label, value, onChange, required = true }: { label: string; value: string; onChange: (value: string) => void; required?: boolean }) {
  return (
    <Field label={label}>
      <input className={inputCls} required={required} value={value} onChange={(event) => onChange(event.target.value)} />
    </Field>
  );
}

function StatusField({ value, onChange }: { value: string; onChange: (value: string) => void }) {
  return (
    <Field label="Status">
      <select className={inputCls} value={value} onChange={(event) => onChange(event.target.value)}>
        <option value="ACTIVE">ACTIVE</option>
        <option value="INACTIVE">INACTIVE</option>
      </select>
    </Field>
  );
}

function ModalActions({ submitting, onCancel }: { submitting: boolean; onCancel: () => void }) {
  return (
    <div className="flex justify-end gap-2 pt-3">
      <Button type="button" variant="secondary" onClick={onCancel}>Cancel</Button>
      <Button type="submit" disabled={submitting}>{submitting ? "Saving..." : "Save"}</Button>
    </div>
  );
}

function compactParams(values: Record<string, string | undefined>) {
  return Object.fromEntries(Object.entries(values).filter(([, value]) => value));
}

function tabClass(active: boolean) {
  return `rounded-md px-4 py-2 text-sm font-medium ${active ? "bg-blue-600 text-white shadow-sm" : "text-slate-600 hover:bg-slate-50"}`;
}

async function downloadFile(path: string, filename: string) {
  const response = await api.get(path, { responseType: "blob" });
  const url = window.URL.createObjectURL(response.data);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  window.URL.revokeObjectURL(url);
}
