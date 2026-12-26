"""URL and domain checks. Unavailable data is reported as unavailable, never invented."""
import socket
import ssl
from datetime import datetime, timezone
from urllib.parse import urlsplit

import dns.exception
import dns.resolver
import httpx
from cryptography import x509

from ..config import HTTP_TIMEOUT, NEW_DOMAIN_DAYS, Settings
from ..security.redactor import redact
from ..security.url_guard import BlockedURL, literal_ip, safe_fetch, validate_url
from .brands import find_lookalike, registrable_domain
from .types import Finding, IntegrationStatus

SUSPICIOUS_TLDS = {"xyz", "top", "click", "tk", "ml", "ga", "cf", "gq", "work", "zip", "mov", "buzz"}
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "ow.ly", "cutt.ly", "rb.gy", "shorturl.at"}
RESERVED_TLDS = {"example", "test", "invalid", "localhost"}


def with_scheme(url: str) -> str:
    return url if "://" in url else "https://" + url


def structure_flags(url: str) -> tuple[str, list[str]]:
    try:
        parts = urlsplit(with_scheme(url))
        host = (parts.hostname or "").rstrip(".").lower()
    except ValueError:
        return "", ["URL is malformed"]
    flags = []
    if parts.scheme not in ("http", "https"):
        flags.append(f"non-web scheme '{parts.scheme}'")
    if literal_ip(host):
        flags.append("IP address used instead of a domain name")
    else:
        reg = registrable_domain(host)
        if len(host.split(".")) - len(reg.split(".")) >= 3:
            flags.append("excessive subdomains")
        if host.split(".")[-1] in SUSPICIOUS_TLDS:
            flags.append(f"frequently abused suffix .{host.split('.')[-1]}")
        if reg in SHORTENERS:
            flags.append("URL shortener hides the destination")
        if "xn--" in host:
            flags.append("punycode (internationalised) domain")
        if reg.split(".")[0].count("-") >= 2:
            flags.append("several hyphens in the domain name")
    if "@" in parts.netloc:
        flags.append("'@' in the address can disguise the real host")
    if parts.scheme == "http":
        flags.append("no HTTPS encryption")
    return host, flags


def check_dns(host: str) -> dict:
    resolver = dns.resolver.Resolver()
    resolver.lifetime = resolver.timeout = 4.0
    out: dict = {"status": "ok"}
    for label, name, rtype in (("a", host, "A"), ("mx", registrable_domain(host), "MX"), ("spf", registrable_domain(host), "TXT")):
        try:
            answers = [r.to_text() for r in resolver.resolve(name, rtype)]
            out[label] = any("v=spf1" in a for a in answers) if label == "spf" else answers[:5]
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
            out[label] = False if label == "spf" else []
        except (dns.exception.DNSException, OSError, ValueError):
            return {"status": "unavailable"}
    return out


def check_tls(host: str, ip: str) -> dict:
    try:
        context = ssl.create_default_context()
        with socket.create_connection((ip, 443), timeout=HTTP_TIMEOUT) as sock:
            with context.wrap_socket(sock, server_hostname=host) as tls:
                cert = x509.load_der_x509_certificate(tls.getpeercert(binary_form=True))
        return {"status": "ok", "valid": True, "issuer": cert.issuer.rfc4514_string(),
                "expires": cert.not_valid_after_utc.date().isoformat()}
    except ssl.SSLCertVerificationError as exc:
        # Covers expiry, unknown issuer and SAN mismatch.
        return {"status": "ok", "valid": False, "error": exc.verify_message}
    except (OSError, ssl.SSLError, ValueError):
        return {"status": "unavailable"}


def check_rdap(domain: str, transport=None) -> dict:
    try:
        res = safe_fetch(f"https://rdap.org/domain/{domain}", transport=transport, max_redirects=4)
        if res.status_code != 200:
            return {"status": "unavailable", "note": f"RDAP returned HTTP {res.status_code}"}
        import json
        for event in json.loads(res.body).get("events", []):
            if event.get("eventAction") == "registration":
                created = datetime.fromisoformat(event["eventDate"].replace("Z", "+00:00"))
                if created.tzinfo is None:
                    created = created.replace(tzinfo=timezone.utc)
                return {"status": "ok", "registered": created.date().isoformat(),
                        "age_days": (datetime.now(timezone.utc) - created).days}
        return {"status": "unavailable", "note": "No registration date published"}
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError, OSError):
        return {"status": "unavailable", "note": "RDAP lookup failed"}


def check_safe_browsing(url: str, key: str, transport=None) -> dict:
    if not key:
        return {"status": "unavailable", "note": "API key not configured"}
    body = {"client": {"clientId": "trusttrace", "clientVersion": "1.0"}, "threatInfo": {
        "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE"], "platformTypes": ["ANY_PLATFORM"],
        "threatEntryTypes": ["URL"], "threatEntries": [{"url": url}]}}
    try:
        with httpx.Client(timeout=HTTP_TIMEOUT, transport=transport) as c:
            r = c.post("https://safebrowsing.googleapis.com/v4/threatMatches:find", headers={"x-goog-api-key": key}, json=body)
            r.raise_for_status()
            matches = r.json().get("matches", [])
        return {"status": "ok", "listed": bool(matches), "threats": sorted({m.get("threatType", "?") for m in matches})}
    except (httpx.HTTPError, ValueError, AttributeError):
        return {"status": "error", "note": "Lookup failed"}


def check_urlhaus(url: str, key: str, transport=None) -> dict:
    if not key:
        return {"status": "unavailable", "note": "Auth-Key not configured"}
    try:
        with httpx.Client(timeout=HTTP_TIMEOUT, transport=transport) as c:
            r = c.post("https://urlhaus-api.abuse.ch/v1/url/", headers={"Auth-Key": key}, data={"url": url})
            r.raise_for_status()
            status = r.json().get("query_status")
        if status not in ("ok", "no_results"):
            return {"status": "error", "note": "Unexpected response"}
        return {"status": "ok", "listed": status == "ok"}
    except (httpx.HTTPError, ValueError, AttributeError):
        return {"status": "error", "note": "Lookup failed"}


def check_status(name: str, result: dict) -> str:
    """Verification state of one external check. "verified" needs a successful external lookup."""
    if result.get("status") != "ok":
        return "unavailable"
    if name == "dns":
        return "verified" if result.get("a") else "unverified"
    if name == "tls":
        return "verified" if result.get("valid") else "flagged"
    if name == "rdap":
        return "flagged" if result.get("age_days", NEW_DOMAIN_DAYS) < NEW_DOMAIN_DAYS else "verified"
    # A reputation service not listing a URL proves nothing about it.
    return "flagged" if result.get("listed") else "unverified"


CHECKS = ("dns", "tls", "rdap", "safe_browsing", "urlhaus")


def label_checks(report: dict) -> dict:
    for name in CHECKS:
        report[name] = {**report[name], "verification_status": check_status(name, report[name])}
    return report


def analyze_url(url: str, settings: Settings, company: str | None = None, official_domain: str | None = None,
                transport=None) -> tuple[dict, list[Finding], list[IntegrationStatus]]:
    full = with_scheme(url.strip())
    safe_url = redact(full)
    host, flags = structure_flags(full)
    findings: list[Finding] = []
    logs: list[IntegrationStatus] = []
    report: dict = {"url": safe_url, "host": host, "domain": registrable_domain(host) if host else "",
                    "structure_flags": flags, "lookalike": None, "guard": {"allowed": None},
                    "dns": {"status": "skipped"}, "tls": {"status": "skipped"}, "rdap": {"status": "skipped"},
                    "safe_browsing": {"status": "skipped"}, "urlhaus": {"status": "skipped"}, "final_url": None}
    subject = report["domain"] or safe_url

    def add(key, name, severity, confidence, why):
        findings.append(Finding(key=key, indicator_name=name, category="url", excerpt=safe_url, explanation=why,
                                severity=severity, confidence=confidence, detection_method="deterministic_check",
                                source_module="domain_analyzer", subject=subject))

    if not host:
        add("suspicious_url", "Suspicious URL structure", "medium", 0.6, "The URL is malformed.")
        label_checks(report)
        return report, findings, logs
    look = find_lookalike(host, company, official_domain) if not literal_ip(host) else None
    if look:
        report["lookalike"] = look
        add("lookalike_domain", "Lookalike / typosquat domain", "high", 0.85, look + ".")
    # Missing HTTPS alone is noted but not scored.
    scored = [f for f in flags if f != "no HTTPS encryption"]
    if scored:
        add("suspicious_url", "Suspicious URL structure", "medium", 0.7, "; ".join(scored).capitalize() + ".")

    reserved = host.split(".")[-1] in RESERVED_TLDS
    if not settings.enable_network_checks or reserved:
        note = "Reserved documentation domain" if reserved else "Network checks disabled"
        for name in ("DNS", "TLS", "RDAP", "SafeBrowsing", "URLhaus"):
            logs.append(IntegrationStatus(integration_name=name, status="skipped", note=f"{note}: {host}"))
        for name in CHECKS:
            report[name] = {"status": "skipped", "note": f"{note}; not checked"}
        label_checks(report)
        return report, findings, logs

    # Reputation lookups send the redacted URL to the provider; they do not contact the target.
    report["safe_browsing"] = check_safe_browsing(safe_url, settings.google_safe_browsing_api_key, transport)
    report["urlhaus"] = check_urlhaus(safe_url, settings.urlhaus_auth_key, transport)
    listed = [n for n, k in (("Google Safe Browsing", "safe_browsing"), ("URLhaus", "urlhaus")) if report[k].get("listed")]
    if listed:
        add("malicious_url", "Known malicious URL", "critical", 0.97, f"Listed by {' and '.join(listed)}.")

    try:
        safe = validate_url(full)
        report["guard"] = {"allowed": True}
    except BlockedURL as exc:
        safe = None
        report["guard"] = {"allowed": False, "reason": str(exc)}
    report["dns"] = check_dns(host) if not literal_ip(host) else {"status": "skipped"}
    if not literal_ip(host):
        report["rdap"] = check_rdap(registrable_domain(host))
        age = report["rdap"].get("age_days")
        if age is not None and age < NEW_DOMAIN_DAYS:
            add("new_domain", "Newly registered domain", "high", 0.9, f"Domain was registered {age} day(s) ago.")
    if safe:
        if safe.scheme == "https" and safe.port == 443:
            report["tls"] = check_tls(safe.host, safe.ips[0])
            if report["tls"].get("valid") is False:
                add("tls_issue", "TLS certificate problem", "high", 0.9, f"Certificate failed validation: {report['tls']['error']}.")
        if registrable_domain(host) in SHORTENERS:
            try:
                report["final_url"] = redact(safe_fetch(full, transport=transport).final_url)
            except (BlockedURL, httpx.HTTPError) as exc:
                report["final_url"] = f"not followed ({type(exc).__name__})"

    label_checks(report)
    for name, key in (("DNS", "dns"), ("TLS", "tls"), ("RDAP", "rdap"), ("SafeBrowsing", "safe_browsing"), ("URLhaus", "urlhaus")):
        logs.append(IntegrationStatus(integration_name=name, status=report[key]["status"], note=f"{host}: {report[key].get('note', '')}".strip()))
    return report, findings, logs
