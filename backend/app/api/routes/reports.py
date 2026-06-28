import csv
from collections import Counter, defaultdict
from datetime import date, datetime
from io import StringIO
from typing import Any

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, DbSession, require_permission
from app.models import Claim, Provider, RuleResult
from app.services.audit import write_audit_log
from app.services.notifications import notify_user
from app.services.pdf import simple_pdf
from app.services.rbac import user_role_name

router = APIRouter()


@router.get(
    "/organization-summary",
    dependencies=[Depends(require_permission("REPORTS", "VIEW"))],
)
async def organization_summary(
    db: DbSession,
    current_user: CurrentUser,
    year: int | None = None,
    month: int | None = None,
    week: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    provider_id: int | None = None,
    status: str | None = None,
    organization_id: int | None = None,
) -> dict[str, Any]:
    claims = _filtered_claims(
        db,
        current_user,
        year,
        month,
        week,
        date_from,
        date_to,
        provider_id,
        status,
        organization_id,
    )
    return _organization_summary(claims)


@router.get(
    "/rule-failure-analysis",
    dependencies=[Depends(require_permission("REPORTS", "VIEW"))],
)
async def rule_failure_analysis(
    db: DbSession,
    current_user: CurrentUser,
    year: int | None = None,
    month: int | None = None,
    week: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    provider_id: int | None = None,
    status: str | None = None,
    organization_id: int | None = None,
) -> list[dict[str, Any]]:
    claims = _filtered_claims(
        db,
        current_user,
        year,
        month,
        week,
        date_from,
        date_to,
        provider_id,
        status,
        organization_id,
    )
    return _rule_failure_analysis(claims)


@router.get(
    "/provider-performance",
    dependencies=[Depends(require_permission("REPORTS", "VIEW"))],
)
async def provider_performance(
    db: DbSession,
    current_user: CurrentUser,
    year: int | None = None,
    month: int | None = None,
    week: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    provider_id: int | None = None,
    status: str | None = None,
    organization_id: int | None = None,
) -> list[dict[str, Any]]:
    claims = _filtered_claims(
        db,
        current_user,
        year,
        month,
        week,
        date_from,
        date_to,
        provider_id,
        status,
        organization_id,
    )
    return _provider_performance(claims)


@router.get(
    "/claim-status-summary",
    dependencies=[Depends(require_permission("REPORTS", "VIEW"))],
)
async def claim_status_summary(
    db: DbSession,
    current_user: CurrentUser,
    year: int | None = None,
    month: int | None = None,
    week: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    provider_id: int | None = None,
    status: str | None = None,
    organization_id: int | None = None,
) -> dict[str, int]:
    claims = _filtered_claims(
        db,
        current_user,
        year,
        month,
        week,
        date_from,
        date_to,
        provider_id,
        status,
        organization_id,
    )
    return {
        "uploaded": sum(1 for claim in claims if claim.documents),
        "ocr_processed": sum(
            1
            for claim in claims
            if any(
                document.ocr_status in {"PROCESSED", "SUCCESS"}
                for document in claim.documents
            )
        ),
        "ai_validated": sum(1 for claim in claims if claim.ai_status == "VALIDATED"),
        "reviewer_pending": sum(1 for claim in claims if claim.review_status == "PENDING"),
        "passed": sum(1 for claim in claims if claim.status == "passed"),
        "failed": sum(1 for claim in claims if claim.status == "failed"),
    }


@router.get(
    "/compliance-score-trends",
    dependencies=[Depends(require_permission("REPORTS", "VIEW"))],
)
async def compliance_score_trends(
    db: DbSession,
    current_user: CurrentUser,
    year: int | None = None,
    month: int | None = None,
    week: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    provider_id: int | None = None,
    status: str | None = None,
    organization_id: int | None = None,
) -> list[dict[str, Any]]:
    claims = _filtered_claims(
        db,
        current_user,
        year,
        month,
        week,
        date_from,
        date_to,
        provider_id,
        status,
        organization_id,
    )
    grouped: dict[str, list[Claim]] = defaultdict(list)
    for claim in claims:
        grouped[claim.created_at.strftime("%Y-%m")].append(claim)
    return [
        {
            "month": key,
            "average_compliance_score": _average_score(items),
            "total_claims": len(items),
            "passed_claims": sum(1 for claim in items if claim.status == "passed"),
            "failed_claims": sum(1 for claim in items if claim.status == "failed"),
        }
        for key, items in sorted(grouped.items())
    ]


@router.get(
    "/export/organization-summary.csv",
    dependencies=[Depends(require_permission("REPORTS", "VIEW"))],
)
async def export_organization_summary_csv(
    db: DbSession,
    current_user: CurrentUser,
    year: int | None = None,
    month: int | None = None,
    week: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    provider_id: int | None = None,
    status: str | None = None,
    organization_id: int | None = None,
) -> Response:
    claims = _filtered_claims(
        db,
        current_user,
        year,
        month,
        week,
        date_from,
        date_to,
        provider_id,
        status,
        organization_id,
    )
    summary = _organization_summary(claims)
    write_audit_log(
        db,
        current_user,
        "report.exported",
        "report",
        "organization-summary",
        module="REPORTS",
    )
    notify_user(
        db,
        current_user,
        title="Report exported",
        message="Organization summary CSV export completed.",
        type="REPORT_GENERATED",
    )
    db.commit()
    return _csv_response([summary], "organization_summary.csv")


@router.get(
    "/export/rule-failure-analysis.csv",
    dependencies=[Depends(require_permission("REPORTS", "VIEW"))],
)
async def export_rule_failure_analysis_csv(
    db: DbSession,
    current_user: CurrentUser,
    year: int | None = None,
    month: int | None = None,
    week: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    provider_id: int | None = None,
    status: str | None = None,
    organization_id: int | None = None,
) -> Response:
    claims = _filtered_claims(
        db,
        current_user,
        year,
        month,
        week,
        date_from,
        date_to,
        provider_id,
        status,
        organization_id,
    )
    rows = _rule_failure_analysis(claims)
    write_audit_log(
        db, current_user, "report.exported", "report", "rule-failure-analysis", module="REPORTS"
    )
    notify_user(
        db,
        current_user,
        title="Report exported",
        message="Rule failure analysis CSV export completed.",
        type="REPORT_GENERATED",
    )
    db.commit()
    return _csv_response(rows, "rule_failure_analysis.csv")


@router.get(
    "/export/provider-performance.csv",
    dependencies=[Depends(require_permission("REPORTS", "VIEW"))],
)
async def export_provider_performance_csv(
    db: DbSession,
    current_user: CurrentUser,
    year: int | None = None,
    month: int | None = None,
    week: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    provider_id: int | None = None,
    status: str | None = None,
    organization_id: int | None = None,
) -> Response:
    claims = _filtered_claims(
        db,
        current_user,
        year,
        month,
        week,
        date_from,
        date_to,
        provider_id,
        status,
        organization_id,
    )
    rows = _provider_performance(claims)
    write_audit_log(
        db, current_user, "report.exported", "report", "provider-performance", module="REPORTS"
    )
    notify_user(
        db,
        current_user,
        title="Report exported",
        message="Provider performance CSV export completed.",
        type="REPORT_GENERATED",
    )
    db.commit()
    return _csv_response(rows, "provider_performance.csv")


@router.get(
    "/export/organization-summary.pdf",
    dependencies=[Depends(require_permission("REPORTS", "VIEW"))],
)
async def export_organization_summary_pdf(
    db: DbSession,
    current_user: CurrentUser,
    year: int | None = None,
    month: int | None = None,
    week: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    provider_id: int | None = None,
    status: str | None = None,
    organization_id: int | None = None,
) -> Response:
    claims = _filtered_claims(
        db,
        current_user,
        year,
        month,
        week,
        date_from,
        date_to,
        provider_id,
        status,
        organization_id,
    )
    summary = _organization_summary(claims)
    lines = [f"{key}: {value}" for key, value in summary.items()]
    write_audit_log(
        db, current_user, "report.exported", "report", "organization-summary-pdf", module="REPORTS"
    )
    db.commit()
    return _pdf_response(
        "AI Compliance Platform - Organization Summary",
        lines,
        "organization_summary.pdf",
    )


@router.get(
    "/export/provider-performance.pdf",
    dependencies=[Depends(require_permission("REPORTS", "VIEW"))],
)
async def export_provider_performance_pdf(
    db: DbSession,
    current_user: CurrentUser,
    year: int | None = None,
    month: int | None = None,
    week: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    provider_id: int | None = None,
    status: str | None = None,
    organization_id: int | None = None,
) -> Response:
    claims = _filtered_claims(
        db,
        current_user,
        year,
        month,
        week,
        date_from,
        date_to,
        provider_id,
        status,
        organization_id,
    )
    rows = _provider_performance(claims)
    lines = [
        (
            f"{row['provider_name']}: claims={row['total_claims']} "
            f"pass_rate={row['pass_rate']} avg_score={row['average_compliance_score']}"
        )
        for row in rows
    ]
    write_audit_log(
        db, current_user, "report.exported", "report", "provider-performance-pdf", module="REPORTS"
    )
    db.commit()
    return _pdf_response(
        "AI Compliance Platform - Provider Performance",
        lines,
        "provider_performance.pdf",
    )


def _filtered_claims(
    db: DbSession,
    current_user: CurrentUser,
    year: int | None,
    month: int | None,
    week: int | None,
    date_from: date | None,
    date_to: date | None,
    provider_id: int | None,
    status: str | None,
    organization_id: int | None,
) -> list[Claim]:
    statement = (
        select(Claim)
        .options(
            selectinload(Claim.provider),
            selectinload(Claim.rule_results),
            selectinload(Claim.documents),
        )
        .order_by(Claim.created_at)
    )
    if user_role_name(current_user) == "SUPER_ADMIN":
        if organization_id is not None:
            statement = statement.where(Claim.organization_id == organization_id)
    else:
        statement = statement.where(Claim.organization_id == current_user.organization_id)
    if provider_id is not None:
        statement = statement.where(Claim.provider_id == provider_id)
    if status:
        statement = statement.where(Claim.status == status)
    claims = list(db.scalars(statement).unique())
    return [
        claim
        for claim in claims
        if _matches_date_filters(claim.created_at, year, month, week, date_from, date_to)
    ]


def _matches_date_filters(
    value: datetime,
    year: int | None,
    month: int | None,
    week: int | None,
    date_from: date | None,
    date_to: date | None,
) -> bool:
    if year is not None and value.year != year:
        return False
    if month is not None and value.month != month:
        return False
    if week is not None and value.isocalendar().week != week:
        return False
    value_date = value.date()
    if date_from is not None and value_date < date_from:
        return False
    if date_to is not None and value_date > date_to:
        return False
    return True


def _organization_summary(claims: list[Claim]) -> dict[str, Any]:
    total = len(claims)
    passed = sum(1 for claim in claims if claim.status == "passed")
    failed = sum(1 for claim in claims if claim.status == "failed")
    pending = sum(1 for claim in claims if claim.status == "pending")
    top_failing_rules = [
        {"rule_name": name, "fail_count": count}
        for name, count in Counter(
            result.rule_name
            for claim in claims
            for result in claim.rule_results
            if not result.passed
        ).most_common(5)
    ]
    return {
        "total_claims": total,
        "passed_claims": passed,
        "failed_claims": failed,
        "pending_claims": pending,
        "ai_validated_claims": sum(1 for claim in claims if claim.ai_status == "VALIDATED"),
        "average_compliance_score": _average_score(claims),
        "pass_rate": round((passed / total) * 100, 2) if total else 0.0,
        "top_failing_rules": top_failing_rules,
    }


def _rule_failure_analysis(claims: list[Claim]) -> list[dict[str, Any]]:
    grouped: dict[str, list[RuleResult]] = defaultdict(list)
    for claim in claims:
        for result in claim.rule_results:
            grouped[result.rule_code].append(result)
    rows = []
    for rule_code, results in grouped.items():
        fail_count = sum(1 for result in results if not result.passed)
        pass_count = sum(1 for result in results if result.passed)
        total = len(results)
        first = results[0]
        rows.append(
            {
                "rule_id": first.rule_id,
                "rule_code": rule_code,
                "rule_name": first.rule_name,
                "fail_count": fail_count,
                "pass_count": pass_count,
                "total_count": total,
                "failure_rate": round((fail_count / total) * 100, 2) if total else 0.0,
                "priority": first.priority,
            }
        )
    return sorted(rows, key=lambda row: row["fail_count"], reverse=True)


def _provider_performance(claims: list[Claim]) -> list[dict[str, Any]]:
    grouped: dict[int, list[Claim]] = defaultdict(list)
    for claim in claims:
        grouped[claim.provider_id].append(claim)
    rows = []
    for provider_id, provider_claims in grouped.items():
        provider: Provider | None = provider_claims[0].provider
        passed = sum(1 for claim in provider_claims if claim.status == "passed")
        failed = sum(1 for claim in provider_claims if claim.status == "failed")
        failure_counter = Counter(
            result.rule_name
            for claim in provider_claims
            for result in claim.rule_results
            if not result.passed
        )
        rows.append(
            {
                "provider_id": provider_id,
                "provider_name": provider.name if provider else f"Provider #{provider_id}",
                "license": provider.license_number if provider else None,
                "credential": provider.license_type if provider else None,
                "total_claims": len(provider_claims),
                "passed_claims": passed,
                "failed_claims": failed,
                "average_compliance_score": _average_score(provider_claims),
                "pass_rate": round((passed / len(provider_claims)) * 100, 2)
                if provider_claims
                else 0.0,
                "most_common_failure": failure_counter.most_common(1)[0][0]
                if failure_counter
                else None,
            }
        )
    return sorted(rows, key=lambda row: row["total_claims"], reverse=True)


def _average_score(claims: list[Claim]) -> float:
    scores = [claim.compliance_score for claim in claims if claim.compliance_score is not None]
    return round(sum(scores) / len(scores), 2) if scores else 0.0


def _csv_response(rows: list[dict[str, Any]], filename: str) -> Response:
    output = StringIO()
    fieldnames = sorted({key for row in rows for key in row}) if rows else ["message"]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    if rows:
        writer.writerows(rows)
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _pdf_response(title: str, lines: list[str], filename: str) -> Response:
    return Response(
        content=simple_pdf(title, lines),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
