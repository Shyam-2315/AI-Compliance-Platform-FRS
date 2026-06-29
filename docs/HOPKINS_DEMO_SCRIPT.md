# Hopkins Consulting Demo Script

Target length: 10 to 15 minutes.

## Pre-Demo Setup

1. Start PostgreSQL, backend, and frontend.
2. Run `make seed-demo`.
3. Confirm `scripts/smoke_test_api.sh` passes.
4. Keep the backend terminal visible for invite/debug logs if you want to show first-time invite behavior.
5. Open sample files in `docs/sample_claims/`.

## 1. Introduce the Platform

Position the platform as an AI-assisted documentation QA and compliance review workspace for behavioral health claims. Explain that the beta is already wired for organization scoping, RBAC, auditability, and demo-safe OCR/AI workflows.

## 2. Start at the Public Landing Page

1. Open `/`.
2. Point out the public landing page instead of an immediate redirect.
3. Highlight:
   - platform name
   - Hopkins Consulting & Co.
   - invitation-based access model
   - `Login`, `Sign Up / Request Access`, and `Create Organization`

Talking point:

- The platform now supports a public entry experience while keeping protected modules behind token-based access.

## 3. Show Signup / Request Access

1. Open `/signup`.
2. Show:
   - existing invitation path
   - create organization path
   - contact administrator message

Talking point:

- User signup is intentionally restricted. Access remains invitation-based for compliance and governance control.

## 4. Show Public Create Organization

1. Open `/create-organization`.
2. Submit a sample request or show a previously submitted one.
3. Point out:
   - required fields
   - `INACTIVE` and `PENDING` statuses
   - no credential/token exposure in the browser

Talking point:

- A public organization request provisions the organization and primary `ORG_ADMIN` record safely, then alerts Super Admin for review.

## 5. Login as Super Admin

1. Open `/login`.
2. Sign in with `admin@example.com` / `Admin123!`.
3. If MFA is enabled for the session, complete the local OTP step.

Talking point:

- Authentication supports password policy, MFA, reset flows, and RBAC-aware navigation.

## 6. Explain the Dashboard

Show:

- total claims
- passed / failed / pending
- average compliance score
- provider and patient counts
- operational activity at a glance

Talking point:

- The dashboard is intended for quick operational visibility rather than static reporting.

## 7. Show Organization Management

Open Organizations and:

1. Create a sample organization.
2. Point out `INACTIVE` and `PENDING` invite status.
3. Mention that an organization admin account is provisioned automatically.

Talking point:

- Super Admin can onboard client organizations without touching the database.

## 8. Show Users, Roles, and RBAC

Open Users & Access and show:

- user invitations
- system and custom roles
- permission-driven access

Talking point:

- Platform roles are separate from claim workflow roles and support scoped least-privilege access.

## 9. Show Masters

Open Masters and walk through:

- BHS Matrix
- CPT to Credential mappings
- import/export capability

Talking point:

- Validation rules are no longer just hardcoded demo logic; they are now driven by configurable master data with fallback behavior for local demo continuity.

## 10. Switch to Organization Admin Operations View

Option A:

- Continue using seeded operational data in the same session for time efficiency.

Option B:

- Log out and log in as an invited organization admin prepared before the meeting.

Talking point:

- The same codebase supports both Super Admin and organization-scoped user experiences.

## 11. Show Provider and Patient Setup

Open Providers and Patients:

1. Create or edit a provider.
2. Highlight NPI, license, and credential capture.
3. Create or edit a patient.

Talking point:

- These records feed directly into claim validation and provider performance reporting.

## 12. Create or Open a Claim

Open Claims:

1. Create a new claim or open a seeded claim.
2. Point out provider, patient, and claim context.

Talking point:

- The claim detail page is the operational center of the review workflow.

## 13. Switch to Claim Analyst Flow

Explain that a Claim Analyst can stay within the organization scope and perform:

- claim creation
- document upload
- OCR review
- claim validation
- AI findings review
- reviewer decision submission

## 14. Upload a Document

1. Open claim detail.
2. Upload `docs/sample_claims/compliant_claim.txt`.

Talking point:

- The platform supports local TXT extraction, PDF text extraction, basic DOCX text extraction, and optional image OCR hooks without requiring paid OCR services for local demos.

## 15. Explain OCR Extraction

Show document metadata:

- OCR status
- extraction source
- OCR confidence when available

Talking point:

- OCR failures are captured without breaking the downstream validation flow.

## 16. Run Validation

1. Click Validate Claim.
2. Walk through:
   - compliance score
   - pass/fail counts
   - extracted fields
   - rule result cards

Talking point:

- Each rule returns evidence, reasoning, and recommendations rather than only a binary outcome.

## 17. Show AI Findings and Red Flags

Show:

- AI summary
- red flags
- missing documentation
- recommended actions

Talking point:

- Current beta findings are deterministic and safe for demo use; the interface is already structured for future production AI model integration.

## 18. Submit Reviewer Decision

1. Select `APPROVED` or `FAILED`.
2. Enter reviewer notes.
3. Submit.

Talking point:

- This closes the operational QA loop and updates downstream reporting.

## 19. Download Claim PDF

Download the claim PDF report and mention it includes:

- claim details
- rule results
- AI findings
- reviewer decision

## 20. Show Reports

Open Reports and review:

- organization summary
- rule failure analysis
- provider performance
- compliance trends
- CSV/PDF exports

Talking point:

- Reporting respects both RBAC and organization scoping.

## 21. Show Audit Logs

Open Audit Logs and filter by:

- module
- action
- keyword

Talking point:

- Administrative and workflow actions are traceable for operational review and governance.

## 22. Show Notifications

Use the notification bell to show:

- unread count
- recent workflow notifications
- mark-as-read behavior

## 23. Explain HIPAA-Aligned Design

Use concise language:

- authenticated access
- password hashing
- organization data isolation
- RBAC
- audit logs
- protected exports

Do not claim formal HIPAA certification. Position it as a HIPAA-aligned beta design ready for production hardening.

## 24. Explain Known Limitations and Next Production Steps

State clearly:

- OCR is local/demo-first unless Azure OCR is configured
- Excel export is not included in beta; CSV and PDF are the supported export formats
- email delivery is placeholder/local-log based in demo mode
- production secrets, SMTP, cloud storage, monitoring, and BAA review remain deployment tasks

## 25. Close with Delivery Readiness

End with:

- backend tests passing
- frontend build passing
- migrations clean
- smoke test passing
- demo seed data ready

Reference:

[docs/CLIENT_DELIVERY_CHECKLIST.md](docs/CLIENT_DELIVERY_CHECKLIST.md)
