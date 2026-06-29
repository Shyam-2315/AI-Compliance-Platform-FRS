# Hopkins Consulting UAT Test Cases

Status values are intended for client/UAT tracking during beta review.

| Test ID | Module | Scenario | Steps | Expected Result | Status |
| --- | --- | --- | --- | --- | --- |
| LAND-001 | Public Landing | View unauthenticated landing page | 1. Open `/` without a token.<br>2. Review page content and CTA buttons. | Public landing page loads without redirecting to `/login` and shows `Login`, `Sign Up / Request Access`, and `Create Organization`. | Pending |
| SIGN-001 | Public Access | Review signup/request access options | 1. Open `/signup`.<br>2. Review each option card. | Page clearly routes users to login, create organization, or contact an administrator. | Pending |
| ORG-PUB-001 | Public Organization Registration | Submit a new organization request | 1. Open `/create-organization`.<br>2. Complete all required fields.<br>3. Submit. | Organization request is created with `INACTIVE` status and `PENDING` invitation status, without exposing credentials in the response UI. | Pending |
| AUTH-001 | Authentication | Login with valid Super Admin credentials | 1. Open `/login`.<br>2. Enter `admin@example.com` / `Admin123!`.<br>3. Submit. | User is authenticated and lands on the dashboard. | Pending |
| AUTH-002 | Authentication | Login rejected with invalid password | 1. Open `/login`.<br>2. Enter valid email and invalid password.<br>3. Submit. | User remains on login page and sees a clear error message. | Pending |
| MFA-001 | MFA | Complete MFA verification when enabled | 1. Enable `MFA_ENABLED=true`.<br>2. Login with valid credentials.<br>3. Enter OTP from local debug flow/backend log.<br>4. Submit. | User receives access token and reaches the dashboard. | Pending |
| AUTH-003 | Forgot Password | Request password reset | 1. Open forgot password page.<br>2. Enter valid email.<br>3. Submit. | User sees a neutral confirmation message and reset token is available only in local debug flow. | Pending |
| AUTH-004 | Reset Password | Complete password reset | 1. Use valid reset token.<br>2. Enter compliant password and confirmation.<br>3. Submit. | Password is updated and user can log in with the new password. | Pending |
| ADMIN-001 | Super Admin Dashboard | Review top-level platform KPIs | 1. Login as Super Admin.<br>2. Open dashboard. | KPI cards load with counts and compliance metrics without frontend errors. | Pending |
| ORG-001 | Organization Management | Create organization | 1. Open Organizations.<br>2. Add a new organization.<br>3. Save. | Organization is created with `INACTIVE` status and `PENDING` invitation status. | Pending |
| ORG-002 | Organization Management | Resend organization invite | 1. Open Organizations.<br>2. Select a pending organization.<br>3. Resend invite. | Organization invite is resent and audit log entry is created. | Pending |
| TEAM-001 | Team Management | Invite organization user | 1. Open Users & Access.<br>2. Add user with active role.<br>3. Save. | User record is created with `INACTIVE` status, `PENDING` invitation, and local invite details logged. | Pending |
| RBAC-001 | Roles and Permissions | Create custom role with permission mappings | 1. Open Roles & Permissions.<br>2. Add role.<br>3. Select permissions.<br>4. Save. | Role is created and appears in the role list. | Pending |
| RBAC-002 | Roles and Permissions | Restrict unauthorized access | 1. Login as a role without the target permission.<br>2. Open a restricted module or call endpoint. | Access is denied with a clear authorization error. | Pending |
| PROV-001 | Provider Management | Create provider | 1. Open Providers.<br>2. Add provider including NPI, license, and credential.<br>3. Save. | Provider appears in the table and notification/audit events are generated. | Pending |
| PAT-001 | Patient Management | Create patient | 1. Open Patients.<br>2. Add patient demographic/member data.<br>3. Save. | Patient appears in the table and notification/audit events are generated. | Pending |
| MSTR-001 | Masters: BHS Matrix | Add BHS Matrix record | 1. Open Masters > BHS Matrix.<br>2. Add record.<br>3. Save. | Record persists and is available for validation rules. | Pending |
| MSTR-002 | Masters: CPT Credential | Import CPT credential CSV | 1. Open Masters > CPT to Credential.<br>2. Import a valid CSV.<br>3. Review import summary. | Valid rows import, invalid rows are reported, and audit log is created. | Pending |
| CLM-001 | Claims | Create claim | 1. Open Claims.<br>2. Create claim using existing provider and patient.<br>3. Save. | Claim appears in list and opens in claim detail view. | Pending |
| OCR-001 | OCR Extraction | Upload compliant TXT document | 1. Open claim detail.<br>2. Upload `docs/sample_claims/compliant_claim.txt`.<br>3. Refresh detail. | Document uploads successfully with OCR status `PROCESSED` and extraction source `TEXT_FILE`. | Pending |
| VAL-001 | Rule Validation | Validate compliant claim | 1. Open claim with compliant document.<br>2. Click Validate Claim. | Compliance score is generated, rules are shown, and claim status passes. | Pending |
| VAL-002 | Rule Validation | Validate failing claim | 1. Open claim with failing sample document.<br>2. Click Validate Claim. | Failed rules are displayed with evidence, recommendation, and lower compliance score. | Pending |
| AI-001 | AI Findings | Review generated AI findings | 1. Validate a claim.<br>2. Open AI Findings section. | Summary, red flags, missing documentation, risks, and recommended actions are displayed. | Pending |
| REV-001 | Reviewer Decision | Approve validated claim | 1. Open validated claim.<br>2. Select `APPROVED`.<br>3. Add notes.<br>4. Submit review. | Reviewer decision is saved and reflected in claim detail and dashboard metrics. | Pending |
| REP-001 | Reports | Review organization summary | 1. Open Reports.<br>2. Review organization summary filters and KPIs. | Summary metrics load correctly for the authenticated organization scope. | Pending |
| REP-002 | Reports | Export provider performance | 1. Open Reports.<br>2. Export provider performance CSV or PDF. | Export file downloads successfully and action is logged. | Pending |
| PDF-001 | PDF Export | Download claim PDF report | 1. Open validated claim.<br>2. Download claim PDF report. | PDF includes claim summary, rule results, AI findings, and reviewer decision. | Pending |
| AUD-001 | Audit Logs | Filter audit logs | 1. Open Audit Logs.<br>2. Filter by module/action/date.<br>3. Search by keyword. | Matching audit events are returned within organization scope. | Pending |
| NOTIF-001 | Notifications | Mark notification as read | 1. Open notification bell.<br>2. Open an unread notification. | Notification read state updates and unread count decreases. | Pending |
| SEC-001 | Security | Confirm inactive/deleted users cannot access protected APIs | 1. Disable or delete a user.<br>2. Reuse existing token or log in again.<br>3. Access protected route. | Access is rejected. | Pending |
| SEC-002 | Security | Confirm protected export endpoints require authentication | 1. Open a report/audit/claim export URL without a token. | Request is rejected with authentication error. | Pending |

## Current Beta Limitations for UAT

- OCR is demo-first unless Azure OCR is configured.
- DOCX extraction is basic text-only parsing in beta mode.
- Excel export is not implemented; CSV and PDF exports are supported.
- Notification delivery is in-app only; SMTP/email delivery remains a production task.

## Production Requirements Reminder

- Use managed PostgreSQL in production.
- Set `DEBUG=false`, `AUTO_CREATE_TABLES=false`, and `MFA_ENABLED=true`.
- Provide a non-default `JWT_SECRET_KEY`.
- Restrict `CORS_ALLOWED_ORIGINS`.
- Configure SMTP, storage, monitoring, backups, and client-specific BAA/security controls.
