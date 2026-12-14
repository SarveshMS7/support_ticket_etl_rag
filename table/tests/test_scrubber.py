from src.scrubber import scrub_pii


def test_redacts_email_addresses():
    raw = "Please reply to alice.dev+test@sub.company.co.uk regarding ticket."
    assert scrub_pii(raw) == "Please reply to [EMAIL_REDACTED] regarding ticket."


def test_redacts_phone_numbers():
    raw = "Call me at +91-9876543210 or (415) 555-0199 today."
    assert scrub_pii(raw) == "Call me at [PHONE_REDACTED] or [PHONE_REDACTED] today."


def test_redacts_ip_addresses():
    raw = "Timeout occurred on client node 10.24.18.9 during checkout."
    assert scrub_pii(raw) == "Timeout occurred on client node [IP_REDACTED] during checkout."


def test_preserves_technical_error_codes():
    raw = "Error 502 on Safari 18 when exporting 50000 rows."
    assert scrub_pii(raw) == raw