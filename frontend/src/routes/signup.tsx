import { createFileRoute, Link } from "@tanstack/react-router";
import { ArrowRight, Building2, LogIn, ShieldAlert } from "lucide-react";

export const Route = createFileRoute("/signup")({
  head: () => ({ meta: [{ title: "Sign Up / Request Access" }] }),
  component: SignupPage,
});

function SignupPage() {
  return (
    <div className="min-h-screen bg-[linear-gradient(180deg,_#f8fbff_0%,_#eef6ff_45%,_#f8fafc_100%)] px-4 py-10 sm:px-6">
      <div className="mx-auto max-w-5xl">
        <div className="rounded-[2rem] border border-white/70 bg-white/85 p-6 shadow-xl shadow-slate-200/70 backdrop-blur sm:p-8">
          <div className="max-w-3xl">
            <div className="text-sm font-semibold uppercase tracking-[0.22em] text-sky-700">
              Invitation-Based Access
            </div>
            <h1 className="mt-3 text-3xl font-semibold tracking-tight text-slate-950 sm:text-4xl">
              Sign Up / Request Access
            </h1>
            <p className="mt-3 text-sm leading-6 text-slate-600 sm:text-base">
              Access to this platform is invitation-based. Choose the path that matches your organization’s onboarding status.
            </p>
          </div>

          <div className="mt-8 grid gap-4 lg:grid-cols-3">
            <OptionCard
              icon={LogIn}
              title="I already have an invitation"
              description="Continue to login and complete MFA or first-time password setup with your invite."
              ctaLabel="Go to Login"
              to="/login"
            />
            <OptionCard
              icon={Building2}
              title="Create a new organization"
              description="Submit an organization registration request for Super Admin review and invitation approval."
              ctaLabel="Create Organization"
              to="/create-organization"
            />
            <div className="rounded-[1.75rem] border border-amber-200 bg-amber-50 p-6">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-amber-100 text-amber-700">
                <ShieldAlert className="h-5 w-5" />
              </div>
              <div className="mt-5 text-lg font-semibold text-slate-950">Contact administrator</div>
              <p className="mt-2 text-sm leading-6 text-slate-600">
                Access to this platform is invitation-based. Please contact your organization administrator or Hopkins Consulting support.
              </p>
              <Link
                to="/"
                className="mt-6 inline-flex items-center gap-2 text-sm font-semibold text-amber-700 transition hover:text-amber-800"
              >
                Return to landing
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function OptionCard({
  icon: Icon,
  title,
  description,
  ctaLabel,
  to,
}: {
  icon: typeof LogIn;
  title: string;
  description: string;
  ctaLabel: string;
  to: string;
}) {
  return (
    <div className="rounded-[1.75rem] border border-slate-200 bg-slate-50/80 p-6">
      <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-slate-900 text-white">
        <Icon className="h-5 w-5" />
      </div>
      <div className="mt-5 text-lg font-semibold text-slate-950">{title}</div>
      <p className="mt-2 text-sm leading-6 text-slate-600">{description}</p>
      <Link
        to={to}
        className="mt-6 inline-flex items-center gap-2 rounded-2xl bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 shadow-sm ring-1 ring-slate-200 transition hover:bg-slate-100"
      >
        {ctaLabel}
        <ArrowRight className="h-4 w-4" />
      </Link>
    </div>
  );
}
