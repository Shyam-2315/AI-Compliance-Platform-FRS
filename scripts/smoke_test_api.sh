#!/usr/bin/env bash
set -euo pipefail

API_BASE_URL="${API_BASE_URL:-http://localhost:8001/api}"
FRONTEND_BASE_URL="${FRONTEND_BASE_URL:-}"
EMAIL="${EMAIL:-admin@example.com}"
PASSWORD="${PASSWORD:-Admin123!}"
STAMP="$(date +%s)"
SAMPLE_DOC="/tmp/compliant_claim.txt"
SOURCE_SAMPLE="docs/sample_claims/compliant_claim.txt"
PDF_OUTPUT="/tmp/claim_${STAMP}_report.pdf"
ORG_SUMMARY_CSV="/tmp/organization_summary_${STAMP}.csv"
PROVIDER_PERF_CSV="/tmp/provider_performance_${STAMP}.csv"

fail() {
  echo "Smoke test failed: $*" >&2
  exit 1
}

curl_json() {
  curl -fsS "$@"
}

json_eval() {
  python -c 'import json, sys
data = json.load(sys.stdin)
expr = sys.argv[1]
safe_builtins = {"len": len, "any": any, "all": all, "sum": sum, "min": min, "max": max}
result = eval(expr, {"__builtins__": safe_builtins}, {"data": data})
if isinstance(result, bool):
    print("true" if result else "false")
elif result is None:
    print("")
else:
    print(result)' "$1"
}

assert_eq() {
  local actual="$1"
  local expected="$2"
  local label="$3"
  [[ "$actual" == "$expected" ]] || fail "$label (expected '$expected', got '$actual')"
}

assert_nonempty() {
  local actual="$1"
  local label="$2"
  [[ -n "$actual" ]] || fail "$label"
}

assert_file_starts_with() {
  local path="$1"
  local expected="$2"
  local label="$3"
  local prefix
  prefix="$(head -c "${#expected}" "$path" 2>/dev/null || true)"
  [[ "$prefix" == "$expected" ]] || fail "$label"
}

cp "$SOURCE_SAMPLE" "$SAMPLE_DOC"

if [[ -n "$FRONTEND_BASE_URL" ]]; then
  echo "0. Public landing"
  curl -fsS "$FRONTEND_BASE_URL/" \
    | grep -Eq 'AI-Powered Healthcare Compliance|<!DOCTYPE html>' \
    || fail "Public landing page content mismatch"
fi

echo "1. Public organization registration"
PUBLIC_ORG_RESPONSE="$(curl_json \
  -X POST "$API_BASE_URL/public/organizations/register" \
  -H "Content-Type: application/json" \
  -d "{
    \"name\":\"Public Smoke Org $STAMP\",
    \"email\":\"public-smoke-org-$STAMP@example.com\",
    \"contact_number\":\"555-0199\",
    \"contact_person_first_name\":\"Public\",
    \"contact_person_last_name\":\"Requester\",
    \"state\":\"MD\",
    \"city\":\"Baltimore\",
    \"zip_code\":\"21201\",
    \"address\":\"1 Harbor Place\"
  }")"
PUBLIC_ORG_ID="$(printf '%s' "$PUBLIC_ORG_RESPONSE" | json_eval 'data["organization_id"]')"
PUBLIC_ORG_STATUS="$(printf '%s' "$PUBLIC_ORG_RESPONSE" | json_eval 'data["status"]')"
PUBLIC_ORG_INVITE_STATUS="$(printf '%s' "$PUBLIC_ORG_RESPONSE" | json_eval 'data["invitation_status"]')"
assert_nonempty "$PUBLIC_ORG_ID" "Public organization registration did not return an id"
assert_eq "$PUBLIC_ORG_STATUS" "INACTIVE" "Public organization initial status mismatch"
assert_eq "$PUBLIC_ORG_INVITE_STATUS" "PENDING" "Public organization invitation status mismatch"

echo "2. Login"
LOGIN_RESPONSE="$(curl_json \
  -X POST "$API_BASE_URL/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$EMAIL\",\"password\":\"$PASSWORD\"}")"
TOKEN="$(printf '%s' "$LOGIN_RESPONSE" | json_eval 'data.get("access_token") or ""')"
if [[ -z "$TOKEN" ]]; then
  REQUIRES_MFA="$(printf '%s' "$LOGIN_RESPONSE" | json_eval 'data.get("requires_mfa", False)')"
  MFA_TOKEN="$(printf '%s' "$LOGIN_RESPONSE" | json_eval 'data.get("mfa_token") or ""')"
  DEBUG_OTP="$(printf '%s' "$LOGIN_RESPONSE" | json_eval 'data.get("debug_otp") or ""')"
  if [[ "$REQUIRES_MFA" != "true" || -z "$MFA_TOKEN" || -z "$DEBUG_OTP" ]]; then
    fail "Login did not return an access token or a usable MFA flow"
  fi
  MFA_RESPONSE="$(curl_json \
    -X POST "$API_BASE_URL/auth/mfa/verify" \
    -H "Content-Type: application/json" \
    -d "{\"mfa_token\":\"$MFA_TOKEN\",\"code\":\"$DEBUG_OTP\"}")"
  TOKEN="$(printf '%s' "$MFA_RESPONSE" | json_eval 'data.get("access_token") or ""')"
fi
assert_nonempty "$TOKEN" "Access token missing after login"

AUTH_HEADER=(-H "Authorization: Bearer $TOKEN")

echo "3. Auth context"
ME_RESPONSE="$(curl_json "${AUTH_HEADER[@]}" "$API_BASE_URL/auth/me")"
ROLE="$(printf '%s' "$ME_RESPONSE" | json_eval 'data.get("role") or ""')"
assert_nonempty "$ROLE" "Authenticated user role missing"

echo "4. Dashboard before"
DASHBOARD_BEFORE="$(curl_json "${AUTH_HEADER[@]}" "$API_BASE_URL/dashboard/summary")"
TOTAL_BEFORE="$(printf '%s' "$DASHBOARD_BEFORE" | json_eval 'data["total_claims"]')"

ORG_ID=""
if [[ "$ROLE" == "SUPER_ADMIN" ]]; then
  echo "5. Create organization"
  ORG_RESPONSE="$(curl_json \
    -X POST "$API_BASE_URL/admin/organizations" \
    "${AUTH_HEADER[@]}" \
    -H "Content-Type: application/json" \
    -d "{
      \"name\":\"Smoke Organization $STAMP\",
      \"email\":\"smoke-org-$STAMP@example.com\",
      \"contact_number\":\"555-0100\",
      \"contact_person_first_name\":\"Smoke\",
      \"contact_person_last_name\":\"Admin\",
      \"state\":\"CA\",
      \"city\":\"Los Angeles\",
      \"zip_code\":\"90001\",
      \"address\":\"100 Demo Way\"
    }")"
  ORG_ID="$(printf '%s' "$ORG_RESPONSE" | json_eval 'data["id"]')"
  ORG_STATUS="$(printf '%s' "$ORG_RESPONSE" | json_eval 'data["status"]')"
  ORG_INVITE_STATUS="$(printf '%s' "$ORG_RESPONSE" | json_eval 'data["invitation_status"]')"
  assert_nonempty "$ORG_ID" "Organization creation did not return an id"
  assert_eq "$ORG_STATUS" "INACTIVE" "Organization initial status mismatch"
  assert_eq "$ORG_INVITE_STATUS" "PENDING" "Organization invitation status mismatch"
else
  echo "5. Organization creation skipped for role $ROLE"
fi

echo "6. Create provider"
PROVIDER_RESPONSE="$(curl_json \
  -X POST "$API_BASE_URL/providers" \
  "${AUTH_HEADER[@]}" \
  -H "Content-Type: application/json" \
  -d "{
    \"name\":\"Smoke Provider $STAMP\",
    \"npi\":\"$(printf '%010d' "${STAMP: -10}")\",
    \"license_number\":\"LIC-$STAMP\",
    \"license_type\":\"LICSW\",
    \"license_state\":\"CA\",
    \"specialty\":\"Behavioral Health\",
    \"is_active\":true
  }")"
PROVIDER_ID="$(printf '%s' "$PROVIDER_RESPONSE" | json_eval 'data["id"]')"
assert_nonempty "$PROVIDER_ID" "Provider creation did not return an id"

echo "7. Create patient"
PATIENT_RESPONSE="$(curl_json \
  -X POST "$API_BASE_URL/patients" \
  "${AUTH_HEADER[@]}" \
  -H "Content-Type: application/json" \
  -d "{
    \"first_name\":\"Smoke\",
    \"last_name\":\"Patient$STAMP\",
    \"date_of_birth\":\"1990-01-01\",
    \"member_id\":\"MEM-$STAMP\"
  }")"
PATIENT_ID="$(printf '%s' "$PATIENT_RESPONSE" | json_eval 'data["id"]')"
assert_nonempty "$PATIENT_ID" "Patient creation did not return an id"

echo "8. Create claim"
CLAIM_RESPONSE="$(curl_json \
  -X POST "$API_BASE_URL/claims" \
  "${AUTH_HEADER[@]}" \
  -H "Content-Type: application/json" \
  -d "{
    \"provider_id\":$PROVIDER_ID,
    \"patient_id\":$PATIENT_ID,
    \"claim_date\":\"2026-06-26\",
    \"claim_number\":\"CLM-$STAMP\",
    \"cpt_code\":\"90834\",
    \"diagnosis_code\":\"F41.1\",
    \"place_of_service\":\"11\",
    \"units\":1,
    \"duration_minutes\":45,
    \"signature_present\":true,
    \"dla20_alignment_present\":true
  }")"
CLAIM_ID="$(printf '%s' "$CLAIM_RESPONSE" | json_eval 'data["id"]')"
CLAIM_NUMBER="$(printf '%s' "$CLAIM_RESPONSE" | json_eval 'data["claim_number"]')"
assert_nonempty "$CLAIM_ID" "Claim creation did not return an id"

echo "9. Upload document"
curl_json \
  -X POST "$API_BASE_URL/claims/$CLAIM_ID/documents" \
  "${AUTH_HEADER[@]}" \
  -F "document_type=progress_note" \
  -F "file=@$SAMPLE_DOC;type=text/plain" >/dev/null

echo "10. Verify OCR status"
CLAIM_DETAIL_AFTER_UPLOAD="$(curl_json "${AUTH_HEADER[@]}" "$API_BASE_URL/claims/$CLAIM_ID")"
OCR_STATUS="$(printf '%s' "$CLAIM_DETAIL_AFTER_UPLOAD" | json_eval 'data["documents"][0]["ocr_status"]')"
EXTRACTION_SOURCE="$(printf '%s' "$CLAIM_DETAIL_AFTER_UPLOAD" | json_eval 'data["documents"][0]["extraction_source"]')"
assert_eq "$OCR_STATUS" "PROCESSED" "Uploaded TXT document OCR status mismatch"
assert_eq "$EXTRACTION_SOURCE" "TEXT_FILE" "Extraction source mismatch"

echo "11. Validate claim"
VALIDATION_RESPONSE="$(curl_json \
  -X POST "$API_BASE_URL/claims/$CLAIM_ID/validate" \
  "${AUTH_HEADER[@]}")"
VALIDATION_STATUS="$(printf '%s' "$VALIDATION_RESPONSE" | json_eval 'data["status"]')"
COMPLIANCE_SCORE="$(printf '%s' "$VALIDATION_RESPONSE" | json_eval 'data["compliance_score"]')"
PASSED_RULES="$(printf '%s' "$VALIDATION_RESPONSE" | json_eval 'len(data["passed_rules"])')"
FAILED_RULES="$(printf '%s' "$VALIDATION_RESPONSE" | json_eval 'len(data["failed_rules"])')"
assert_eq "$VALIDATION_STATUS" "passed" "Validation status mismatch"
assert_eq "$FAILED_RULES" "0" "Expected zero failed rules for compliant claim"

echo "12. Verify AI findings and claim detail"
AI_FINDINGS_RESPONSE="$(curl_json "${AUTH_HEADER[@]}" "$API_BASE_URL/claims/$CLAIM_ID/ai-findings")"
FINDINGS_SUMMARY="$(printf '%s' "$AI_FINDINGS_RESPONSE" | json_eval 'data.get("summary") or ""')"
RULE_RESULTS_COUNT="$(printf '%s' "$CLAIM_DETAIL_AFTER_UPLOAD" | json_eval 'len(data.get("rule_results", []))')"
if [[ "$RULE_RESULTS_COUNT" == "0" ]]; then
  CLAIM_DETAIL_AFTER_VALIDATE="$(curl_json "${AUTH_HEADER[@]}" "$API_BASE_URL/claims/$CLAIM_ID")"
  RULE_RESULTS_COUNT="$(printf '%s' "$CLAIM_DETAIL_AFTER_VALIDATE" | json_eval 'len(data.get("rule_results", []))')"
fi
assert_nonempty "$FINDINGS_SUMMARY" "AI findings summary missing"
[[ "$RULE_RESULTS_COUNT" -gt 0 ]] || fail "Rule results missing after validation"

echo "13. Submit reviewer decision"
REVIEW_RESPONSE="$(curl_json \
  -X POST "$API_BASE_URL/claims/$CLAIM_ID/review" \
  "${AUTH_HEADER[@]}" \
  -H "Content-Type: application/json" \
  -d "{\"decision\":\"approved\",\"notes\":\"Smoke test reviewer approval.\"}")"
REVIEW_DECISION="$(printf '%s' "$REVIEW_RESPONSE" | json_eval 'data["decision"]')"
assert_eq "$REVIEW_DECISION" "approved" "Reviewer decision mismatch"

echo "14. Fetch claim PDF report"
curl_json "${AUTH_HEADER[@]}" "$API_BASE_URL/claims/$CLAIM_ID/report.pdf" >"$PDF_OUTPUT"
assert_file_starts_with "$PDF_OUTPUT" "%PDF" "Claim PDF report generation failed"

echo "15. Fetch reports"
ORG_SUMMARY_RESPONSE="$(curl_json "${AUTH_HEADER[@]}" "$API_BASE_URL/reports/organization-summary")"
ORG_TOTAL_CLAIMS="$(printf '%s' "$ORG_SUMMARY_RESPONSE" | json_eval 'data["total_claims"]')"
[[ "$ORG_TOTAL_CLAIMS" -ge 1 ]] || fail "Organization summary returned no claims"
PROVIDER_PERF_RESPONSE="$(curl_json "${AUTH_HEADER[@]}" "$API_BASE_URL/reports/provider-performance")"
PROVIDER_PERF_ROWS="$(printf '%s' "$PROVIDER_PERF_RESPONSE" | json_eval 'len(data)')"
[[ "$PROVIDER_PERF_ROWS" -ge 1 ]] || fail "Provider performance returned no rows"
curl_json "${AUTH_HEADER[@]}" "$API_BASE_URL/reports/export/organization-summary.csv" >"$ORG_SUMMARY_CSV"
curl_json "${AUTH_HEADER[@]}" "$API_BASE_URL/reports/export/provider-performance.csv" >"$PROVIDER_PERF_CSV"

echo "16. Fetch notifications"
NOTIFICATIONS_RESPONSE="$(curl_json "${AUTH_HEADER[@]}" "$API_BASE_URL/notifications?limit=10")"
NOTIFICATION_COUNT="$(printf '%s' "$NOTIFICATIONS_RESPONSE" | json_eval 'len(data)')"
[[ "$NOTIFICATION_COUNT" -ge 1 ]] || fail "Expected at least one notification"
FIRST_NOTIFICATION_ID="$(printf '%s' "$NOTIFICATIONS_RESPONSE" | json_eval 'data[0]["id"]')"
assert_nonempty "$FIRST_NOTIFICATION_ID" "Notification id missing"

echo "17. Mark notification as read"
MARK_READ_RESPONSE="$(curl_json \
  -X PATCH \
  "${AUTH_HEADER[@]}" \
  "$API_BASE_URL/notifications/$FIRST_NOTIFICATION_ID/read")"
MARKED_READ="$(printf '%s' "$MARK_READ_RESPONSE" | json_eval 'data["is_read"]')"
assert_eq "$MARKED_READ" "true" "Notification did not mark as read"

echo "18. Fetch audit logs"
AUDIT_LOGS_RESPONSE="$(curl_json "${AUTH_HEADER[@]}" "$API_BASE_URL/audit-logs?module=CLAIM&limit=20")"
AUDIT_LOG_COUNT="$(printf '%s' "$AUDIT_LOGS_RESPONSE" | json_eval 'len(data)')"
[[ "$AUDIT_LOG_COUNT" -ge 1 ]] || fail "Expected audit logs for claim flow"

echo "19. Dashboard after"
DASHBOARD_AFTER="$(curl_json "${AUTH_HEADER[@]}" "$API_BASE_URL/dashboard/summary")"
TOTAL_AFTER="$(printf '%s' "$DASHBOARD_AFTER" | json_eval 'data["total_claims"]')"
[[ "$TOTAL_AFTER" -ge "$TOTAL_BEFORE" ]] || fail "Dashboard claim total did not increase"

cat <<RESULT

Smoke test passed.
API base: $API_BASE_URL
Authenticated role: $ROLE
Public organization ID created: $PUBLIC_ORG_ID
Organization ID created: ${ORG_ID:-skipped}
Provider ID: $PROVIDER_ID
Patient ID: $PATIENT_ID
Claim ID: $CLAIM_ID
Claim number: $CLAIM_NUMBER
OCR status: $OCR_STATUS
Extraction source: $EXTRACTION_SOURCE
Validation status: $VALIDATION_STATUS
Compliance score: $COMPLIANCE_SCORE
Passed rules: $PASSED_RULES
Failed rules: $FAILED_RULES
Review decision: $REVIEW_DECISION
Notifications fetched: $NOTIFICATION_COUNT
Audit logs fetched: $AUDIT_LOG_COUNT
Dashboard total before: $TOTAL_BEFORE
Dashboard total after: $TOTAL_AFTER
RESULT
