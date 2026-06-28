import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { Download } from "lucide-react";
import { api, getApiErrorMessage } from "@/lib/api";
import { Button, Card, EmptyState, ErrorBox, Field, PageHeader, Spinner, inputCls } from "@/components/ui-bits";

export const Route = createFileRoute("/_authenticated/reports")({
  component: ReportsPage,
});

type Summary = {
  total_claims: number;
  passed_claims: number;
  failed_claims: number;
  pending_claims: number;
  ai_validated_claims: number;
  average_compliance_score: number;
  pass_rate: number;
  top_failing_rules: { rule_name: string; fail_count: number }[];
};

type RuleFailure = {
  rule_id: number;
  rule_code: string;
  rule_name: string;
  fail_count: number;
  pass_count: number;
  total_count: number;
  failure_rate: number;
  priority: string;
};

type ProviderPerformance = {
  provider_id: number;
  provider_name: string;
  license?: string | null;
  credential?: string | null;
  total_claims: number;
  passed_claims: number;
  failed_claims: number;
  average_compliance_score: number;
  pass_rate: number;
  most_common_failure?: string | null;
};

type StatusSummary = {
  uploaded: number;
  ocr_processed: number;
  ai_validated: number;
  reviewer_pending: number;
  passed: number;
  failed: number;
};

type Trend = {
  month: string;
  average_compliance_score: number;
  total_claims: number;
  passed_claims: number;
  failed_claims: number;
};

function ReportsPage() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [rules, setRules] = useState<RuleFailure[]>([]);
  const [providers, setProviders] = useState<ProviderPerformance[]>([]);
  const [statuses, setStatuses] = useState<StatusSummary | null>(null);
  const [trends, setTrends] = useState<Trend[]>([]);
  const [filters, setFilters] = useState({ year: "", month: "", date_from: "", date_to: "", status: "" });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  function params() {
    return Object.fromEntries(Object.entries(filters).filter(([, value]) => value));
  }

  function load() {
    setLoading(true);
    setError(null);
    Promise.all([
      api.get<Summary>("/reports/organization-summary", { params: params() }),
      api.get<RuleFailure[]>("/reports/rule-failure-analysis", { params: params() }),
      api.get<ProviderPerformance[]>("/reports/provider-performance", { params: params() }),
      api.get<StatusSummary>("/reports/claim-status-summary", { params: params() }),
      api.get<Trend[]>("/reports/compliance-score-trends", { params: params() }),
    ])
      .then(([summaryRes, ruleRes, providerRes, statusRes, trendRes]) => {
        setSummary(summaryRes.data);
        setRules(ruleRes.data);
        setProviders(providerRes.data);
        setStatuses(statusRes.data);
        setTrends(trendRes.data);
      })
      .catch((e) => setError(getApiErrorMessage(e, "Failed to load reports")))
      .finally(() => setLoading(false));
  }

  useEffect(load, []);

  return (
    <div>
      <PageHeader title="Reports" description="Compliance analytics, rule failures, and provider performance." />
      <Card className="p-4 mb-5">
        <div className="grid grid-cols-1 md:grid-cols-6 gap-3 items-end">
          <Field label="Year"><input className={inputCls} value={filters.year} onChange={(e) => setFilters({ ...filters, year: e.target.value })} /></Field>
          <Field label="Month"><input className={inputCls} value={filters.month} onChange={(e) => setFilters({ ...filters, month: e.target.value })} /></Field>
          <Field label="Date from"><input type="date" className={inputCls} value={filters.date_from} onChange={(e) => setFilters({ ...filters, date_from: e.target.value })} /></Field>
          <Field label="Date to"><input type="date" className={inputCls} value={filters.date_to} onChange={(e) => setFilters({ ...filters, date_to: e.target.value })} /></Field>
          <Field label="Status">
            <select className={inputCls} value={filters.status} onChange={(e) => setFilters({ ...filters, status: e.target.value })}>
              <option value="">All</option>
              <option value="pending">Pending</option>
              <option value="passed">Passed</option>
              <option value="failed">Failed</option>
            </select>
          </Field>
          <Button onClick={load}>Apply</Button>
        </div>
      </Card>

      {loading ? <Spinner /> : error ? <ErrorBox error={error} onRetry={load} /> : (
        <div className="space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-6 gap-4">
            <Stat label="Total" value={summary?.total_claims} />
            <Stat label="Passed" value={summary?.passed_claims} color="text-emerald-600" />
            <Stat label="Failed" value={summary?.failed_claims} color="text-red-600" />
            <Stat label="Pending" value={summary?.pending_claims} color="text-amber-600" />
            <Stat label="Avg Score" value={summary?.average_compliance_score} suffix="%" />
            <Stat label="Pass Rate" value={summary?.pass_rate} suffix="%" />
          </div>

          <ReportCard title="Organization Summary" exportPath="/reports/export/organization-summary.csv">
            {summary?.top_failing_rules.length ? (
              <Table headers={["Top Failing Rule", "Fail Count"]} rows={summary.top_failing_rules.map((row) => [row.rule_name, row.fail_count])} />
            ) : <EmptyState title="No failing rules" description="Validated claims have no failures in this filter set." />}
          </ReportCard>

          <ReportCard title="Rule Failure Analysis" exportPath="/reports/export/rule-failure-analysis.csv">
            <Table headers={["Rule", "Priority", "Pass", "Fail", "Failure Rate"]} rows={rules.map((row) => [row.rule_name, row.priority, row.pass_count, row.fail_count, `${row.failure_rate}%`])} />
          </ReportCard>

          <ReportCard title="Provider Performance" exportPath="/reports/export/provider-performance.csv">
            <Table headers={["Provider", "Credential", "Claims", "Passed", "Failed", "Avg Score", "Pass Rate", "Common Failure"]} rows={providers.map((row) => [row.provider_name, row.credential || row.license || "—", row.total_claims, row.passed_claims, row.failed_claims, `${row.average_compliance_score}%`, `${row.pass_rate}%`, row.most_common_failure || "—"])} />
          </ReportCard>

          <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
            <ReportCard title="Claim Status Summary">
              {statuses ? <Table headers={["Stage", "Count"]} rows={Object.entries(statuses).map(([key, value]) => [key.replaceAll("_", " "), value])} /> : <EmptyState title="No status data" />}
            </ReportCard>
            <ReportCard title="Compliance Score Trends">
              <Table headers={["Month", "Avg Score", "Claims", "Passed", "Failed"]} rows={trends.map((row) => [row.month, `${row.average_compliance_score}%`, row.total_claims, row.passed_claims, row.failed_claims])} />
            </ReportCard>
          </div>
        </div>
      )}
    </div>
  );
}

function ReportCard({ title, exportPath, children }: { title: string; exportPath?: string; children: React.ReactNode }) {
  return (
    <Card className="overflow-hidden">
      <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between gap-3">
        <h3 className="text-sm font-semibold text-slate-900">{title}</h3>
        {exportPath && <Button variant="secondary" onClick={() => downloadCsv(exportPath)}><Download className="h-4 w-4" /> CSV</Button>}
      </div>
      <div>{children}</div>
    </Card>
  );
}

function Table({ headers, rows }: { headers: string[]; rows: Array<Array<string | number>> }) {
  if (rows.length === 0) return <EmptyState title="No data" />;
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead className="bg-slate-50 border-b border-slate-200">
          <tr>{headers.map((header) => <th key={header} className="px-4 py-3 text-left text-xs font-medium text-slate-500 uppercase">{header}</th>)}</tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {rows.map((row, index) => <tr key={index}>{row.map((cell, cellIndex) => <td key={cellIndex} className="px-4 py-3 text-slate-700">{cell}</td>)}</tr>)}
        </tbody>
      </table>
    </div>
  );
}

function Stat({ label, value, suffix = "", color = "text-slate-900" }: { label: string; value?: number; suffix?: string; color?: string }) {
  return (
    <Card className="p-5">
      <div className="text-xs font-medium text-slate-500 uppercase">{label}</div>
      <div className={`text-2xl font-semibold mt-2 ${color}`}>{value == null ? "—" : `${value}${suffix}`}</div>
    </Card>
  );
}

async function downloadCsv(path: string) {
  const response = await api.get(path, { responseType: "blob" });
  const url = window.URL.createObjectURL(response.data);
  const link = document.createElement("a");
  link.href = url;
  link.download = path.split("/").pop() || "report.csv";
  link.click();
  window.URL.revokeObjectURL(url);
}
