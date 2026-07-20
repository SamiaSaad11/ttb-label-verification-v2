from app.matching import (
    build_field_verdicts,
    compare_alcohol_content,
    compare_brand_name,
    compare_country_of_origin,
    compare_net_contents,
    compare_producer_name_address,
    compare_warning_statement,
    parse_percentage,
    parse_volume_ml,
)
from app.constants import CANONICAL_WARNING_TEXT
from app.models import ApplicationData, ExtractedLabelData


def _app(**overrides):
    base = dict(
        beverage_type="distilled_spirits",
        brand_name="OLD TOM DISTILLERY",
        class_type="Kentucky Straight Bourbon Whiskey",
        alcohol_content="45% Alc./Vol. (90 Proof)",
        net_contents="750 mL",
    )
    base.update(overrides)
    return ApplicationData(**base)


def test_brand_name_case_only_difference_is_a_match():
    app_data = _app(brand_name="STONE'S THROW")
    extracted = ExtractedLabelData(brand_name="Stone's Throw")
    verdict = compare_brand_name(app_data, extracted)
    assert verdict.status == "match"
    assert "case" in verdict.detail.lower()


def test_brand_name_curly_vs_straight_apostrophe_is_a_match():
    app_data = _app(brand_name="Baker's")
    extracted = ExtractedLabelData(brand_name="Baker’s")
    verdict = compare_brand_name(app_data, extracted)
    assert verdict.status == "match"


def test_brand_name_missing_trailing_possessive_is_a_match():
    app_data = _app(brand_name="Jack Daniel")
    extracted = ExtractedLabelData(brand_name="JACK DANIEL'S")
    verdict = compare_brand_name(app_data, extracted)
    assert verdict.status == "match"
    assert "possessive" in verdict.detail.lower()


def test_brand_name_extra_trailing_possessive_is_a_match():
    app_data = _app(brand_name="Old Tom's")
    extracted = ExtractedLabelData(brand_name="Old Tom")
    verdict = compare_brand_name(app_data, extracted)
    assert verdict.status == "match"


def test_brand_name_completely_different_is_a_mismatch():
    app_data = _app(brand_name="OLD TOM DISTILLERY")
    extracted = ExtractedLabelData(brand_name="Riverside Cellars")
    verdict = compare_brand_name(app_data, extracted)
    assert verdict.status == "mismatch"


def test_brand_name_near_miss_needs_review():
    app_data = _app(brand_name="Old Tom Distillery Co.")
    extracted = ExtractedLabelData(brand_name="Old Tom Distillery")
    verdict = compare_brand_name(app_data, extracted)
    assert verdict.status in ("match", "review")


def test_warning_statement_exact_match():
    extracted = ExtractedLabelData(government_warning_text=CANONICAL_WARNING_TEXT)
    verdict = compare_warning_statement(extracted)
    assert verdict.status == "match"


def test_warning_statement_title_case_heading_is_rejected():
    bad_text = CANONICAL_WARNING_TEXT.replace("GOVERNMENT WARNING:", "Government Warning:")
    extracted = ExtractedLabelData(government_warning_text=bad_text)
    verdict = compare_warning_statement(extracted)
    assert verdict.status == "mismatch"
    assert "capitalization" in verdict.detail.lower()


def test_warning_statement_missing():
    extracted = ExtractedLabelData(government_warning_text=None)
    verdict = compare_warning_statement(extracted)
    assert verdict.status == "mismatch"


def test_alcohol_content_within_tolerance():
    app_data = _app(alcohol_content="45% Alc./Vol.")
    extracted = ExtractedLabelData(alcohol_content="45.1% Alc./Vol. (90.2 Proof)")
    verdict = compare_alcohol_content(app_data, extracted)
    assert verdict.status == "match"


def test_alcohol_content_out_of_tolerance():
    app_data = _app(alcohol_content="45% Alc./Vol.")
    extracted = ExtractedLabelData(alcohol_content="40% Alc./Vol. (80 Proof)")
    verdict = compare_alcohol_content(app_data, extracted)
    assert verdict.status == "mismatch"


def test_wine_abv_at_or_below_14_percent_uses_1_5_point_tolerance():
    app_data = _app(beverage_type="wine", alcohol_content="13% Alc./Vol.")
    extracted = ExtractedLabelData(alcohol_content="14.4% Alc./Vol.")  # 1.4 pt diff
    verdict = compare_alcohol_content(app_data, extracted)
    assert verdict.status == "match"


def test_wine_abv_above_14_percent_uses_1_0_point_tolerance():
    app_data = _app(beverage_type="wine", alcohol_content="15% Alc./Vol.")
    extracted = ExtractedLabelData(alcohol_content="17.5% Alc./Vol.")  # 2.5 pt diff
    verdict = compare_alcohol_content(app_data, extracted)
    assert verdict.status == "mismatch"


def test_net_contents_unit_conversion_match():
    app_data = _app(net_contents="750 mL")
    extracted = ExtractedLabelData(net_contents="0.75 L")
    verdict = compare_net_contents(app_data, extracted)
    assert verdict.status == "match"


def test_net_contents_mismatch():
    app_data = _app(net_contents="750 mL")
    extracted = ExtractedLabelData(net_contents="700 mL")
    verdict = compare_net_contents(app_data, extracted)
    assert verdict.status == "mismatch"


def test_parse_percentage():
    assert parse_percentage("45% Alc./Vol. (90 Proof)") == 45.0
    assert parse_percentage(None) is None
    assert parse_percentage("no number here") is None


def test_parse_volume_ml():
    assert parse_volume_ml("750 mL") == 750.0
    assert parse_volume_ml("1 L") == 1000.0
    assert abs(parse_volume_ml("12 fl. oz.") - 354.882) < 0.01
    assert parse_volume_ml("70cl") == 700.0
    assert abs(parse_volume_ml("3/4 Qt.") - 709.76) < 0.01
    assert parse_volume_ml("1 quart") == 946.352946


def test_net_contents_quart_vs_centiliter_is_a_genuine_mismatch():
    app_data = _app(net_contents="70cl")
    extracted = ExtractedLabelData(net_contents="3/4 Qt.")
    verdict = compare_net_contents(app_data, extracted)
    assert verdict.status == "mismatch"
    assert verdict.detail != "Could not read a volume from the label — verify manually."


def test_net_contents_centiliters_match():
    app_data = _app(net_contents="70cl")
    extracted = ExtractedLabelData(net_contents="70cl")
    verdict = compare_net_contents(app_data, extracted)
    assert verdict.status == "match"


def test_country_of_origin_case_only_difference_is_a_match():
    app_data = _app(country_of_origin="Product of Scotland")
    extracted = ExtractedLabelData(country_of_origin="PRODUCT OF SCOTLAND")
    verdict = compare_country_of_origin(app_data, extracted)
    assert verdict.status == "match"


def test_country_of_origin_mismatch():
    app_data = _app(country_of_origin="Product of Scotland")
    extracted = ExtractedLabelData(country_of_origin="Hecho en Mexico")
    verdict = compare_country_of_origin(app_data, extracted)
    assert verdict.status == "mismatch"


def test_producer_name_address_close_match_needs_review():
    app_data = _app(producer_name_address="Old Tom Distillery, Bardstown, KY")
    extracted = ExtractedLabelData(producer_name_address="Old Tom Distillery, Bardstown, Kentucky")
    verdict = compare_producer_name_address(app_data, extracted)
    assert verdict.status in ("match", "review")


def test_optional_fields_omitted_when_not_submitted_on_application():
    app_data = _app()  # no country_of_origin / producer_name_address
    extracted = ExtractedLabelData(
        brand_name="OLD TOM DISTILLERY",
        class_type="Kentucky Straight Bourbon Whiskey",
        alcohol_content="45% Alc./Vol. (90 Proof)",
        net_contents="750 mL",
        government_warning_text=CANONICAL_WARNING_TEXT,
        country_of_origin="Product of Scotland",  # present on label but not asked about
    )
    fields = build_field_verdicts(app_data, extracted)
    field_names = {f.field for f in fields}
    assert "country_of_origin" not in field_names
    assert "producer_name_address" not in field_names


def test_build_field_verdicts_all_good_is_pass():
    app_data = _app()
    extracted = ExtractedLabelData(
        brand_name="OLD TOM DISTILLERY",
        class_type="Kentucky Straight Bourbon Whiskey",
        alcohol_content="45% Alc./Vol. (90 Proof)",
        net_contents="750 mL",
        government_warning_text=CANONICAL_WARNING_TEXT,
    )
    fields = build_field_verdicts(app_data, extracted)
    assert all(f.status == "match" for f in fields)
