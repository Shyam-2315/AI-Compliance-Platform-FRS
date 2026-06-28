import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useMemo, useState, type FormEvent } from "react";
import { toast } from "sonner";
import { api, getApiErrorMessage } from "@/lib/api";
import { Button, Card, EmptyState, ErrorBox, Field, PageHeader, Spinner, StatusBadge, inputCls } from "@/components/ui-bits";
import { ArrowLeft, Upload, Sparkles, CheckCircle2, XCircle, FileCheck } from "lucide-react";

export const Route = createFileRoute("/_authenticated/claims/$claimId")({
  component: ClaimDetailPage,
});

type RuleResult = {
  id?: number;
  rule_id?: number;
  rule_code?: string;
  rule_name?: string;
  status?: string;
  priority?: string;
  score_awarded?: number;
  evidence?: string | null;
  failure_reason?: string | null;
  recommendation?: string | null;
  message?: string;
};

type DocumentRead = {
  id: number;
  document_type: string;
  original_filename: string;
  stored_filename: string;
  ocr_status?: string | null;
  ocr_confidence?: number | null;
  extraction_source?: string | null;
  ocr_error?: string | null;
};

type Claim = {
  id: number;
  provider_id: number;
  patient_id: number;
  claim_number: string;
  created_at?: string;
  status: string;
  ai_status: string;
  review_status: string;
  compliance_score?: number | null;
  documents?: DocumentRead[];
  rule_results?: RuleResult[];
};

type ValidationSummary = {
  claim_id: number;
  status: string;
  ai_status: string;
  review_status: string;
  compliance_score: number;
  extracted_fields?: Record<string, unknown>;
  passed_rules?: RuleResult[];
  failed_rules?: RuleResult[];
  results?: RuleResult[];
};

type AIFindings = {
  summary: string;
  red_flags: string[];
  missing_documentation: string[];
  compliance_risks: string[];
  recommended_actions: string[];
  confidence_score: number;
  generated_at: string;
};

type Provider = { id: number; name: string };
type Patient = { id: number; first_name: string; last_name: string };

const DOC_TYPES = ["treatment_plan", "progress_note", "dla20", "claim_billing"];

function ClaimDetailPage() {
  const { claimId } = Route.useParams();
  const [claim, setClaim] = useState<Claim | null>(null);
  const [providers, setProviders] = useState<Provider[]>([]);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [docType, setDocType] = useState(DOC_TYPES[0]);
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadMsg, setUploadMsg] = useState<string | null>(null);

  const [validating, setValidating] = useState(false);
  const [validation, setValidation] = useState<ValidationSummary | null>(null);
  const [findings, setFindings] = useState<AIFindings | null>(null);

  const [decision, setDecision] = useState("APPROVED");
  const [notes, setNotes] = useState("");
  const [submittingReview, setSubmittingReview] = useState(false);
  const [reviewMsg, setReviewMsg] = useState<string | null>(null);

  const providerName = useMemo(() => providers.find((provider) => provider.id === claim?.provider_id)?.name, [providers, claim?.provider_id]);
  const patientName = useMemo(() => {
    const patient = patients.find((item) => item.id === claim?.patient_id);
    return patient ? `${patient.first_name} ${patient.last_name}` : undefined;
  }, [patients, claim?.patient_id]);

  function load() {
    setLoading(true);
    setError(null);
    Promise.all([
      api.get<Claim>(`/claims/${claimId}`),
      api.get<Provider[]>("/providers"),
      api.get<Patient[]>("/patients"),
      api.get<AIFindings>(`/claims/${claimId}/ai-findings`).catch(() => ({ data: null })),
    ])
      .then(([claimRes, providersRes, patientsRes, findingsRes]) => {
        setClaim(claimRes.data);
        setProviders(providersRes.data);
        setPatients(patientsRes.data);
        setFindings(findingsRes.data);
      })
      .catch((e) => setError(getApiErrorMessage(e, "Failed to load claim")))
      .finally(() => setLoading(false));
  }

  useEffect(load, [claimId]);

  async function onUpload(e: FormEvent) {
    e.preventDefault();
    if (!file) return;
    setUploading(true);
    setUploadMsg(null);
    try {
      const formData = new FormData();
      formData.append("document_type", docType);
      formData.append("file", file);

      await api.post(`/claims/${claimId}/documents`, formData, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      });
      setFile(null);
      setUploadMsg("Document uploaded successfully.");
      toast.success("Document uploaded.");
      load();
    } catch (e) {
      toast.error(getApiErrorMessage(e, "Upload failed"));
    } finally {
      setUploading(false);
    }
  }

  async function onValidate() {
    setValidating(true);
    try {
      const { data } = await api.post<ValidationSummary>(`/claims/${claimId}/validate`);
      setValidation(data);
      toast.success("Claim validation completed.");
      load();
    } catch (e) {
      toast.error(getApiErrorMessage(e, "Validation failed"));
    } finally {
      setValidating(false);
    }
  }

  async function onReview(e: FormEvent) {
    e.preventDefault();
    setSubmittingReview(true);
    setReviewMsg(null);
    try {
      await api.post(`/claims/${claimId}/review`, {
        decision: decision.toLowerCase(),
        notes,
      });
      setReviewMsg("Review submitted successfully.");
      toast.success("Reviewer decision submitted.");
      setValidation(null);
      load();
    } catch (e) {
      toast.error(getApiErrorMessage(e, "Review failed"));
    } finally {
      setSubmittingReview(false);
    }
  }

  if (loading) return <Spinner />;
  if (error) return <ErrorBox error={error} onRetry={load} />;
  if (!claim) return null;

  const rules = validation?.results ?? claim.rule_results ?? [];
  const passedRules = validation?.passed_rules?.length ?? rules.filter((rule) => rule.status === "PASS").length;
  const failedRules = validation?.failed_rules?.length ?? rules.filter((rule) => rule.status === "FAIL").length;
  const score = validation?.compliance_score ?? claim.compliance_score ?? 0;
  const scoreColor = score >= 80 ? "from-emerald-500 to-teal-500" : score >= 50 ? "from-amber-500 to-orange-500" : "from-red-500 to-rose-500";

  return (
    <div className="space-y-6">
      <div>
        <Link to="/claims" className="text-sm text-slate-500 hover:text-slate-900 inline-flex items-center gap-1 mb-2">
          <ArrowLeft className="h-4 w-4" /> Back to claims
        </Link>
        <PageHeader title="Claim Detail" description="Document upload, AI validation, and reviewer decision." />
      </div>

      <Card className="p-6">
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
          <Info label="Claim ID" value={`#${claim.id}`} mono />
          <Info label="Provider" value={providerName || `Provider #${claim.provider_id}`} />
          <Info label="Patient" value={patientName || `Patient #${claim.patient_id}`} />
          <Info label="Claim Date" value={claim.created_at?.slice(0, 10) || "—"} />
          <div>
            <div className="text-xs font-medium text-slate-500 uppercase">AI Status</div>
            <div className="mt-1"><StatusBadge status={validation?.ai_status || claim.ai_status} /></div>
          </div>
          <div>
            <div className="text-xs font-medium text-slate-500 uppercase">Review</div>
            <div className="mt-1"><StatusBadge status={validation?.review_status || claim.review_status} /></div>
          </div>
        </div>
        <div className="mt-6">
          <div className="flex items-center justify-between mb-2">
            <div className="text-sm font-medium text-slate-700">Compliance Score</div>
            <div className="text-2xl font-semibold text-slate-900">{score}%</div>
          </div>
          <div className="h-3 bg-slate-100 rounded-full overflow-hidden">
            <div className={`h-full bg-gradient-to-r ${scoreColor}`} style={{ width: `${Math.min(100, Math.max(0, score))}%` }} />
          </div>
        </div>
      </Card>

      <Card className="p-6">
        <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2"><Upload className="h-4 w-4 text-blue-600" /> Document Upload</h3>
        <form onSubmit={onUpload} className="mt-4 grid grid-cols-1 md:grid-cols-[1fr_200px_auto] gap-3 items-end">
          <Field label="File">
            <input type="file" accept=".txt,.pdf,.png,.jpg,.jpeg,.tif,.tiff,.bmp" className={inputCls} onChange={(e) => setFile(e.target.files?.[0] || null)} required />
          </Field>
          <Field label="Document type">
            <select className={inputCls} value={docType} onChange={(e) => setDocType(e.target.value)}>
              {DOC_TYPES.map((type) => <option key={type} value={type}>{type.replaceAll("_", " ")}</option>)}
            </select>
          </Field>
          <Button type="submit" disabled={uploading || !file}>{uploading ? "Uploading..." : "Upload"}</Button>
        </form>
        {uploadMsg && <div className="mt-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 text-sm px-3 py-2">{uploadMsg}</div>}

        <div className="mt-5">
          <div className="text-sm font-medium text-slate-700 mb-2">Uploaded Documents</div>
          {!claim.documents || claim.documents.length === 0 ? (
            <div className="text-xs text-slate-500 bg-slate-50 border border-slate-200 rounded-lg p-4">No documents uploaded yet.</div>
          ) : (
            <ul className="divide-y divide-slate-100 border border-slate-200 rounded-lg">
              {claim.documents.map((document) => (
                <li key={document.id} className="px-4 py-3 flex items-center justify-between gap-3 text-sm">
                  <div className="flex items-center gap-2 min-w-0">
                    <FileCheck className="h-4 w-4 text-teal-600 shrink-0" />
                    <span className="text-slate-700 truncate">{document.original_filename}</span>
                  </div>
                  <span className="text-xs text-slate-500 whitespace-nowrap">{document.document_type}</span>
                  <div className="flex items-center gap-2 whitespace-nowrap">
                    <StatusBadge status={document.ocr_status} />
                    <span className="text-xs text-slate-500">{document.extraction_source || "—"}</span>
                    {document.ocr_confidence != null && <span className="text-xs text-slate-500">{Math.round(document.ocr_confidence * 100)}%</span>}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </Card>

      <Card className="p-6">
        <h3 className="text-base font-semibold text-slate-900">AI Findings</h3>
        {!findings ? (
          <EmptyState title="No AI findings yet" description="Run validation to generate deterministic AI findings." />
        ) : (
          <div className="mt-4 space-y-4 text-sm">
            <div className="rounded-lg border border-blue-200 bg-blue-50 p-4 text-blue-900">{findings.summary}</div>
            <FindingList title="Red Flags" items={findings.red_flags} tone="red" />
            <FindingList title="Missing Documentation" items={findings.missing_documentation} tone="amber" />
            <FindingList title="Compliance Risks" items={findings.compliance_risks} tone="red" />
            <FindingList title="Recommended Actions" items={findings.recommended_actions} tone="blue" />
            <div className="text-xs text-slate-500">Confidence: {Math.round(findings.confidence_score * 100)}% • Generated {new Date(findings.generated_at).toLocaleString()}</div>
          </div>
        )}
      </Card>

      <Card className="p-6">
        <div className="flex items-center justify-between gap-3">
          <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2"><Sparkles className="h-4 w-4 text-blue-600" /> AI Validation</h3>
          <Button onClick={onValidate} disabled={validating}>{validating ? "Validating..." : "Validate Claim"}</Button>
        </div>

        {validation?.extracted_fields && Object.keys(validation.extracted_fields).length > 0 && (
          <div className="mt-5">
            <div className="text-sm font-medium text-slate-700 mb-2">Extracted Fields</div>
            <div className="bg-slate-50 border border-slate-200 rounded-lg p-4 grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
              {Object.entries(validation.extracted_fields).map(([key, value]) => (
                <div key={key}>
                  <div className="text-xs text-slate-500 uppercase">{key.replaceAll("_", " ")}</div>
                  <div className="text-slate-800 mt-0.5 break-words">{typeof value === "object" ? JSON.stringify(value) : String(value ?? "—")}</div>
                </div>
              ))}
            </div>
          </div>
        )}

        <div className="mt-5 grid grid-cols-2 gap-3">
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4">
            <div className="text-xs text-emerald-700 font-medium uppercase">Passed Rules</div>
            <div className="text-2xl font-semibold text-emerald-700 mt-1">{passedRules}</div>
          </div>
          <div className="rounded-lg border border-red-200 bg-red-50 p-4">
            <div className="text-xs text-red-700 font-medium uppercase">Failed Rules</div>
            <div className="text-2xl font-semibold text-red-700 mt-1">{failedRules}</div>
          </div>
        </div>
      </Card>

      <Card className="p-6">
        <h3 className="text-base font-semibold text-slate-900">Rule Results</h3>
        {rules.length === 0 ? (
          <EmptyState title="No rule results yet" description="Run AI validation to see compliance findings." />
        ) : (
          <div className="mt-4 space-y-3">
            {rules.map((rule) => {
              const pass = (rule.status || "").toUpperCase() === "PASS";
              const high = (rule.priority || "").toUpperCase() === "HIGH";
              const evidenceSource = getEvidenceSource(rule.evidence);
              return (
                <div
                  key={rule.id ?? rule.rule_id ?? rule.rule_code}
                  className={`rounded-lg border p-4 ${pass ? "bg-emerald-50/50 border-emerald-200" : "bg-red-50/50 border-red-200"} ${high ? "border-l-4" : ""}`}
                >
                  <div className="flex items-start justify-between gap-4 flex-wrap">
                    <div className="flex items-start gap-3">
                      {pass ? <CheckCircle2 className="h-5 w-5 text-emerald-600 mt-0.5" /> : <XCircle className="h-5 w-5 text-red-600 mt-0.5" />}
                      <div>
                        <div className="text-sm font-semibold text-slate-900">{rule.rule_name || rule.rule_code || "Rule"}</div>
                        <div className="text-xs text-slate-500 mt-0.5 font-mono">{rule.rule_code || rule.rule_id}</div>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      {rule.priority && <span className={`text-xs px-2 py-0.5 rounded-full border ${high ? "bg-amber-50 border-amber-300 text-amber-800" : "bg-white border-slate-200 text-slate-600"}`}>Priority: {rule.priority}</span>}
                      {evidenceSource && <span className={`text-xs px-2 py-0.5 rounded-full border ${evidenceSource === "Master Data" ? "bg-blue-50 border-blue-200 text-blue-700" : "bg-slate-50 border-slate-200 text-slate-600"}`}>{evidenceSource}</span>}
                      <StatusBadge status={rule.status} />
                      {rule.score_awarded != null && <span className="text-xs font-medium text-slate-700">+{rule.score_awarded}</span>}
                    </div>
                  </div>
                  {(rule.evidence || rule.failure_reason || rule.recommendation) && (
                    <div className="mt-3 space-y-1.5 text-xs">
                      {rule.evidence && <div><span className="font-medium text-slate-600">Evidence: </span><span className="text-slate-700">{rule.evidence}</span></div>}
                      {rule.failure_reason && <div><span className="font-medium text-red-700">Reason: </span><span className="text-slate-700">{rule.failure_reason}</span></div>}
                      {rule.recommendation && <div><span className="font-medium text-blue-700">Recommendation: </span><span className="text-slate-700">{rule.recommendation}</span></div>}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </Card>

      <Card className="p-6">
        <h3 className="text-base font-semibold text-slate-900">Reviewer Decision</h3>
        <form onSubmit={onReview} className="mt-4 space-y-3">
          <div className="grid grid-cols-1 md:grid-cols-[200px_1fr] gap-3">
            <Field label="Decision">
              <select className={inputCls} value={decision} onChange={(e) => setDecision(e.target.value)}>
                <option value="APPROVED">APPROVED</option>
                <option value="FAILED">FAILED</option>
              </select>
            </Field>
            <Field label="Reviewer notes">
              <textarea className={inputCls} rows={3} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Reviewed and approved after AI validation." />
            </Field>
          </div>
          {reviewMsg && <div className="rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 text-sm px-3 py-2">{reviewMsg}</div>}
          <div className="flex justify-end">
            <Button type="submit" disabled={submittingReview}>{submittingReview ? "Submitting..." : "Submit Review"}</Button>
          </div>
        </form>
      </Card>
    </div>
  );
}

function Info({ label, value, mono }: { label: string; value: string; mono?: boolean }) {
  return (
    <div>
      <div className="text-xs font-medium text-slate-500 uppercase">{label}</div>
      <div className={`mt-1 text-sm text-slate-900 ${mono ? "font-mono" : "font-medium"}`}>{value}</div>
    </div>
  );
}

function getEvidenceSource(evidence?: string | null) {
  if (!evidence) return null;
  if (evidence.includes("Master Data")) return "Master Data";
  if (evidence.includes("Fallback POC Logic")) return "Fallback POC Logic";
  return null;
}

function FindingList({ title, items, tone }: { title: string; items: string[]; tone: "red" | "amber" | "blue" }) {
  const toneClass = {
    red: "border-red-200 bg-red-50 text-red-900",
    amber: "border-amber-200 bg-amber-50 text-amber-900",
    blue: "border-blue-200 bg-blue-50 text-blue-900",
  }[tone];
  return (
    <div>
      <div className="text-xs font-medium uppercase text-slate-500 mb-2">{title}</div>
      {items.length === 0 ? (
        <div className="text-xs text-slate-500">None identified.</div>
      ) : (
        <ul className={`rounded-lg border p-3 space-y-1 ${toneClass}`}>
          {items.map((item, index) => <li key={index}>• {item}</li>)}
        </ul>
      )}
    </div>
  );
}
