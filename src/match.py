"""Bank transaction to attachment matching logic.

This module implements functions to match transactions with attachments
(receipts, invoices) based on reference numbers, amounts, dates, and counterparty information.
"""

from datetime import datetime
from typing import Optional
import re

Attachment = dict[str, dict]
Transaction = dict[str, dict]


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def normalize_reference(ref: Optional[str]) -> Optional[str]:
    """Normalize reference number by removing whitespace and leading zeros.
    
    Args:
        ref: Reference number string
        
    Returns:
        Normalized reference (uppercase, no spaces, no leading zeros) or None
    """
    if ref is None:
        return None
    
    # Remove all whitespace
    normalized = re.sub(r'\s+', '', ref)
    
    # Convert to uppercase for case-insensitive comparison
    normalized = normalized.upper()
    
    # Remove leading zeros but keep at least one digit
    normalized = normalized.lstrip('0') or '0'
    
    return normalized if normalized else None


def normalize_name(name: Optional[str]) -> Optional[str]:
    """Normalize a name for comparison.
    
    Args:
        name: Name string
        
    Returns:
        Normalized name (lowercase, trimmed, single spaces) or None
    """
    if name is None:
        return None
    
    # Convert to lowercase
    normalized = name.lower().strip()
    
    # Replace multiple spaces with single space
    normalized = re.sub(r'\s+', ' ', normalized)
    
    return normalized if normalized else None


def calculate_name_similarity(name1: Optional[str], name2: Optional[str]) -> float:
    """Calculate similarity between two names.
    
    Uses a combination of exact match, substring match, and simple Levenshtein distance.
    
    Args:
        name1: First name
        name2: Second name
        
    Returns:
        Similarity score between 0.0 and 1.0
    """
    if name1 is None or name2 is None:
        return 0.0
    
    # Normalize both names
    n1 = normalize_name(name1)
    n2 = normalize_name(name2)
    
    if not n1 or not n2:
        return 0.0
    
    # Exact match
    if n1 == n2:
        return 1.0
    
    # One contains the other (substring match)
    if n1 in n2 or n2 in n1:
        # Similarity based on length ratio
        # Give high score for substring matches as they indicate strong semantic match
        shorter = min(len(n1), len(n2))
        longer = max(len(n1), len(n2))
        # Use higher base score for substring matches
        return 0.90 * (shorter / longer)
    
    # Simple Levenshtein distance for detecting typos
    # Calculate edit distance
    def levenshtein(s1, s2):
        if len(s1) < len(s2):
            return levenshtein(s2, s1)
        if len(s2) == 0:
            return len(s1)
        
        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                # Cost of insertions, deletions, or substitutions
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        
        return previous_row[-1]
    
    distance = levenshtein(n1, n2)
    max_len = max(len(n1), len(n2))
    
    if max_len == 0:
        return 0.0
    
    # Convert distance to similarity (0 to 1)
    similarity = 1.0 - (distance / max_len)
    
    # Be stricter: only high similarities count
    # "meikäläinen" vs "meittiläinen" should score low
    return max(0.0, similarity)


def is_date_within_range(date1: Optional[datetime], date2: Optional[datetime], max_days: int = 14) -> bool:
    """Check if two dates are within a specified number of days of each other.
    
    Args:
        date1: First date
        date2: Second date
        max_days: Maximum number of days apart
        
    Returns:
        True if dates are within range, False otherwise
    """
    if date1 is None or date2 is None:
        return False
    
    # Handle string dates
    if isinstance(date1, str):
        date1 = datetime.fromisoformat(date1)
    if isinstance(date2, str):
        date2 = datetime.fromisoformat(date2)
    
    # Calculate absolute difference in days
    diff = abs((date1 - date2).days)
    
    return diff <= max_days


def get_counterparty_names(attachment: Attachment) -> list[str]:
    """Extract all possible counterparty names from an attachment.
    
    Args:
        attachment: Attachment dictionary
        
    Returns:
        List of counterparty names found in the attachment
    """
    names = []
    data = attachment.get("data", {})
    
    # Check all possible counterparty fields
    for field in ["supplier", "issuer", "recipient"]:
        value = data.get(field)
        if value is not None:
            names.append(value)
    
    return names


def calculate_match_score(
    reference_match: bool,
    amount_match: bool,
    date_match: bool,
    counterparty_match: bool
) -> int:
    """Calculate a match score based on various signals.
    
    Args:
        reference_match: Whether references match
        amount_match: Whether amounts match
        date_match: Whether dates are close
        counterparty_match: Whether counterparty names match
        
    Returns:
        Integer score (higher is better match)
    """
    score = 0
    
    # Reference match is strongest signal
    if reference_match:
        score += 1000  # Very high score for reference match
    
    # Amount must match for fuzzy matching
    if amount_match:
        score += 100
    
    # Date proximity
    if date_match:
        score += 50
    
    # Counterparty match
    if counterparty_match:
        score += 100
    
    return score


def parse_date(date_str: Optional[str]) -> Optional[datetime]:
    """Parse a date string to datetime object.
    
    Args:
        date_str: Date string in ISO format (YYYY-MM-DD)
        
    Returns:
        datetime object or None
    """
    if date_str is None:
        return None
    
    try:
        return datetime.fromisoformat(date_str)
    except (ValueError, AttributeError):
        return None


def get_attachment_date(attachment: Attachment) -> Optional[datetime]:
    """Get the relevant date from an attachment.
    
    Prioritizes due_date, then invoicing_date, then receiving_date.
    
    Args:
        attachment: Attachment dictionary
        
    Returns:
        datetime object or None
    """
    data = attachment.get("data", {})
    
    # Priority order: due_date, invoicing_date, receiving_date
    for date_field in ["due_date", "invoicing_date", "receiving_date"]:
        date_str = data.get(date_field)
        if date_str is not None:
            return parse_date(date_str)
    
    return None


# ============================================================================
# MAIN MATCHING FUNCTIONS
# ============================================================================

def find_attachment(
    transaction: Transaction,
    attachments: list[Attachment],
) -> Attachment | None:
    """Find the best matching attachment for a given transaction.
    
    Matching logic:
    1. Reference number match (highest priority)
    2. Fuzzy match based on amount + date + counterparty
    
    Args:
        transaction: Transaction dictionary
        attachments: List of attachment dictionaries
        
    Returns:
        Best matching attachment or None
    """
    if not attachments:
        return None
    
    tx_ref = normalize_reference(transaction.get("reference"))
    tx_amount = transaction.get("amount")
    tx_date = parse_date(transaction.get("date"))
    tx_contact = transaction.get("contact")
    
    # STEP 1: Try reference match first
    if tx_ref is not None:
        for attachment in attachments:
            att_ref = normalize_reference(attachment.get("data", {}).get("reference"))
            if att_ref is not None and tx_ref == att_ref:
                return attachment  # Exact reference match
    
    # STEP 2: Fuzzy matching based on amount + date + counterparty
    if tx_amount is None:
        return None  # Can't match without amount
    
    tx_amount_abs = abs(tx_amount)
    
    best_match = None
    best_score = 0
    best_similarity = 0.0
    
    for attachment in attachments:
        data = attachment.get("data", {})
        att_amount = data.get("total_amount")
        
        # Amount must match exactly (absolute value)
        if att_amount is None or abs(att_amount) != tx_amount_abs:
            continue
        
        score = 100  # Base score for amount match
        max_similarity = 0.0
        counterparty_checked = False
        
        # Check date proximity
        att_date = get_attachment_date(attachment)
        if tx_date and att_date:
            if is_date_within_range(tx_date, att_date, max_days=14):
                score += 50
        
        # Check counterparty match
        if tx_contact:
            counterparty_names = get_counterparty_names(attachment)
            if counterparty_names:  # Attachment has counterparty info
                counterparty_checked = True
                for counterparty in counterparty_names:
                    similarity = calculate_name_similarity(tx_contact, counterparty)
                    max_similarity = max(max_similarity, similarity)
                    if similarity >= 0.85:  # High similarity threshold (stricter)
                        score += 100
                        break
                    elif similarity >= 0.70:  # Medium similarity
                        score += 50
                        break
                
                # If we have both contacts but similarity is too low, penalize
                if max_similarity < 0.70:
                    score -= 25  # Penalty for name mismatch
        
        # Update best match if this score is higher
        # In case of tie, prefer the one with better name similarity
        if score > best_score or (score == best_score and max_similarity > best_similarity):
            best_score = score
            best_similarity = max_similarity
            best_match = attachment
    
    # Return match only if confidence is high enough
    # Require at least amount + one other signal
    if best_score >= 150:  # Amount (100) + date or counterparty (50+)
        return best_match
    
    return None


def find_transaction(
    attachment: Attachment,
    transactions: list[Transaction],
) -> Transaction | None:
    """Find the best matching transaction for a given attachment.
    
    Matching logic:
    1. Reference number match (highest priority)
    2. Fuzzy match based on amount + date + counterparty
    
    Args:
        attachment: Attachment dictionary
        transactions: List of transaction dictionaries
        
    Returns:
        Best matching transaction or None
    """
    if not transactions:
        return None
    
    data = attachment.get("data", {})
    att_ref = normalize_reference(data.get("reference"))
    att_amount = data.get("total_amount")
    att_date = get_attachment_date(attachment)
    att_counterparties = get_counterparty_names(attachment)
    
    # STEP 1: Try reference match first
    if att_ref is not None:
        for transaction in transactions:
            tx_ref = normalize_reference(transaction.get("reference"))
            if tx_ref is not None and att_ref == tx_ref:
                return transaction  # Exact reference match
    
    # STEP 2: Fuzzy matching based on amount + date + counterparty
    if att_amount is None:
        return None  # Can't match without amount
    
    att_amount_abs = abs(att_amount)
    
    best_match = None
    best_score = 0
    best_similarity = 0.0
    
    for transaction in transactions:
        tx_amount = transaction.get("amount")
        
        # Amount must match exactly (absolute value)
        if tx_amount is None or abs(tx_amount) != att_amount_abs:
            continue
        
        score = 100  # Base score for amount match
        max_similarity = 0.0
        
        # Check date proximity
        tx_date = parse_date(transaction.get("date"))
        if tx_date and att_date:
            if is_date_within_range(tx_date, att_date, max_days=14):
                score += 50
        
        # Check counterparty match
        tx_contact = transaction.get("contact")
        if tx_contact and att_counterparties:
            for counterparty in att_counterparties:
                similarity = calculate_name_similarity(tx_contact, counterparty)
                max_similarity = max(max_similarity, similarity)
                if similarity >= 0.85:  # High similarity threshold (stricter)
                    score += 100
                    break
                elif similarity >= 0.70:  # Medium similarity
                    score += 50
                    break
            
            # If we have both contacts but similarity is too low, penalize
            if max_similarity < 0.70:
                score -= 25  # Penalty for name mismatch
        
        # Update best match if this score is higher
        # In case of tie, prefer the one with better name similarity
        if score > best_score or (score == best_score and max_similarity > best_similarity):
            best_score = score
            best_similarity = max_similarity
            best_match = transaction
    
    # Return match only if confidence is high enough
    # Require at least amount + one other signal
    if best_score >= 150:  # Amount (100) + date or counterparty (50+)
        return best_match
    
    return None
