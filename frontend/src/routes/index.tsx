import { createFileRoute, Link } from "@tanstack/react-router";
import {
  Activity,
  ArrowRight,
  Building2,
  ClipboardCheck,
  FileSearch,
  FileText,
  Lock,
  ScanText,
  ShieldCheck,
  Stethoscope,
  Users,
} from "lucide-react";
import { useEffect, useState } from "react";
import { getToken } from "@/lib/api";

const features = [
  {
    title: "OCR-assisted document review",
    description: "Process uploaded notes, claims, and supporting records with extraction-ready OCR.",
    icon: ScanText,
  },
  {
    title: "AI extraction and findings",
    description: "Surface AI-generated summaries, red flags, and reviewer guidance for each claim.",
    icon: Activity,
  },
  {
    title: "Rule-based compliance validation",
    description: "Run deterministic audit checks without disrupting the working validation engine.",
    icon: ClipboardCheck,
  },
  {
    title: "CPT / ICD-10 / POS validation",
    description: "Cross-check coding, diagnosis linkage, and place-of-service alignment.",
    icon: FileSearch,
  },
  {
    title: "Provider credential validation",
    description: "Match provider credentialing and master mappings against the claim payload.",
    icon: Stethoscope,
  },
  {
    title: "Reports and analytics",
    description: "Track organizational performance, compliance score trends, and failure hotspots.",
    icon: FileText,
  },
  {
    title: "Audit logs",
    description: "Review user, claim, report, and access actions across the platform.",
    icon: ShieldCheck,
  },
  {
    title: "HIPAA-aligned security controls",
    description: "Support MFA, invitation-based access, role scoping, and protected workflows.",
    icon: Lock,
  },
] as const;

export const Route = createFileRoute("/")({
  head: () => ({ meta: [{ title: "AI-Powered Healthcare Compliance & Documentation Audit Platform" }] }),
  component: LandingPage,
});

function LandingPage() {
  const [authenticated, setAuthenticated] = useState(false);

  useEffect(() => {
    setAuthenticated(Boolean(getToken()));
  }, []);

  return (
    <div className="min-h-screen overflow-hidden bg-[radial-gradient(circle_at_top,_rgba(14,165,233,0.12),_transparent_35%),linear-gradient(180deg,_#f8fbff_0%,_#eef6ff_45%,_#f8fafc_100%)] text-slate-900">
      <div className="mx-auto flex min-h-screen max-w-7xl flex-col px-4 py-6 sm:px-6 lg:px-8">
        <header className="flex items-center justify-between gap-4 rounded-full border border-white/60 bg-white/70 px-4 py-3 shadow-sm backdrop-blur sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-sky-600 via-cyan-500 to-emerald-500 text-white shadow-lg shadow-sky-200">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <div className="text-sm font-semibold">AI-Powered Healthcare Compliance & Documentation Audit Platform</div>
              <div className="text-xs text-slate-500">Hopkins Consulting & Co.</div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Link
              to={authenticated ? "/dashboard" : "/login"}
              className="inline-flex items-center rounded-full border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:border-slate-300 hover:bg-slate-50"
            >
              {authenticated ? "Go to Dashboard" : "Login"}
            </Link>
            <Link
              to="/create-organization"
              className="hidden items-center rounded-full bg-slate-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800 sm:inline-flex"
            >
              Create Organization
            </Link>
          </div>
        </header>

        <main className="flex flex-1 flex-col justify-center py-12 lg:py-16">
          <section className="grid gap-10 lg:grid-cols-[1.15fr_0.85fr] lg:items-center">
            <div>
              <div className="inline-flex items-center rounded-full border border-sky-200 bg-sky-50 px-3 py-1 text-xs font-semibold uppercase tracking-[0.22em] text-sky-700">
                Client Demo Beta
              </div>
              <h1 className="mt-6 max-w-4xl text-4xl font-semibold leading-tight tracking-tight text-slate-950 sm:text-5xl lg:text-6xl">
                AI-Powered Healthcare Compliance & Documentation Audit Platform
              </h1>
              <p className="mt-5 max-w-3xl text-lg text-slate-600 sm:text-xl">
                Healthcare Documentation Audit, Quality Assurance, and Compliance Validation
              </p>
              <div className="mt-4 text-sm text-slate-500">
                Prepared for Asha F. Hopkins, LICSW
              </div>

              <div className="mt-8 flex flex-col gap-3 sm:flex-row">
                <Link
                  to={authenticated ? "/dashboard" : "/login"}
                  className="inline-flex items-center justify-center rounded-2xl bg-gradient-to-r from-sky-600 via-cyan-500 to-emerald-500 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-cyan-200 transition hover:opacity-95"
                >
                  {authenticated ? "Go to Dashboard" : "Login"}
                </Link>
                <Link
                  to="/signup"
                  className="inline-flex items-center justify-center rounded-2xl border border-slate-200 bg-white px-5 py-3 text-sm font-semibold text-slate-700 shadow-sm transition hover:border-slate-300 hover:bg-slate-50"
                >
                  Sign Up / Request Access
                </Link>
                <Link
                  to="/create-organization"
                  className="inline-flex items-center justify-center rounded-2xl border border-slate-900 bg-slate-900 px-5 py-3 text-sm font-semibold text-white transition hover:bg-slate-800"
                >
                  Create Organization
                </Link>
              </div>
            </div>

            <div className="relative">
              <div className="absolute -left-6 top-8 h-24 w-24 rounded-full bg-emerald-200/50 blur-3xl" />
              <div className="absolute -right-8 top-0 h-28 w-28 rounded-full bg-sky-200/60 blur-3xl" />
              <div className="relative overflow-hidden rounded-[2rem] border border-white/60 bg-white/80 p-6 shadow-2xl shadow-slate-200/70 backdrop-blur">
                <div className="grid gap-4 sm:grid-cols-2">
                  <StatCard
                    title="Access Model"
                    value="Invitation-Based"
                    caption="Public registration submits for review"
                    icon={Users}
                  />
                  <StatCard
                    title="Claim Review"
                    value="OCR + AI + Rules"
                    caption="Deterministic scoring remains stable"
                    icon={ClipboardCheck}
                  />
                  <StatCard
                    title="Exports"
                    value="CSV + PDF"
                    caption="Claim and report outputs included"
                    icon={FileText}
                  />
                  <StatCard
                    title="Security"
                    value="RBAC + MFA"
                    caption="Role-aware flows and audit logging"
                    icon={Lock}
                  />
                </div>
                <div className="mt-5 rounded-3xl bg-slate-900 px-5 py-4 text-white">
                  <div className="text-xs uppercase tracking-[0.18em] text-slate-300">Live Beta Focus</div>
                  <div className="mt-2 text-lg font-semibold">Client-demo-ready compliance review workflow</div>
                  <div className="mt-2 text-sm text-slate-300">
                    Organization onboarding, claim validation, AI findings, reporting, notifications, and audit visibility.
                  </div>
                </div>
              </div>
            </div>
          </section>

          <section className="mt-14">
            <div className="flex items-center justify-between gap-4">
              <div>
                <div className="text-sm font-semibold uppercase tracking-[0.2em] text-slate-500">
                  Platform Capabilities
                </div>
                <h2 className="mt-2 text-2xl font-semibold text-slate-950">
                  Public entry, protected workflows, and audit-ready operations
                </h2>
              </div>
              <div className="hidden rounded-full border border-slate-200 bg-white px-4 py-2 text-sm text-slate-500 shadow-sm lg:flex">
                Built for Hopkins Consulting & Co.
              </div>
            </div>

            <div className="mt-6 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
              {features.map((feature) => {
                const Icon = feature.icon;
                return (
                  <div
                    key={feature.title}
                    className="rounded-3xl border border-white/70 bg-white/80 p-5 shadow-sm transition hover:-translate-y-0.5 hover:shadow-lg"
                  >
                    <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-slate-900 text-white">
                      <Icon className="h-5 w-5" />
                    </div>
                    <div className="mt-4 text-base font-semibold text-slate-900">{feature.title}</div>
                    <div className="mt-2 text-sm leading-6 text-slate-600">{feature.description}</div>
                  </div>
                );
              })}
            </div>
          </section>

          <section className="mt-14 rounded-[2rem] border border-slate-200 bg-white/85 p-6 shadow-lg shadow-slate-200/60 backdrop-blur sm:p-8">
            <div className="grid gap-6 lg:grid-cols-[1fr_auto] lg:items-center">
              <div>
                <div className="inline-flex items-center gap-2 text-sm font-semibold text-slate-600">
                  <Building2 className="h-4 w-4" />
                  Invitation-first onboarding
                </div>
                <div className="mt-3 text-2xl font-semibold text-slate-950">
                  Create an organization request or continue with an existing invitation.
                </div>
                <div className="mt-2 max-w-3xl text-sm leading-6 text-slate-600">
                  Public users can request access without direct self-signup. Super Admin review, invitation status, and audit logging stay intact.
                </div>
              </div>
              <div className="flex flex-col gap-3 sm:flex-row">
                <Link
                  to="/signup"
                  className="inline-flex items-center justify-center rounded-2xl border border-slate-200 bg-slate-50 px-5 py-3 text-sm font-semibold text-slate-700 transition hover:bg-white"
                >
                  Review Access Options
                </Link>
                <Link
                  to="/create-organization"
                  className="inline-flex items-center justify-center gap-2 rounded-2xl bg-slate-900 px-5 py-3 text-sm font-semibold text-white transition hover:bg-slate-800"
                >
                  Create Organization
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </div>
            </div>
          </section>
        </main>
      </div>
    </div>
  );
}

function StatCard({
  title,
  value,
  caption,
  icon: Icon,
}: {
  title: string;
  value: string;
  caption: string;
  icon: typeof ShieldCheck;
}) {
  return (
    <div className="rounded-3xl border border-slate-200 bg-slate-50/80 p-4">
      <div className="flex items-center justify-between gap-3">
        <div className="text-xs font-semibold uppercase tracking-[0.16em] text-slate-500">{title}</div>
        <Icon className="h-4 w-4 text-slate-500" />
      </div>
      <div className="mt-3 text-xl font-semibold text-slate-950">{value}</div>
      <div className="mt-2 text-sm text-slate-500">{caption}</div>
    </div>
  );
}
