"""Channel-aware input composition and report evidence. Nothing here scores anything."""
import re
from urllib.parse import urlsplit

from .brands import registrable_domain
from .message_analyzer import _EMAIL, _PHONE
from .types import Finding

LABELS = {"email": "Email", "linkedin": "LinkedIn", "whatsapp": "WhatsApp", "jd": "Job description", "url": "URL"}
CONTENT_LABELS = {"email": "Email content", "linkedin": "LinkedIn content", "whatsapp": "WhatsApp content"}


def compose_text(req) -> str:
    """Join the submitted fields into the single text the shared engine analyses."""
    if req.input_channel == "email":
        headers = [f"{label}: {value}" for label, value in (("From", req.sender_email), ("Subject", req.subject)) if value]
        return "\n\n".join(p for p in ("\n".join(headers), req.message) if p)
    if req.input_channel == "linkedin":
        parts = [("Message", req.message), ("Job post", req.job_post), ("Profile information", req.profile_info)]
        if not (req.job_post or req.profile_info):
            return req.message
        return "\n\n".join(f"{label}:\n{value}" for label, value in parts if value)
    return req.message


def header(text: str, name: str) -> str | None:
    m = re.search(rf"^[ \t]*{name}:[ \t]*(.+)$", text, re.I | re.M)
    return m.group(1).strip() if m else None


def sender_of(text: str) -> str | None:
    """A sender is only what a From: line says, never just any address in the body."""
    m = _EMAIL.search(header(text, "From") or "")
    return m.group() if m else None


def is_profile_link(url: str) -> bool:
    parts = urlsplit(url if "//" in url else "//" + url)
    host = (parts.hostname or "").lower()
    return "." in host and registrable_domain(host) == "linkedin.com" and parts.path.startswith("/in/")


def channel_evidence(channel: str, text: str, entities: dict, findings: list[Finding], identity: dict,
                     urls: list[str], *, message: str, job_post: str, profile_info: str,
                     profile_url: str, phone: str) -> list[dict]:
    """Rows for the report. A value of None means unavailable / not provided."""
    rows: list[dict] = []

    def add(label, value, note=""):
        rows.append({"label": label, "value": value or None, "note": note if value else ""})

    def size(value):
        return f"Provided ({len(value)} characters)" if value else None

    def detected(label, key):
        excerpts = [f.excerpt for f in findings if f.key == key]
        rows.append({"label": label, "value": "; ".join(excerpts) or "None detected", "note": ""})

    addresses = entities.get("email_addresses", [])
    sender = identity["email"]["value"] if identity["email"]["is_sender"] else None

    if channel == "email":
        add("Sender email", sender, "Sender addresses can be spoofed.")
        add("Sender domain", identity["email"]["domain"] if sender else None)
        add("Subject", header(text, "Subject"))
        add("Message content", size(message))
        add("Attachments", None, "")
        rows[-1]["note"] = "Attachment upload and scanning are not supported."
        others = [a for a in addresses if a != sender]
        if others:
            add("Other addresses in content", ", ".join(others))
    elif channel == "linkedin":
        add("Recruiter name", identity["recruiter"]["value"], "Not verified.")
        add("Profile link", profile_url, "Not opened or verified.")
        add("Profile information", size(profile_info), "As submitted; not verified.")
        add("Company affiliation", identity["company"]["value"], "Claimed only; affiliation is not verified.")
        add("Job post", size(job_post))
        add("Message content", size(message))
    elif channel == "whatsapp":
        add("Phone number", phone, "Supplied by you; ownership is not verified.")
        found = [p for p in dict.fromkeys(m.group() for m in _PHONE.finditer(text))]
        if found:
            add("Numbers in message", ", ".join(found), "Found in content; ownership is not verified.")
        add("Message content", size(message))
        detected("Payment requests", "upfront_payment")
        detected("Urgency tactics", "urgency")
        detected("Sensitive information requests", "sensitive_info")
    else:
        add("Submitted content", size(message))
        add("Claimed company", identity["company"]["value"], "Not verified.")

    if channel != "email":
        # Email details appear on other channels only when the content itself contains them.
        if addresses:
            add("Email addresses in content", ", ".join(addresses), "Found in content; not a verified sender.")
        if header(text, "Subject"):
            add("Subject line in content", header(text, "Subject"))
    add("URLs", ", ".join(urls))
    return rows
