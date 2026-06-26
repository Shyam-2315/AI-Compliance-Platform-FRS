import re
from dataclasses import asdict, dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class ExtractedClaimFields:
    cpt_codes: list[str]
    diagnosis_codes: list[str]
    place_of_service: str | None
    duration_minutes: int | None
    has_signature: bool
    has_dla20: bool
    has_treatment_plan: bool
    has_progress_note: bool
    service_date: date | None

    def to_dict(self) -> dict:
        data = asdict(self)
        if self.service_date is not None:
            data["service_date"] = self.service_date
        return data


CPT_PATTERN = re.compile(r"\b(?:CPT(?:\s*code)?[:#\s-]*)?([0-9]{5})\b", re.IGNORECASE)
DX_PATTERN = re.compile(
    r"\b(?:DX|diagnosis(?:\s*code)?|ICD-?10)?[:#\s-]*([A-TV-Z][0-9][0-9A-Z](?:\.[0-9A-Z]{1,4})?)\b",
    re.IGNORECASE,
)
POS_PATTERN = re.compile(
    r"\b(?:place\s+of\s+service|POS)[:#\s-]*(0[2-9]|1[0-9]|[2-9][0-9])\b",
    re.IGNORECASE,
)
DURATION_PATTERN = re.compile(
    r"\b(?:duration|time|session(?:\s+length)?)[:#\s-]*(\d{1,3})\s*(?:minutes?|mins?|min)\b",
    re.IGNORECASE,
)
SERVICE_DATE_PATTERNS = [
    re.compile(r"\b(?:service\s+date|date\s+of\s+service|DOS)[:#\s-]*(\d{4}-\d{2}-\d{2})\b", re.I),
    re.compile(
        r"\b(?:service\s+date|date\s+of\s+service|DOS)[:#\s-]*(\d{1,2}/\d{1,2}/\d{4})\b",
        re.I,
    ),
]


def extract_claim_fields(text: str) -> ExtractedClaimFields:
    normalized_text = text or ""
    lower_text = normalized_text.lower()

    cpt_codes = _unique(CPT_PATTERN.findall(normalized_text))
    diagnosis_codes = _unique(code.upper() for code in DX_PATTERN.findall(normalized_text))
    duration_match = DURATION_PATTERN.search(normalized_text)

    return ExtractedClaimFields(
        cpt_codes=cpt_codes,
        diagnosis_codes=diagnosis_codes,
        place_of_service=_first_match(POS_PATTERN, normalized_text),
        duration_minutes=int(duration_match.group(1)) if duration_match else None,
        has_signature=bool(
            re.search(r"\b(signature|signed\s+by|electronically\s+signed)\b", normalized_text, re.I)
        ),
        has_dla20=bool(re.search(r"\bDLA[-\s]?20\b", normalized_text, re.I)),
        has_treatment_plan="treatment plan" in lower_text,
        has_progress_note="progress note" in lower_text or "clinical note" in lower_text,
        service_date=_extract_service_date(normalized_text),
    )


def extract_claim_fields_from_documents(texts: list[str]) -> ExtractedClaimFields:
    return extract_claim_fields("\n\n".join(text for text in texts if text))


def _unique(values) -> list[str]:
    seen: set[str] = set()
    results: list[str] = []
    for value in values:
        normalized = str(value).strip().upper()
        if normalized and normalized not in seen:
            seen.add(normalized)
            results.append(normalized)
    return results


def _first_match(pattern: re.Pattern, text: str) -> str | None:
    match = pattern.search(text)
    return match.group(1) if match else None


def _extract_service_date(text: str) -> date | None:
    for pattern in SERVICE_DATE_PATTERNS:
        match = pattern.search(text)
        if not match:
            continue
        value = match.group(1)
        for date_format in ("%Y-%m-%d", "%m/%d/%Y"):
            try:
                return datetime.strptime(value, date_format).date()
            except ValueError:
                continue
    return None
