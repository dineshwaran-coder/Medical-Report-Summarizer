"""
PHI (Protected Health Information) redaction utilities.
"""
import re
from typing import Dict, List


def redact_phi_in_text(text: str) -> str:
    """
    Redact PHI (Protected Health Information) from text.
    
    This is a basic implementation that redacts common PHI patterns.
    In production, you would use more sophisticated NLP models.
    
    Args:
        text: Input text that may contain PHI
        
    Returns:
        Text with PHI redacted
    """
    if not text:
        return text
    
    # Copy the text to work on
    redacted_text = text
    
    # Redact Social Security Numbers (XXX-XX-XXXX)
    ssn_pattern = r'\b\d{3}-\d{2}-\d{4}\b'
    redacted_text = re.sub(ssn_pattern, '[REDACTED-SSN]', redacted_text)
    
    # Redact phone numbers (various formats)
    phone_patterns = [
        r'\b\d{3}-\d{3}-\d{4}\b',  # 123-456-7890
        r'\b\(\d{3}\)\s?\d{3}-\d{4}\b',  # (123) 456-7890
        r'\b\d{3}\.\d{3}\.\d{4}\b',  # 123.456.7890
    ]
    for pattern in phone_patterns:
        redacted_text = re.sub(pattern, '[REDACTED-PHONE]', redacted_text)
    
    # Redact email addresses
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    redacted_text = re.sub(email_pattern, '[REDACTED-EMAIL]', redacted_text)
    
    # Redact dates (MM/DD/YYYY, MM-DD-YYYY, etc.)
    date_patterns = [
        r'\b\d{1,2}/\d{1,2}/\d{4}\b',
        r'\b\d{1,2}-\d{1,2}-\d{4}\b',
        r'\b\d{4}-\d{1,2}-\d{1,2}\b',
    ]
    for pattern in date_patterns:
        redacted_text = re.sub(pattern, '[REDACTED-DATE]', redacted_text)
    
    # Redact medical record numbers (MRN) - common patterns
    mrn_patterns = [
        r'\bMRN\s*:?\s*\d+\b',
        r'\bMedical\s+Record\s+Number\s*:?\s*\d+\b',
    ]
    for pattern in mrn_patterns:
        redacted_text = re.sub(pattern, '[REDACTED-MRN]', redacted_text, flags=re.IGNORECASE)
    
    # Redact addresses (basic pattern)
    address_pattern = r'\b\d+\s+[A-Za-z\s]+\s+(Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Lane|Ln|Boulevard|Blvd)\b'
    redacted_text = re.sub(address_pattern, '[REDACTED-ADDRESS]', redacted_text, flags=re.IGNORECASE)
    
    return redacted_text


def get_phi_patterns() -> Dict[str, str]:
    """
    Get dictionary of PHI patterns and their descriptions.
    
    Returns:
        Dictionary mapping pattern names to descriptions
    """
    return {
        'ssn': 'Social Security Numbers',
        'phone': 'Phone Numbers',
        'email': 'Email Addresses',
        'date': 'Dates',
        'mrn': 'Medical Record Numbers',
        'address': 'Street Addresses'
    }


def validate_redacted_text(text: str) -> List[str]:
    """
    Validate that text has been properly redacted.
    
    Args:
        text: Text to validate
        
    Returns:
        List of potential PHI patterns that may still be present
    """
    warnings = []
    
    # Check for potential remaining SSNs
    if re.search(r'\b\d{3}-\d{2}-\d{4}\b', text):
        warnings.append('Potential SSN detected')
    
    # Check for potential remaining phone numbers
    if re.search(r'\b\d{3}-\d{3}-\d{4}\b', text):
        warnings.append('Potential phone number detected')
    
    # Check for potential remaining emails
    if re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text):
        warnings.append('Potential email address detected')
    
    return warnings