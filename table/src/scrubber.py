import re

EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_PATTERN = re.compile(r"(\+?\d{1,3}[-.\s]?)?\(?\d{3,5}\)?[-.\s]?\d{3,5}[-.\s]?\d{4}")
IPV4_PATTERN = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")


def scrub_pii(text: str) -> str:
    """Masks emails, phone numbers, and IPv4 addresses before storage or embedding."""
    if not text:
        return ""

    cleaned = EMAIL_PATTERN.sub("[EMAIL_REDACTED]", text)
    cleaned = PHONE_PATTERN.sub("[PHONE_REDACTED]", cleaned)
    cleaned = IPV4_PATTERN.sub("[IP_REDACTED]", cleaned)
    return cleaned.strip()