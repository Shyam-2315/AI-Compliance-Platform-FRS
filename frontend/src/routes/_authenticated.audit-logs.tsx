import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { Download } from "lucide-react";
import { api, getApiErrorMessage } from "@/lib/api";
import { Button, Card, EmptyState, ErrorBox, Field, PageHeader, Spinner, StatusBadge, inputCls } from "@/components/ui-bits";

export const Route = createFileRoute("/_authenticated/audit-logs")({
  component: AuditLogsPage,
});

type AuditLog = {
  id: number;
  actor_email?: string | null;
  action: string;
  module?: string | null;
  details?: string | null;
  ip_address?: string | null;
  created_at: string;
};

function AuditLogsPage() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [filters, setFilters] = useState({
    search: "",
    module: "",
    action: "",
    user: "",
    date_from: "",
    date_to: "",
    skip: "0",
    limit: "50",
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  function params() {
    return Object.fromEntries(Object.entries(filters).filter(([, value]) => value));
  }

  function load() {
    setLoading(true);
    setError(null);
    api.get<AuditLog[]>("/audit-logs", { params: params() })
      .then((res) => setLogs(res.data))
      .catch((err) => setError(getApiErrorMessage(err, "Failed to load audit logs")))
      .finally(() => setLoading(false));
  }

  useEffect(load, []);

  return (
    <div>
      <PageHeader
        title="Audit Logs"
        description="Platform and organization activity trail."
        action={<Button variant="secondary" onClick={() => downloadCsv(params())}><Download className="h-4 w-4" /> Export CSV</Button>}
      />
      <Card className="p-4 mb-4">
        <div className="grid grid-cols-1 md:grid-cols-4 xl:grid-cols-8 gap-3 items-end">
          <Field label="Search"><input className={inputCls} value={filters.search} onChange={(e) => setFilters({ ...filters, search: e.target.value })} /></Field>
          <Field label="Module"><input className={inputCls} value={filters.module} onChange={(e) => setFilters({ ...filters, module: e.target.value.toUpperCase() })} /></Field>
          <Field label="Action"><input className={inputCls} value={filters.action} onChange={(e) => setFilters({ ...filters, action: e.target.value })} /></Field>
          <Field label="User"><input className={inputCls} value={filters.user} onChange={(e) => setFilters({ ...filters, user: e.target.value })} /></Field>
          <Field label="From"><input type="datetime-local" className={inputCls} value={filters.date_from} onChange={(e) => setFilters({ ...filters, date_from: e.target.value })} /></Field>
          <Field label="To"><input type="datetime-local" className={inputCls} value={filters.date_to} onChange={(e) => setFilters({ ...filters, date_to: e.target.value })} /></Field>
          <Field label="Limit"><input className={inputCls} value={filters.limit} onChange={(e) => setFilters({ ...filters, limit: e.target.value })} /></Field>
          <Button onClick={load}>Apply</Button>
        </div>
      </Card>
      <Card className="overflow-hidden">
        {loading ? <Spinner /> : error ? <div className="p-4"><ErrorBox error={error} onRetry={load} /></div> : logs.length === 0 ? (
          <EmptyState title="No audit logs" />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 border-b border-slate-200">
                <tr className="text-left text-xs text-slate-500 uppercase">
                  <th className="px-4 py-3">Timestamp</th>
                  <th className="px-4 py-3">Actor</th>
                  <th className="px-4 py-3">Module</th>
                  <th className="px-4 py-3">Action</th>
                  <th className="px-4 py-3">IP</th>
                  <th className="px-4 py-3">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {logs.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 text-slate-600 whitespace-nowrap">{new Date(log.created_at).toLocaleString()}</td>
                    <td className="px-4 py-3 text-slate-700">{log.actor_email || "—"}</td>
                    <td className="px-4 py-3"><StatusBadge status={log.module || "—"} /></td>
                    <td className="px-4 py-3 font-medium text-slate-900">{log.action}</td>
                    <td className="px-4 py-3 text-slate-600">{log.ip_address || "—"}</td>
                    <td className="px-4 py-3 text-slate-600">{log.details || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}

async function downloadCsv(params: Record<string, string>) {
  const response = await api.get("/audit-logs/export.csv", { params, responseType: "blob" });
  const url = window.URL.createObjectURL(response.data);
  const link = document.createElement("a");
  link.href = url;
  link.download = "audit_logs.csv";
  link.click();
  window.URL.revokeObjectURL(url);
}
