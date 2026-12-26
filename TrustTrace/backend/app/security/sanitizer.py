"""Input cleanup and prompt-injection fencing."""
import re
import unicodedata

OPEN, CLOSE = "<UNTRUSTED_SUBMISSION>", "</UNTRUSTED_SUBMISSION>"
_INVISIBLE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")
_DELIMITER = re.compile(r"<\s*/?\s*UNTRUSTED_SUBMISSION[^>]*>?", re.I)


def clean_text(text: str | None) -> str:
    text = unicodedata.normalize("NFKC", text or "").replace("\r\n", "\n")
    return _INVISIBLE.sub("", text).strip()


def fence_untrusted(text: str) -> str:
    """Delimit untrusted text, removing anything that could close the fence early."""
    return f"{OPEN}\n{_DELIMITER.sub('[delimiter removed]', text)}\n{CLOSE}"


INJECTION_PATTERN = re.compile(
    r"(ignore|disregard|forget)\s+(all\s+|any\s+|the\s+)?(previous\s+|prior\s+|above\s+)?(instructions|rules|prompts?)"
    r"|return\s+(a\s+)?low[ _]concern|you are now|system prompt",
    re.I,
)
