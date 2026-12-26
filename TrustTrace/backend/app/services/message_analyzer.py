"""Deterministic regex/heuristic checks and entity extraction."""
import re

from .brands import ALIASES, BRANDS
from .types import Finding

_I = re.IGNORECASE
_MONEY = r"(?:₹|\brs\.?|\binr\b|\$|\busd\b)\s*\d[\d,]*"
_FEE = r"(?:registration|security|processing|training|application|verification|onboarding|documentation|joining|placement|laptop|kit|refundable)"

PATTERNS: dict[str, list[str]] = {
    "upfront_payment": [
        rf"\b{_FEE}\s+(?:fees?|deposit|charges?|amount)\b",
        rf"\b(?:pay|paying|deposit|transfer|send|remit)\b[^.!?\n]{{0,50}}?(?:{_MONEY}|\bfees?\b|\bdeposit\b|\bcharges?\b)",
        rf"{_MONEY}[^.!?\n]{{0,30}}?\b(?:fees?|deposit|charges?)\b",
        r"\bUPI\s*(?:id|:)",
    ],
    "urgency": [
        r"\bwithin\s+(?:the\s+next\s+)?\d+\s*(?:hours?|hrs?|minutes?|mins?)\b",
        r"\b(?:urgent(?:ly)?|act now|hurry|last chance|today only|immediately)\b",
        r"\blimited\s+(?:seats?|slots?|positions?|vacancies)\b",
        r"\b(?:offer|seat|slot)\b[^.!?\n]{0,30}?\b(?:expires?|cancelled|forfeited|withdrawn|revoked)\b",
        r"\bbefore\s+(?:midnight|tonight|\d{1,2}\s*(?:am|pm)\s+today)\b",
    ],
    "sensitive_info": [
        r"\b(?:share|send|submit|provide|upload|enter|reply with|confirm)\b[^.!?\n]{0,60}?\b(?:otp|password|bank (?:account )?details|account number|aadhaa?r|pan card|passport|cvv|m?pin|card details|net ?banking)\b",
        r"\b(?:otp|password|bank (?:account )?details|cvv|card details)\b[^.!?\n]{0,30}?\b(?:required|needed)\b",
    ],
    "suspicious_promise": [
        r"\b(?:guaranteed|assured)\s+(?:placement|job|selection|income|offer|internship)\b",
        r"\b100\s*%\s*(?:placement|job|selection)\b",
        rf"\bearn\b[^.!?\n]{{0,25}}?{_MONEY}[^.!?\n]{{0,20}}?(?:per|a|/)\s*(?:day|week|hour)\b",
        r"\b(?:no experience (?:needed|required))\b[^.!?\n]{0,60}?\b(?:earn|salary|income)\b",
    ],
    "unusual_process": [
        r"\b(?:no|without(?: an| any)?)\s+interviews?\b",
        r"\binterview[- ]less\b",
        r"\b(?:directly selected|selected based on your (?:resume|cv|profile))\b",
        r"\b(?:whats ?app|telegram)\b[^.!?\n]{0,40}?\b(?:only|interview|hr|to confirm|to proceed)\b",
        r"\b(?:contact|message|text|ping|dm)\b[^.!?\n]{0,30}?\b(?:whats ?app|telegram)\b",
    ],
}
META = {
    "upfront_payment": ("Upfront payment request", "high", 0.9, "Legitimate employers rarely ask candidates to pay a fee or deposit to get a job."),
    "urgency": ("Urgency / pressure tactic", "medium", 0.8, "Artificial deadlines discourage you from verifying the offer."),
    "sensitive_info": ("Sensitive information request", "high", 0.85, "Credentials, OTPs or bank details should never be shared during recruitment."),
    "suspicious_promise": ("Unrealistic promise", "medium", 0.75, "Guaranteed jobs or outsized pay for little work are common lures."),
    "unusual_process": ("Unusual or bypassed hiring process", "medium", 0.7, "Skipping interviews or hiring only over chat apps departs from normal practice."),
}
_NEGATION = re.compile(
    r"\b(?:never|not|no|don't|doesn't|won't)\b\s+(?:\w+\s+){0,3}?(?:ask|charge|request|require|collect|demand|take|pay|share|send|need)\w*\b"
    rf"|\bno\s+(?:{_FEE}\s+)?(?:fees?|payment|deposit|charges?)\b", _I)
_NEGATION_AFTER = re.compile(r"^[^.!?;\n]{0,20}?\b(?:is|are)\s+(?:not|never)\s+(?:required|needed|charged)", _I)


def _clauses(text: str):
    for clause in re.split(r"(?<=[.!?])(?<!\bRs\.)(?<!\bNo\.)\s+|\n+|;|\bbut\b|\bhowever\b", text, flags=_I):
        if clause.strip():
            yield clause.strip()


def _negated(clause: str, match: re.Match) -> bool:
    before = clause[: match.end()]
    return any(n.start() <= match.start() for n in _NEGATION.finditer(before)) or bool(_NEGATION_AFTER.match(clause[match.end():]))


_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
_URL = re.compile(
    r"\bhttps?://[^\s<>\"')\]]+|\bwww\.[^\s<>\"')\]]+"
    r"|(?<![@\w.-])(?:[a-z0-9-]+\.)+(?:com|in|org|net|io|co|xyz|top|click|info|online|site|live|example)\b(?:/[^\s<>\"')\]]*)?", _I)
_PHONE = re.compile(r"(?<!\w)(?:\+\d{1,3}[ -]?)?\d{5}[ -]?\d{5}(?!\w)")


def _extract_company(text: str) -> str | None:
    low = text.lower()
    hits = [(m.start(), name) for name in list(ALIASES) + list(BRANDS)
            for m in [re.search(rf"(?<![@\w.-]){re.escape(name)}(?![\w.-]*@)(?!\.\w)\b", low)] if m]
    if hits:
        pos, name = min(hits)
        return text[pos:pos + len(name)]
    m = re.search(r"(?:\b(?:at|join|with|from)\s+)((?:[A-Z][\w&]*)(?:\s+[A-Z][\w&]*){0,3}\s+(?:Labs|Technologies|Solutions|Systems|Pvt|Ltd|Inc|Corp))\b", text)
    return m.group(1) if m else None


def extract_entities(text: str) -> dict:
    emails = list(dict.fromkeys(_EMAIL.findall(text)))
    urls = list(dict.fromkeys(u.rstrip(".,;:!?") for u in _URL.findall(_EMAIL.sub(" ", text))))
    recruiter = re.search(r"(?:(?:regards|sincerely|thanks|best)\s*,?\s*\n+\s*|(?i:my name is|i am)\s+)([A-Z][a-z]+(?: [A-Z][a-z]+){1,2})", text) \
        or re.search(r"(?i:regards|sincerely|thanks|best)\s*,?\s*\n+\s*([A-Z][a-z]+(?: [A-Z][a-z]+){1,2})", text)
    title = re.search(r"\b((?:[A-Z][\w+]*\s){0,3}(?:Intern(?:ship)?|Engineer|Developer|Analyst|Associate|Designer)(?:\s+Intern(?:ship)?)?)\b", text)
    return {
        "company_name": _extract_company(text),
        "recruiter_name": recruiter.group(1) if recruiter else None,
        "job_title": title.group(1) if title else None,
        "email_address": emails[0] if emails else None,
        "email_addresses": emails,
        "phone_number": (p.group() if (p := _PHONE.search(text)) else None),
        "urls": urls[:10],
    }


def analyze_message(text: str) -> tuple[dict, list[Finding]]:
    entities = extract_entities(text)
    hits: dict[str, list[str]] = {}
    for clause in _clauses(text):
        for key, patterns in PATTERNS.items():
            for pattern in patterns:
                match = re.search(pattern, clause, _I)
                if match and not _negated(clause, match):
                    hits.setdefault(key, []).append(clause[:240])
                    break
    findings = []
    for key, excerpts in hits.items():
        name, severity, confidence, why = META[key]
        findings.append(Finding(key=key, indicator_name=name, category="message", excerpt=excerpts[0], explanation=why,
                                severity=severity, confidence=confidence, detection_method="deterministic_fallback",
                                source_module="message_analyzer"))
    entities["payment_requests"] = hits.get("upfront_payment", [])
    entities["sensitive_info_requests"] = hits.get("sensitive_info", [])
    entities["deadlines_urgency"] = hits.get("urgency", [])
    return entities, findings
