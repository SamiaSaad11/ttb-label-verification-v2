"""
Domain constants for TTB label verification.

The canonical warning text and ABV tolerances below are simplified for
prototype purposes. Before any real compliance use, both should be checked
against the authoritative text at 27 CFR 16.21 (warning statement) and the
relevant tolerance provisions for each beverage category.
See README "Assumptions & Limitations" for details.
"""

# Required verbatim warning statement (27 CFR 16.21), all alcoholic beverages.
CANONICAL_WARNING_TEXT = (
    "GOVERNMENT WARNING: (1) According to the Surgeon General, women should "
    "not drink alcoholic beverages during pregnancy because of the risk of "
    "birth defects. (2) Consumption of alcoholic beverages impairs your "
    "ability to drive a car or operate machinery, and may cause health "
    "problems."
)

BEVERAGE_TYPES = ("distilled_spirits", "wine", "beer")

# Absolute percentage-point tolerance allowed between the stated and the
# labeled ABV, per beverage category.
ABV_TOLERANCE = {
    "distilled_spirits": 0.15,
    "beer": 0.3,
}

# Wine ABV tolerance steps down above 14% (27 CFR 4.36(a)): 1.5 pts at or
# below 14% ABV, 1.0 pts above it. List of (upper_bound_inclusive, tolerance)
# checked in order; the last entry's bound covers everything above it.
WINE_ABV_TOLERANCE_BRACKETS = (
    (14.0, 1.5),
    (float("inf"), 1.0),
)


def wine_abv_tolerance(abv_percent: float) -> float:
    for upper_bound, tolerance in WINE_ABV_TOLERANCE_BRACKETS:
        if abv_percent <= upper_bound:
            return tolerance
    return WINE_ABV_TOLERANCE_BRACKETS[-1][1]

# Volume unit token (lowercase, spaces/periods stripped) -> milliliters.
VOLUME_UNIT_TO_ML = {
    "ml": 1.0,
    "milliliter": 1.0,
    "milliliters": 1.0,
    "cl": 10.0,
    "centiliter": 10.0,
    "centiliters": 10.0,
    "l": 1000.0,
    "liter": 1000.0,
    "liters": 1000.0,
    "floz": 29.5735,
    "oz": 29.5735,
    "pt": 473.176473,
    "pint": 473.176473,
    "pints": 473.176473,
    "qt": 946.352946,
    "quart": 946.352946,
    "quarts": 946.352946,
    "gal": 3785.411784,
    "gallon": 3785.411784,
    "gallons": 3785.411784,
}

# Fuzzy-match similarity thresholds (0-1 scale, difflib ratio).
BRAND_REVIEW_THRESHOLD = 0.80
CLASS_TYPE_REVIEW_THRESHOLD = 0.75
# Addresses/country strings tolerate more formatting drift (line breaks,
# abbreviations like "St." vs "Street") before a genuine mismatch matters.
COUNTRY_OF_ORIGIN_REVIEW_THRESHOLD = 0.75
PRODUCER_ADDRESS_REVIEW_THRESHOLD = 0.65
