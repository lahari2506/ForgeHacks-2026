"""Recruiter identity consistency. Consistency is not proof of authenticity."""
from urllib.parse import urlsplit

from .brands import ATS_DOMAINS, BRANDS, FREE_WEBMAIL, brand_key, find_lookalike, registrable_domain
from .types import Finding


def normalise_domain(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip().lower()
    host = urlsplit(value if "//" in value else "//" + value).hostname or ""
    return registrable_domain(host.split("@")[-1]) if "." in host else None


def analyze_identity(company: str | None, recruiter: str | None, email: str | None, urls: list[str],
                     official_domain: str | None) -> tuple[dict, list[Finding]]:
    key = brand_key(company)
    supplied = normalise_domain(official_domain)
    notes: list[str] = []
    if key:
        official = set(BRANDS[key])
        if supplied and supplied not in official:
            notes.append(f"Supplied domain '{supplied}' differs from the curated list for {company}; the curated list was used.")
    else:
        official = {supplied} if supplied else set()

    email_host = email.rsplit("@", 1)[1].lower().rstrip(".") if email else None
    email_reg = registrable_domain(email_host) if email_host else None
    findings: list[Finding] = []

    def add(fkey, name, severity, confidence, excerpt, why, subject):
        findings.append(Finding(key=fkey, indicator_name=name, category="identity", excerpt=excerpt, explanation=why,
                                severity=severity, confidence=confidence, detection_method="deterministic_check",
                                source_module="identity_analyzer", subject=subject))

    basis = "supplied" if (supplied and not key) else "configured"
    match_note = (f"Matches {basis} official domain; does not independently confirm ownership, "
                  "email authentication, or recruiter employment.")

    email_status = "unverified"
    if email_reg:
        if email_reg in official:
            email_status = "domain_match"
        elif email_reg in FREE_WEBMAIL:
            if company:
                email_status = "flagged"
                add("free_webmail", "Free webmail claiming an organisation", "high" if key else "medium",
                    0.9 if key else 0.6, email, f"The sender claims to represent {company} but writes from free webmail.", email_reg)
        elif official:
            email_status = "flagged"
            add("email_domain_mismatch", "Email / company domain mismatch", "high", 0.85 if key else 0.7, email,
                f"'{email_reg}' is not a known official domain for {company or 'the organisation'} ({', '.join(sorted(official))}).", email_reg)
        look = find_lookalike(email_host, company, supplied)
        if look:
            email_status = "flagged"
            add("lookalike_domain", "Lookalike / typosquat domain", "high", 0.85, email, f"Email domain: {look}.", email_reg)

    url_status = []
    for url in urls:
        host = (urlsplit(url if "//" in url else "//" + url).hostname or "").lower()
        if "." not in host:
            continue
        reg = registrable_domain(host)
        if reg in official:
            status = "domain_match"
        elif reg in ATS_DOMAINS or not official:
            status = "unverified"
        else:
            status = "flagged"
            add("url_domain_mismatch", "Application URL outside official domain", "medium", 0.75, url,
                f"'{reg}' does not match the official domain for {company}.", reg)
        url_status.append({"url": url, "domain": reg, "status": status, "note": match_note if status == "domain_match" else ""})

    identity = {
        "company": {"value": company, "status": "unverified", "note": "Employment relationship cannot be verified automatically."},
        "recruiter": {"value": recruiter, "status": "unverified", "note": "A name alone never establishes authenticity."},
        "email": {"value": email, "domain": email_reg, "status": email_status,
                  "note": match_note if email_status == "domain_match" else ("No email address found." if not email else "")},
        "official_domains": sorted(official),
        "official_domain_source": "curated" if key else ("user_supplied" if supplied else "unknown"),
        "urls": url_status,
        "notes": notes,
    }
    return identity, findings
