import pytest

from app.security.redactor import redact


@pytest.mark.parametrize("raw,secret", [
    ("Aadhaar 2345 6789 0123", "6789"), ("aadhaar:234567890123", "234567890123"),
    ("account number: 12345678901234", "12345678901234"), ("IFSC HDFC0001234", "HDFC0001234"),
    ("card 4111-1111-1111-1111", "1111-1111"), ("password: Hunter2!", "Hunter2"), ("OTP is 482913", "482913"),
    ("PIN 4821", "4821"), ("PAN ABCDE1234F", "ABCDE1234F"), ("SSN 123-45-6789", "123-45-6789"),
])
def test_sensitive_values_removed(raw, secret):
    assert secret not in redact(raw)


def test_ordinary_text_and_phone_kept():
    text = "Stipend Rs. 30,000. Call +91 98765 43210 by 1 June 2027."
    assert redact(text) == text


def test_secret_requests_stay_detectable():
    from app.services.message_analyzer import analyze_message

    text = redact("Your bank OTP is required to continue.")
    assert "REDACTED" not in text
    assert "sensitive_info" in {f.key for f in analyze_message(text)[1]}
