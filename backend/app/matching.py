import re
from difflib import SequenceMatcher
from typing import Optional

from .constants import (
    ABV_TOLERANCE,
    BRAND_REVIEW_THRESHOLD,
    CANONICAL_WARNING_TEXT,
    CLASS_TYPE_REVIEW_THRESHOLD,
    COUNTRY_OF_ORIGIN_REVIEW_THRESHOLD,
    PRODUCER_ADDRESS_REVIEW_THRESHOLD,
    VOLUME_UNIT_TO_ML,
    wine_abv_tolerance,
)
from .models import ApplicationData, ExtractedLabelData, FieldVerdict

_PERCENT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%")
_VOLUME_RE = re.compile(
    r"(\d+\s*/\s*\d+|\d+(?:\.\d+)?)\s*"
    r"(milliliters?|centiliters?|liters?|quarts?|pints?|gallons?|fl\.?\s*oz\.?|floz|cl|ml|qt|pt|gal|oz|l)"
)


def _collapse_whitespace(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


# Printed labels commonly use typographic quote glyphs (curly apostrophes,
# smart quotes) while application forms are typed with plain ASCII quotes.
# Treat them as equivalent so e.g. "Baker's" vs "Baker’s" isn't penalized.
_QUOTE_VARIANTS = str.maketrans({
    "‘": "'", "’": "'", "ʼ": "'", "`": "'",
    "“": '"', "”": '"',
})


def _normalize_quotes(s: str) -> str:
    return s.translate(_QUOTE_VARIANTS)


def _casefold_collapse(s: str) -> str:
    return _collapse_whitespace(_normalize_quotes(s)).casefold()


# Application forms frequently drop the trailing possessive on a brand name
# (e.g. "Jack Daniel" for a label reading "Jack Daniel's") even though it's
# clearly the same brand. Strip a trailing possessive before comparing so
# that alone doesn't push an otherwise-identical brand name into review.
_TRAILING_POSSESSIVE_RE = re.compile(r"'s\s*$", re.IGNORECASE)


def _strip_trailing_possessive(s: str) -> str:
    return _TRAILING_POSSESSIVE_RE.sub("", s)


def fuzzy_ratio(a: str, b: str) -> float:
    return SequenceMatcher(None, _casefold_collapse(a), _casefold_collapse(b)).ratio()


def parse_percentage(text: Optional[str]) -> Optional[float]:
    if not text:
        return None
    match = _PERCENT_RE.search(text)
    return float(match.group(1)) if match else None


def parse_volume_ml(text: Optional[str]) -> Optional[float]:
    if not text:
        return None
    match = _VOLUME_RE.search(text.lower())
    if not match:
        return None
    quantity = match.group(1)
    if "/" in quantity:
        numerator, denominator = quantity.split("/")
        value = float(numerator) / float(denominator)
    else:
        value = float(quantity)
    unit = match.group(2).replace(".", "").replace(" ", "")
    factor = VOLUME_UNIT_TO_ML.get(unit)
    return value * factor if factor is not None else None


def _text_field_verdict(
    field: str, label: str, submitted: str, extracted: Optional[str], threshold: float,
    ignore_trailing_possessive: bool = False,
) -> FieldVerdict:
    if extracted is None:
        return FieldVerdict(
            field=field,
            label=label,
            submitted_value=submitted,
            extracted_value=None,
            status="review",
            detail=f"Could not read {label.lower()} from the label image — verify manually.",
        )

    submitted_norm = _casefold_collapse(submitted)
    extracted_norm = _casefold_collapse(extracted)

    if submitted_norm == extracted_norm:
        if submitted.strip() == extracted.strip():
            return FieldVerdict(
                field=field, label=label, submitted_value=submitted, extracted_value=extracted,
                status="match", detail=f"{label} matches the application exactly.",
            )
        return FieldVerdict(
            field=field, label=label, submitted_value=submitted, extracted_value=extracted,
            status="match",
            detail=f"{label} matches the application (differs only in letter case).",
        )

    if ignore_trailing_possessive and (
        _strip_trailing_possessive(submitted_norm) == _strip_trailing_possessive(extracted_norm)
    ):
        return FieldVerdict(
            field=field, label=label, submitted_value=submitted, extracted_value=extracted,
            status="match",
            detail=f"{label} matches the application (differs only by a trailing possessive \"'s\").",
        )

    ratio = fuzzy_ratio(submitted, extracted)
    if ratio >= threshold:
        return FieldVerdict(
            field=field, label=label, submitted_value=submitted, extracted_value=extracted,
            status="review",
            detail=f"{label} is a close but not exact match ({ratio:.0%} similar) — confirm by eye.",
        )
    return FieldVerdict(
        field=field, label=label, submitted_value=submitted, extracted_value=extracted,
        status="mismatch",
        detail=f"{label} on the label does not match the application.",
    )


def compare_brand_name(app: ApplicationData, extracted: ExtractedLabelData) -> FieldVerdict:
    return _text_field_verdict(
        "brand_name", "Brand name", app.brand_name, extracted.brand_name, BRAND_REVIEW_THRESHOLD,
        ignore_trailing_possessive=True,
    )


def compare_class_type(app: ApplicationData, extracted: ExtractedLabelData) -> FieldVerdict:
    return _text_field_verdict(
        "class_type", "Class/type", app.class_type, extracted.class_type, CLASS_TYPE_REVIEW_THRESHOLD
    )


def compare_country_of_origin(app: ApplicationData, extracted: ExtractedLabelData) -> FieldVerdict:
    return _text_field_verdict(
        "country_of_origin", "Country of origin", app.country_of_origin, extracted.country_of_origin,
        COUNTRY_OF_ORIGIN_REVIEW_THRESHOLD,
    )


def compare_producer_name_address(app: ApplicationData, extracted: ExtractedLabelData) -> FieldVerdict:
    return _text_field_verdict(
        "producer_name_address", "Producer name/address", app.producer_name_address,
        extracted.producer_name_address, PRODUCER_ADDRESS_REVIEW_THRESHOLD,
    )


def compare_alcohol_content(app: ApplicationData, extracted: ExtractedLabelData) -> FieldVerdict:
    submitted_pct = parse_percentage(app.alcohol_content)
    extracted_pct = parse_percentage(extracted.alcohol_content)

    if extracted.alcohol_content is None or extracted_pct is None:
        return FieldVerdict(
            field="alcohol_content", label="Alcohol content",
            submitted_value=app.alcohol_content, extracted_value=extracted.alcohol_content,
            status="review",
            detail="Could not read a percentage value from the label — verify manually.",
        )
    if submitted_pct is None:
        return FieldVerdict(
            field="alcohol_content", label="Alcohol content",
            submitted_value=app.alcohol_content, extracted_value=extracted.alcohol_content,
            status="review",
            detail="Application alcohol content isn't a recognizable percentage — verify manually.",
        )

    if app.beverage_type == "wine":
        tolerance = wine_abv_tolerance(submitted_pct)
    else:
        tolerance = ABV_TOLERANCE.get(app.beverage_type, 0.15)
    diff = abs(submitted_pct - extracted_pct)
    if diff <= tolerance:
        status = "match"
        detail = f"Label ABV ({extracted_pct}%) matches application ({submitted_pct}%) within {tolerance} pt tolerance."
    elif diff <= tolerance * 2:
        status = "review"
        detail = (
            f"Label ABV ({extracted_pct}%) differs from application ({submitted_pct}%) "
            f"by {diff:.2f} pts, just outside the {tolerance} pt tolerance — confirm by eye."
        )
    else:
        status = "mismatch"
        detail = f"Label ABV ({extracted_pct}%) does not match application ({submitted_pct}%)."

    return FieldVerdict(
        field="alcohol_content", label="Alcohol content",
        submitted_value=app.alcohol_content, extracted_value=extracted.alcohol_content,
        status=status, detail=detail,
    )


def compare_net_contents(app: ApplicationData, extracted: ExtractedLabelData) -> FieldVerdict:
    submitted_ml = parse_volume_ml(app.net_contents)
    extracted_ml = parse_volume_ml(extracted.net_contents)

    if extracted.net_contents is None or extracted_ml is None:
        return FieldVerdict(
            field="net_contents", label="Net contents",
            submitted_value=app.net_contents, extracted_value=extracted.net_contents,
            status="review",
            detail="Could not read a volume from the label — verify manually.",
        )
    if submitted_ml is None:
        return FieldVerdict(
            field="net_contents", label="Net contents",
            submitted_value=app.net_contents, extracted_value=extracted.net_contents,
            status="review",
            detail="Application net contents isn't a recognizable volume — verify manually.",
        )

    if abs(submitted_ml - extracted_ml) < 0.5:
        status, detail = "match", "Net contents matches the application."
    else:
        status, detail = "mismatch", "Net contents on the label does not match the application."

    return FieldVerdict(
        field="net_contents", label="Net contents",
        submitted_value=app.net_contents, extracted_value=extracted.net_contents,
        status=status, detail=detail,
    )


def compare_warning_statement(extracted: ExtractedLabelData) -> FieldVerdict:
    extracted_text = extracted.government_warning_text
    if not extracted_text:
        return FieldVerdict(
            field="government_warning", label="Government warning",
            submitted_value=CANONICAL_WARNING_TEXT, extracted_value=None,
            status="mismatch",
            detail="No government warning statement was found on the label.",
        )

    normalized_extracted = _collapse_whitespace(extracted_text)
    normalized_canonical = _collapse_whitespace(CANONICAL_WARNING_TEXT)

    if normalized_extracted == normalized_canonical:
        status = "match"
        detail = "Government warning statement is present and matches the required wording exactly, including case."
    elif normalized_extracted.casefold() == normalized_canonical.casefold():
        status = "mismatch"
        detail = (
            "Government warning text is correct but capitalization does not match the required "
            "format (the statement must appear exactly as prescribed, including the "
            '"GOVERNMENT WARNING:" heading in full capitals).'
        )
    else:
        ratio = fuzzy_ratio(normalized_extracted, normalized_canonical)
        if ratio >= 0.9:
            status = "mismatch"
            detail = "Government warning statement is close to the required text but contains wording differences."
        else:
            status = "mismatch"
            detail = "Government warning statement is missing, incomplete, or substantially altered."

    return FieldVerdict(
        field="government_warning", label="Government warning",
        submitted_value=CANONICAL_WARNING_TEXT, extracted_value=extracted_text,
        status=status, detail=detail,
    )


def build_field_verdicts(app: ApplicationData, extracted: ExtractedLabelData) -> list[FieldVerdict]:
    fields = [
        compare_brand_name(app, extracted),
        compare_class_type(app, extracted),
        compare_alcohol_content(app, extracted),
        compare_net_contents(app, extracted),
        compare_warning_statement(extracted),
    ]
    # These are optional application fields (e.g. not applicable to domestic
    # products) — only compare them when the application actually submitted
    # a value, so their absence doesn't get flagged as a mismatch.
    if app.country_of_origin and app.country_of_origin.strip():
        fields.append(compare_country_of_origin(app, extracted))
    if app.producer_name_address and app.producer_name_address.strip():
        fields.append(compare_producer_name_address(app, extracted))
    return fields


def overall_status_from_fields(fields: list[FieldVerdict]) -> str:
    statuses = {f.status for f in fields}
    if "mismatch" in statuses:
        return "fail"
    if "review" in statuses:
        return "needs_review"
    return "pass"
