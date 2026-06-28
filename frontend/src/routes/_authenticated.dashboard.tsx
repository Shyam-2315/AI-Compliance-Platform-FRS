import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { api, getApiErrorMessage } from "@/lib/api";
import { Card, ErrorBox, PageHeader, Spinner } from "@/components/ui-bits";
import { FileText, CheckCircle2, XCircle, Clock, Gauge, Users, UserRound } from "lucide-react";

export const Route = createFileRoute("/_authenticated/dashboard")({
  component: DashboardPage,
});

type Summary = {
  total_claims?: number;
  passed_claims?: number;
  failed_claims?: number;
  pending_claims?: number;
  average_compliance_score?: number;
  total_providers?: number;
  total_patients?: number;
};

const items = [
  { key: "total_claims", label: "Total Claims", icon: FileText, color: "from-blue-500 to-blue-600" },
  { key: "passed_claims", label: "Passed Claims", icon: CheckCircle2, color: "from-emerald-500 to-teal-600" },
  { key: "failed_claims", label: "Failed Claims", icon: XCircle, color: "from-red-500 to-rose-600" },
  { key: "pending_claims", label: "Pending Claims", icon: Clock, color: "from-amber-500 to-orange-500" },
  { key: "average_compliance_score", label: "Avg Compliance Score", icon: Gauge, color: "from-indigo-500 to-purple-600", suffix: "%" },
  { key: "total_providers", label: "Total Providers", icon: Users, color: "from-slate-600 to-slate-800" },
  { key: "total_patients", label: "Total Patients", icon: UserRound, color: "from-teal-500 to-cyan-600" },
] as const;

function DashboardPage() {
  const [data, setData] = useState<Summary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  function load() {
    setLoading(true);
    setError(null);
    api
      .get<Summary>("/dashboard/summary")
      .then((res) => setData(res.data))
      .catch((e) => setError(getApiErrorMessage(e, "Failed to load dashboard")))
      .finally(() => setLoading(false));
  }
  useEffect(load, []);

  return (
    <div>
      <PageHeader title="Dashboard" description="Healthcare compliance overview and audit readiness metrics." />
      {loading ? (
        <Spinner />
      ) : error ? (
        <ErrorBox error={error} onRetry={load} />
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {items.map((it) => {
            const Icon = it.icon;
            const raw = data?.[it.key as keyof Summary];
            const val = raw === undefined || raw === null ? "—" : `${raw}${"suffix" in it ? it.suffix : ""}`;
            return (
              <Card key={it.key} className="p-5">
                <div className="flex items-start justify-between">
                  <div>
                    <div className="text-xs font-medium text-slate-500 uppercase tracking-wider">{it.label}</div>
                    <div className="text-3xl font-semibold text-slate-900 mt-2">{val}</div>
                  </div>
                  <div className={`h-10 w-10 rounded-lg bg-gradient-to-br ${it.color} flex items-center justify-center text-white shadow-sm`}>
                    <Icon className="h-5 w-5" />
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      <div className="mt-8 grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card className="p-6">
          <h3 className="text-sm font-semibold text-slate-900">AI Audit Readiness</h3>
          <p className="text-xs text-slate-500 mt-1">Real-time compliance pulse across active claims</p>
          <div className="mt-4 h-2 bg-slate-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-blue-500 via-teal-500 to-emerald-500 transition-all"
              style={{ width: `${Math.min(100, Math.max(0, data?.average_compliance_score ?? 0))}%` }}
            />
          </div>
          <div className="mt-2 text-xs text-slate-500">
            Score: <span className="font-medium text-slate-900">{data?.average_compliance_score ?? 0}%</span>
          </div>
        </Card>
        <Card className="p-6">
          <h3 className="text-sm font-semibold text-slate-900">Rule Engine Status</h3>
          <p className="text-xs text-slate-500 mt-1">Documentation validation pipeline</p>
          <ul className="mt-4 space-y-2 text-sm">
            <li className="flex items-center justify-between"><span className="text-slate-600">OCR Pipeline</span><span className="text-emerald-600 font-medium">Online</span></li>
            <li className="flex items-center justify-between"><span className="text-slate-600">AI Validator</span><span className="text-emerald-600 font-medium">Online</span></li>
            <li className="flex items-center justify-between"><span className="text-slate-600">Reviewer Queue</span><span className="text-amber-600 font-medium">{data?.pending_claims ?? 0} pending</span></li>
          </ul>
        </Card>
      </div>
    </div>
  );
}
