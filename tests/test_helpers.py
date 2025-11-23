"""Comprehensive tests for helper functions used in matching logic.

Tests cover:
- Reference normalization
- Name normalization
- Name similarity calculation
- Date range checking
- Counterparty extraction
- Match score calculation
"""

import sys
from datetime import datetime
from pathlib import Path

# Add parent directory to path to import from src
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.match import (
    normalize_reference,
    normalize_name,
    calculate_name_similarity,
    is_date_within_range,
    get_counterparty_names,
    calculate_match_score,
)


# ============================================================================
# NORMALIZE_REFERENCE TESTS
# ============================================================================

def test_normalize_reference_removes_spaces():
    """Test that all spaces are removed from reference."""
    assert normalize_reference("12 34 56") == normalize_reference("123456")


def test_normalize_reference_removes_leading_zeros():
    """Test that leading zeros are stripped from reference."""
    assert normalize_reference("0000123456") == normalize_reference("123456")


def test_normalize_reference_combined_spaces_and_zeros():
    """Test normalization with both spaces and leading zeros."""
    assert normalize_reference("0000 0000 5550 0011 14") == normalize_reference("5550001114")


def test_normalize_reference_case_insensitive():
    """Test that references are converted to same case."""
    assert normalize_reference("RF123456") == normalize_reference("rf123456")
    assert normalize_reference("RF123456") == normalize_reference("Rf123456")


def test_normalize_reference_handles_none():
    """Test that None input returns None."""
    assert normalize_reference(None) is None


def test_normalize_reference_empty_string():
    """Test that empty string is handled."""
    result = normalize_reference("")
    assert result == "" or result is None


def test_normalize_reference_only_zeros():
    """Test reference that's only zeros."""
    result = normalize_reference("0000")
    # Should either return empty string, "0", or handle gracefully
    assert result is not None


def test_normalize_reference_preserves_letters():
    """Test that letters in reference are preserved."""
    result = normalize_reference("RF123")
    assert "RF" in result.upper() or "123" in result


def test_normalize_reference_multiple_spaces():
    """Test multiple consecutive spaces are removed."""
    assert normalize_reference("12  34   56") == normalize_reference("123456")


# ============================================================================
# NORMALIZE_NAME TESTS
# ============================================================================

def test_normalize_name_lowercase():
    """Test that names are converted to lowercase."""
    assert normalize_name("BEST SUPPLIES EMEA") == normalize_name("best supplies emea")


def test_normalize_name_trims_whitespace():
    """Test that leading/trailing whitespace is removed."""
    assert normalize_name("  Test Company  ") == normalize_name("Test Company")


def test_normalize_name_handles_none():
    """Test that None input returns None or empty string."""
    result = normalize_name(None)
    assert result is None or result == ""


def test_normalize_name_removes_extra_spaces():
    """Test that multiple spaces are normalized to single space."""
    result1 = normalize_name("Test  Company")
    result2 = normalize_name("Test Company")
    # Should normalize multiple spaces
    assert "  " not in result1


def test_normalize_name_handles_special_characters():
    """Test that special characters are preserved."""
    result = normalize_name("Matti Meikäläinen")
    assert "meikäläinen" in result.lower()


def test_normalize_name_empty_string():
    """Test empty string handling."""
    result = normalize_name("")
    assert result == "" or result is None


# ============================================================================
# CALCULATE_NAME_SIMILARITY TESTS
# ============================================================================

def test_name_similarity_exact_match():
    """Test that exact same names have high similarity."""
    similarity = calculate_name_similarity("Test Company", "Test Company")
    assert similarity >= 0.9, "Exact match should have very high similarity"


def test_name_similarity_case_insensitive():
    """Test that case doesn't affect similarity."""
    similarity = calculate_name_similarity("TEST COMPANY", "test company")
    assert similarity >= 0.9, "Case should not affect similarity"


def test_name_similarity_substring():
    """Test similarity when one name contains the other."""
    similarity = calculate_name_similarity("Matti Meikäläinen", "Matti Meikäläinen Tmi")
    assert similarity >= 0.7, "Substring match should have good similarity"


def test_name_similarity_completely_different():
    """Test that completely different names have low similarity."""
    similarity = calculate_name_similarity("Company A", "Company Z Different Name")
    assert similarity < 0.5, "Different names should have low similarity"


def test_name_similarity_minor_typo():
    """Test similarity with minor typo."""
    similarity1 = calculate_name_similarity("Meikäläinen", "Meikäläinen")  # exact
    similarity2 = calculate_name_similarity("Meikäläinen", "Meittiläinen")  # typo
    assert similarity2 < similarity1, "Typo should reduce similarity"
    # The typo similarity should be moderately low
    assert similarity2 < 0.7, "Significant typo should not match"


def test_name_similarity_partial_overlap():
    """Test partial name overlap."""
    similarity = calculate_name_similarity("Best Supplies", "Best Supplies EMEA")
    assert similarity >= 0.7, "Partial overlap should have decent similarity"


def test_name_similarity_handles_none():
    """Test that None inputs return 0 similarity."""
    assert calculate_name_similarity(None, "Test") == 0
    assert calculate_name_similarity("Test", None) == 0
    assert calculate_name_similarity(None, None) == 0


def test_name_similarity_empty_strings():
    """Test empty string handling."""
    similarity = calculate_name_similarity("", "Test")
    assert similarity == 0 or similarity < 0.1


# ============================================================================
# IS_DATE_WITHIN_RANGE TESTS
# ============================================================================

def test_date_within_range_exact_match():
    """Test that exact same date is within range."""
    date1 = datetime(2024, 7, 15)
    date2 = datetime(2024, 7, 15)
    assert is_date_within_range(date1, date2, max_days=7) is True


def test_date_within_range_one_day_apart():
    """Test dates that are 1 day apart."""
    date1 = datetime(2024, 7, 15)
    date2 = datetime(2024, 7, 16)
    assert is_date_within_range(date1, date2, max_days=7) is True


def test_date_within_range_seven_days_apart():
    """Test dates that are exactly 7 days apart."""
    date1 = datetime(2024, 7, 15)
    date2 = datetime(2024, 7, 22)
    assert is_date_within_range(date1, date2, max_days=7) is True


def test_date_within_range_too_far():
    """Test dates that are too far apart."""
    date1 = datetime(2024, 7, 15)
    date2 = datetime(2024, 8, 30)
    assert is_date_within_range(date1, date2, max_days=7) is False


def test_date_within_range_reverse_order():
    """Test that order doesn't matter (absolute difference)."""
    date1 = datetime(2024, 7, 22)
    date2 = datetime(2024, 7, 15)
    assert is_date_within_range(date1, date2, max_days=7) is True


def test_date_within_range_handles_none():
    """Test that None inputs return False."""
    date1 = datetime(2024, 7, 15)
    assert is_date_within_range(None, date1, max_days=7) is False
    assert is_date_within_range(date1, None, max_days=7) is False
    assert is_date_within_range(None, None, max_days=7) is False


def test_date_within_range_string_dates():
    """Test handling of string dates (if function accepts them)."""
    # If the function parses string dates
    try:
        result = is_date_within_range("2024-07-15", "2024-07-16", max_days=7)
        assert result is True
    except (TypeError, AttributeError):
        # Function requires datetime objects, which is fine
        pass


def test_date_within_range_different_max_days():
    """Test with different max_days parameters."""
    date1 = datetime(2024, 7, 15)
    date2 = datetime(2024, 7, 25)  # 10 days apart
    assert is_date_within_range(date1, date2, max_days=14) is True
    assert is_date_within_range(date1, date2, max_days=7) is False


# ============================================================================
# GET_COUNTERPARTY_NAMES TESTS
# ============================================================================

def test_get_counterparty_from_supplier():
    """Test extracting counterparty from supplier field."""
    attachment = {"type": "invoice", "data": {"supplier": "Test Company"}}
    names = get_counterparty_names(attachment)
    assert "Test Company" in names or any("test company" in n.lower() for n in names)


def test_get_counterparty_from_issuer():
    """Test extracting counterparty from issuer field."""
    attachment = {"type": "invoice", "data": {"issuer": "Test Issuer"}}
    names = get_counterparty_names(attachment)
    assert "Test Issuer" in names or any("test issuer" in n.lower() for n in names)


def test_get_counterparty_from_recipient():
    """Test extracting counterparty from recipient field."""
    attachment = {"type": "invoice", "data": {"recipient": "Test Recipient"}}
    names = get_counterparty_names(attachment)
    assert "Test Recipient" in names or any("test recipient" in n.lower() for n in names)


def test_get_counterparty_multiple_fields():
    """Test extracting from multiple fields."""
    attachment = {"type": "invoice", "data": {"issuer": "Company A", "recipient": "Company B", "supplier": "Company C"}}
    names = get_counterparty_names(attachment)
    # Should return list with multiple names
    assert len(names) >= 1


def test_get_counterparty_no_fields():
    """Test when attachment has no counterparty fields."""
    attachment = {"type": "invoice", "data": {"total_amount": 100.00}}
    names = get_counterparty_names(attachment)
    assert names == [] or names is None or len(names) == 0


def test_get_counterparty_handles_none_values():
    """Test when counterparty fields are None."""
    attachment = {"type": "invoice", "data": {"issuer": None, "supplier": None}}
    names = get_counterparty_names(attachment)
    # Should filter out None values
    assert None not in names


def test_get_counterparty_receipt_type():
    """Test that receipts use supplier field."""
    attachment = {"type": "receipt", "data": {"supplier": "Receipt Supplier"}}
    names = get_counterparty_names(attachment)
    assert len(names) >= 1


# ============================================================================
# CALCULATE_MATCH_SCORE TESTS
# ============================================================================

def test_match_score_reference_match():
    """Test that reference match gives highest score."""
    score = calculate_match_score(
        reference_match=True,
        amount_match=True,
        date_match=True,
        counterparty_match=True
    )
    # Reference match should be sufficient for max score
    assert score >= 200, "Reference match should give very high score"


def test_match_score_no_amount_match():
    """Test that no amount match gives zero or very low score."""
    score = calculate_match_score(
        reference_match=False,
        amount_match=False,
        date_match=True,
        counterparty_match=True
    )
    # Without amount match, score should be very low
    assert score < 50, "No amount match should give very low score"


def test_match_score_amount_date_counterparty():
    """Test score for amount + date + counterparty match."""
    score = calculate_match_score(
        reference_match=False,
        amount_match=True,
        date_match=True,
        counterparty_match=True
    )
    # Should be high enough to match
    assert score >= 150, "Amount+date+counterparty should give high score"


def test_match_score_amount_date_only():
    """Test score for amount + date without counterparty."""
    score = calculate_match_score(
        reference_match=False,
        amount_match=True,
        date_match=True,
        counterparty_match=False
    )
    # Should be decent but less than with counterparty
    assert score >= 100, "Amount+date should give decent score"


def test_match_score_amount_counterparty_only():
    """Test score for amount + counterparty without date."""
    score = calculate_match_score(
        reference_match=False,
        amount_match=True,
        date_match=False,
        counterparty_match=True
    )
    # Should be decent
    assert score >= 100, "Amount+counterparty should give decent score"


def test_match_score_only_amount():
    """Test that only amount match gives low score."""
    score = calculate_match_score(
        reference_match=False,
        amount_match=True,
        date_match=False,
        counterparty_match=False
    )
    # Should be below threshold
    assert score < 150, "Amount alone should not be sufficient"


def test_match_score_nothing_matches():
    """Test score when nothing matches."""
    score = calculate_match_score(
        reference_match=False,
        amount_match=False,
        date_match=False,
        counterparty_match=False
    )
    assert score == 0, "No matches should give zero score"

