"""PII redaction. Runs before anything is persisted or sent to an external service."""
import re

_SEP = r"[ \-]?"


def _luhn(digits: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch)
        if i % 2:
            n = n * 2 - 9 if n > 4 else n * 2
        total += n
    return total % 10 == 0


def _card(m: re.Match) -> str:
    digits = re.sub(r"\D", "", m.group())
    return "[REDACTED_CARD]" if _luhn(digits) else m.group()


_SECRET_LABEL = r"(?:password|passwd|pwd|passcode|otp|one[- ]time (?:password|code)|m?pin|cvv)"
_RULES: list[tuple[re.Pattern, object]] = [
    # "password: hunter2", "OTP is 482913" (keeps the label, drops the value)
    (re.compile(rf"\b({_SECRET_LABEL})(\s*(?::|=|\bis\b)\s*)(?!\[REDACTED)(?!(?:required|needed|mandatory|necessary|not|never|a|an|the|for|to|sent|valid|confidential)\b)[^\s,;&]+", re.I), r"\1\2[REDACTED_SECRET]"),
    (re.compile(r"\b(otp|m?pin|cvv)(\s+)\d{3,8}\b", re.I), r"\1\2[REDACTED_SECRET]"),
    (re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b", re.I), "[REDACTED_BANK]"),  # IFSC
    (re.compile(r"\b((?:a/c|acct?|account)(?:\s*(?:no|number|num|#))?\.?(?:\s*(?::|=|-|\bis\b))?\s*)\d(?:[ \-]?\d){7,17}\b", re.I), r"\1[REDACTED_BANK]"),
    (re.compile(rf"(?<![\d+])(?:\d{_SEP}){{12,18}}\d(?!\d)"), _card),
    (re.compile(rf"(?<![\d+])\d{{4}}{_SEP}\d{{4}}{_SEP}\d{{4}}(?!\d)"), "[REDACTED_ID]"),  # Aadhaar-like
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b", re.I), "[REDACTED_ID]"),  # PAN
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED_ID]"),  # SSN
    # Any other long bare digit run is treated as a possible account number.
    (re.compile(r"(?<![\d+])(?<!\+\d\d )\d{11,18}(?!\d)"), "[REDACTED_BANK]"),
    # Secrets carried in URL query strings
    (re.compile(r"([?&](?:token|key|password|pwd|otp|pin|secret|auth|session)=)[^&#\s]+", re.I), r"\1[REDACTED_SECRET]"),
]


def redact(text: str | None) -> str:
    if not text:
        return ""
    for pattern, replacement in _RULES:
        text = pattern.sub(replacement, text)
    return text
