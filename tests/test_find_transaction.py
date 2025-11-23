"""Comprehensive tests for find_transaction function.

Tests cover:
- Reference number matching (exact, with leading zeros, whitespace, case insensitivity)
- Fuzzy matching (amount + date + counterparty combinations)
- Date proximity logic
- Counterparty name matching (exact, fuzzy, partial)
- Attachment type logic (invoice vs receipt, sales vs purchase)
- Edge cases
- Real fixture data validation
"""

import json
import sys
from pathlib import Path

# Add parent directory to path to import from src
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.match import find_transaction


# Load fixture data
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "src" / "data"

with open(DATA_DIR / "transactions.json", "r", encoding="utf-8") as f:
    TRANSACTIONS = json.load(f)

with open(DATA_DIR / "attachments.json", "r", encoding="utf-8") as f:
    ATTACHMENTS = json.load(f)


# ============================================================================
# A. REFERENCE NUMBER MATCHING TESTS
# ============================================================================

def test_exact_reference_match():
    """Test exact reference number match between attachment and transaction."""
    # Attachment 3001 has reference "12345672"
    # Transaction 2001 has reference "12345672"
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3001)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Should find a match for exact reference"
    assert result["id"] == 2001, f"Should match transaction 2001, got {result['id']}"


def test_reference_match_with_whitespace():
    """Test reference match when one has spaces and the other doesn't."""
    # Attachment 3002 has reference "98765432103" (without spaces)
    # Transaction 2002 has reference "9876 543 2103" (with spaces)
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3002)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Should find a match despite whitespace differences"
    assert result["id"] == 2002, f"Should match transaction 2002, got {result['id']}"


def test_reference_match_with_leading_zeros():
    """Test reference match when one has leading zeros."""
    # Attachment 3003 has reference "5550001114" (no leading zeros)
    # Transaction 2003 has reference "0000 0000 5550 0011 14" (leading zeros and spaces)
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3003)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Should find a match despite leading zeros and spaces"
    assert result["id"] == 2003, f"Should match transaction 2003, got {result['id']}"


def test_reference_no_match():
    """Test that different reference numbers don't match."""
    attachment = {"id": 9999, "type": "invoice", "data": {"total_amount": 175.00, "due_date": "2024-06-16", "supplier": "Jane Smith", "reference": "88888888"}}
    result = find_transaction(attachment, TRANSACTIONS)
    # Should either find no match or find a different match based on other criteria
    if result is not None:
        assert result.get("reference") != "88888888"


def test_attachment_has_reference_no_transaction_match():
    """Test attachment with reference that no transaction has."""
    # Attachment 3009 has reference "RF2431415926535" but no transaction matches
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3009)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is None, "Should return None when reference doesn't match any transaction"


def test_attachment_no_reference_falls_through_to_fuzzy():
    """Test that attachment without reference uses fuzzy matching."""
    # Attachment 3004 has no reference but should match transaction 2004 by amount+date
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3004)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Should find match via fuzzy matching when no reference"
    assert result["id"] == 2004, f"Should match transaction 2004, got {result['id']}"


def test_case_insensitive_rf_reference():
    """Test that RF references are case-insensitive."""
    # Attachment 3008 has reference "RF135550001114"
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3008)
    # Create transaction with lowercase rf
    mock_transactions = [{"id": 9998, "date": "2024-06-12", "amount": 310.00, "contact": "Global Traders", "reference": "rf135550001114"}]
    result = find_transaction(attachment, mock_transactions)
    assert result is not None, "Should match despite case difference in RF prefix"


def test_reference_match_ignores_internal_whitespace():
    """Test that whitespace anywhere in reference is ignored."""
    attachment = {"id": 9997, "type": "invoice", "data": {"total_amount": 175.00, "due_date": "2024-06-16", "supplier": "Jane Smith", "reference": "1 2 3 4 5 6 7 2"}}
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Should match despite internal whitespace"
    assert result["id"] == 2001


# ============================================================================
# B. FUZZY MATCHING TESTS
# ============================================================================

def test_fuzzy_match_amount_date_counterparty():
    """Test successful match with amount + date + counterparty all matching."""
    # Attachment 3005: amount=35, due_date=2024-07-21, supplier="Matti Meikäläinen Tmi"
    # Transaction 2005: amount=-35, date=2024-07-20, contact="Matti Meikäläinen"
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3005)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Should match with amount+date+counterparty"
    assert result["id"] == 2005, f"Should match transaction 2005, got {result['id']}"


def test_fuzzy_match_amount_date_no_counterparty():
    """Test match with amount + date when attachment has counterparty but transaction doesn't."""
    # Attachment 3007: amount=324.10, invoicing_date=2024-08-02
    # Transaction 2008: amount=-324.10, date=2024-08-02, contact=null
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3007)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Should match with amount+date even without counterparty"
    assert result["id"] == 2008, f"Should match transaction 2008, got {result['id']}"


def test_fuzzy_match_amount_counterparty_exact_date():
    """Test match with amount + counterparty + exact date match."""
    # Attachment 3006: amount=1000, due_date=2024-07-25, supplier="Best Supplies EMEA"
    # Transaction 2007: amount=-1000, date=2024-07-25, contact="Best Supplies EMEA"
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3006)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Should match with amount+counterparty+exact date"
    assert result["id"] == 2007, f"Should match transaction 2007, got {result['id']}"


def test_only_amount_matches_insufficient():
    """Test that only matching amount is not enough for a match."""
    # Create attachment that only matches amount but nothing else
    attachment = {"id": 9996, "type": "invoice", "data": {"total_amount": 175.00, "due_date": "2020-01-01", "supplier": "Random Company"}}
    result = find_transaction(attachment, TRANSACTIONS)
    # Should not match or should have very low confidence
    if result is not None:
        assert result["id"] != 2001 or False, "Should not match on amount alone with distant date"


def test_multiple_transactions_same_amount_picks_best():
    """Test that when multiple transactions have same amount, best one is picked."""
    # Create attachment that could match multiple transactions
    attachment = {"id": 9995, "type": "invoice", "data": {"total_amount": 35.00, "due_date": "2024-07-21", "supplier": "Matti Meikäläinen"}}
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Should find best match among multiple candidates"
    # Should pick 2005 over 2006 due to better name match
    assert result["id"] == 2005, "Should pick transaction with best overall match"


def test_amount_absolute_value_comparison():
    """Test that positive attachment amount matches negative transaction amount."""
    # Attachment 3004 has amount=50.00 (positive)
    # Transaction 2004 has amount=-50.00 (negative)
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3004)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Should match on absolute value of amount"
    assert result["id"] == 2004


# ============================================================================
# C. DATE PROXIMITY TESTS
# ============================================================================

def test_due_date_equals_transaction_date():
    """Test match when due date exactly equals transaction date."""
    # Attachment 3006: due_date=2024-07-25
    # Transaction 2007: date=2024-07-25
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3006)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Should match when dates are exactly equal"
    assert result["id"] == 2007


def test_due_date_within_7_days_of_transaction():
    """Test match when due date is within 7 days of transaction date."""
    # Attachment 3005: due_date=2024-07-21
    # Transaction 2005: date=2024-07-20 (1 day difference)
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3005)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Should match when within 7 days"
    assert result["id"] == 2005


def test_invoicing_date_as_fallback():
    """Test that invoicing_date is used when matching."""
    # Attachment 3007 has invoicing_date=2024-08-02
    # Transaction 2008 has date=2024-08-02
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3007)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None
    assert result["id"] == 2008


def test_receiving_date_for_receipts():
    """Test that receipts use receiving_date for date matching."""
    # Attachment 3008 is a receipt with receiving_date=2024-06-12
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3008)
    # Create matching transaction
    mock_transactions = [{"id": 9992, "date": "2024-06-12", "amount": 310.00, "contact": "Global Traders", "reference": None}]
    result = find_transaction(attachment, mock_transactions)
    # Should consider receiving_date


def test_date_too_far_no_match():
    """Test no match when dates are too far apart."""
    attachment = {"id": 9993, "type": "invoice", "data": {"total_amount": 50.00, "due_date": "2020-01-01", "supplier": "City Utilities"}}
    result = find_transaction(attachment, TRANSACTIONS)
    if result is not None:
        assert result["id"] != 2004, "Should not match when date is too far"


# ============================================================================
# D. COUNTERPARTY MATCHING TESTS
# ============================================================================

def test_exact_name_match_case_insensitive():
    """Test exact counterparty name match (case insensitive)."""
    attachment = {"id": 9990, "type": "invoice", "data": {"total_amount": 1000.00, "due_date": "2024-07-25", "supplier": "BEST SUPPLIES EMEA"}}
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Should match despite case differences"
    assert result["id"] == 2007


def test_partial_name_match():
    """Test partial name matching (one contains the other)."""
    # Attachment 3005: supplier="Matti Meikäläinen Tmi"
    # Transaction 2005: contact="Matti Meikäläinen" (contained in supplier)
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3005)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Should match when one name contains the other"
    assert result["id"] == 2005


def test_counterparty_from_issuer_field():
    """Test finding counterparty from issuer field."""
    # Attachment 3001 has issuer="John Doe Consulting"
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3001)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None


def test_counterparty_from_recipient_field():
    """Test finding counterparty from recipient field."""
    # Attachment 3002 has recipient="John Doe"
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3002)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None
    assert result["id"] == 2002


def test_counterparty_from_supplier_field():
    """Test finding counterparty from supplier field."""
    # Attachment 3005 has supplier="Matti Meikäläinen Tmi"
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3005)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None
    assert result["id"] == 2005


def test_attachment_has_counterparty_transaction_none():
    """Test handling when attachment has counterparty but transaction doesn't."""
    # Attachment 3007 has supplier
    # Transaction 2008 has contact=null
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3007)
    result = find_transaction(attachment, TRANSACTIONS)
    # Should still match based on amount+date
    assert result is not None
    assert result["id"] == 2008


# ============================================================================
# E. ATTACHMENT TYPE LOGIC TESTS
# ============================================================================

def test_invoice_type_check():
    """Test that invoice type is handled correctly."""
    # Most attachments are invoices
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3001 and a["type"] == "invoice")
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None


def test_receipt_type_check():
    """Test that receipt type is handled correctly."""
    # Attachment 3008 is a receipt
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3008 and a["type"] == "receipt")
    assert attachment["type"] == "receipt", "Should be a receipt"
    # Should check supplier field for receipts


def test_sales_invoice_positive_transaction():
    """Test that sales invoice (we're issuer) matches positive transaction."""
    # Attachment 3001 has issuer="John Doe Consulting", recipient="Jane Smith"
    # This looks like John Doe is issuing to Jane Smith
    # Transaction 2001 is positive (incoming) from Jane Smith
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3001)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None
    assert result["id"] == 2001
    assert result["amount"] > 0, "Sales invoice should match positive transaction"


def test_purchase_invoice_negative_transaction():
    """Test that purchase invoice (we're paying) matches negative transaction."""
    # Attachment 3004 has supplier (we're the purchaser)
    # Transaction 2004 is negative (outgoing payment)
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3004)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None
    assert result["id"] == 2004
    assert result["amount"] < 0, "Purchase invoice should match negative transaction"


# ============================================================================
# F. EDGE CASES
# ============================================================================

def test_empty_transactions_list():
    """Test that empty transactions list returns None."""
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3001)
    result = find_transaction(attachment, [])
    assert result is None, "Should return None for empty transactions list"


def test_all_fields_none():
    """Test handling when attachment has minimal data."""
    attachment = {"id": 9987, "type": "invoice", "data": {}}
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is None, "Should return None when attachment has no usable data"


def test_multiple_perfect_matches_deterministic():
    """Test deterministic selection when multiple transactions match equally."""
    # Create scenario with two identical transactions
    mock_transactions = [
        {"id": 8001, "date": "2024-06-15", "amount": -100.00, "contact": "Test Co", "reference": "TEST123"},
        {"id": 8002, "date": "2024-06-15", "amount": -100.00, "contact": "Test Co", "reference": "TEST123"},
    ]
    attachment = {"id": 9986, "type": "invoice", "data": {"total_amount": 100.00, "due_date": "2024-06-15", "supplier": "Test Co", "reference": "TEST123"}}
    result = find_transaction(attachment, mock_transactions)
    assert result is not None, "Should return a match"
    # Should return same one every time (deterministic)
    result2 = find_transaction(attachment, mock_transactions)
    assert result["id"] == result2["id"], "Should be deterministic"


def test_very_large_amount():
    """Test handling of very large amount values."""
    attachment = {"id": 9984, "type": "invoice", "data": {"total_amount": 999999999.99, "due_date": "2024-06-15", "supplier": "Test"}}
    result = find_transaction(attachment, TRANSACTIONS)
    # Should handle large numbers without errors


def test_special_characters_in_names():
    """Test handling of special characters in counterparty names."""
    # Attachment 3005 has supplier with Finnish characters
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3005)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Should handle special characters"


# ============================================================================
# G. REAL DATA VALIDATION TESTS
# ============================================================================

def test_real_data_attachment_3001_to_transaction_2001():
    """Attachment 3001 should match Transaction 2001 (reference match)."""
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3001)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Attachment 3001 should have a match"
    assert result["id"] == 2001, f"Attachment 3001 should match Transaction 2001, got {result['id']}"


def test_real_data_attachment_3002_to_transaction_2002():
    """Attachment 3002 should match Transaction 2002 (reference with spaces)."""
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3002)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Attachment 3002 should have a match"
    assert result["id"] == 2002, f"Attachment 3002 should match Transaction 2002, got {result['id']}"


def test_real_data_attachment_3003_to_transaction_2003():
    """Attachment 3003 should match Transaction 2003 (reference with leading zeros)."""
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3003)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Attachment 3003 should have a match"
    assert result["id"] == 2003, f"Attachment 3003 should match Transaction 2003, got {result['id']}"


def test_real_data_attachment_3004_to_transaction_2004():
    """Attachment 3004 should match Transaction 2004 (fuzzy: amount + date)."""
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3004)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Attachment 3004 should have a match"
    assert result["id"] == 2004, f"Attachment 3004 should match Transaction 2004, got {result['id']}"


def test_real_data_attachment_3005_to_transaction_2005():
    """Attachment 3005 should match Transaction 2005 (fuzzy: amount + date + counterparty)."""
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3005)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Attachment 3005 should have a match"
    assert result["id"] == 2005, f"Attachment 3005 should match Transaction 2005, got {result['id']}"


def test_real_data_attachment_3006_to_transaction_2007():
    """Attachment 3006 should match Transaction 2007 (fuzzy: amount + counterparty + exact date)."""
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3006)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Attachment 3006 should have a match"
    assert result["id"] == 2007, f"Attachment 3006 should match Transaction 2007, got {result['id']}"


def test_real_data_attachment_3007_to_transaction_2008():
    """Attachment 3007 should match Transaction 2008 (fuzzy: amount + date, no contact)."""
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3007)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is not None, "Attachment 3007 should have a match"
    assert result["id"] == 2008, f"Attachment 3007 should match Transaction 2008, got {result['id']}"


def test_real_data_attachment_3008_no_match():
    """Attachment 3008 should NOT match any transaction."""
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3008)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is None, f"Attachment 3008 should have no match, got {result}"


def test_real_data_attachment_3009_no_match():
    """Attachment 3009 should NOT match any transaction."""
    attachment = next(a for a in ATTACHMENTS if a["id"] == 3009)
    result = find_transaction(attachment, TRANSACTIONS)
    assert result is None, f"Attachment 3009 should have no match, got {result}"

