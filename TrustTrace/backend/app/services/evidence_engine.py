"""Evidence Correlation Engine: pure functions, no I/O.

1. Merge findings that describe the same fact (noisy-OR confidence, joint provenance).
2. Detect multi-signal attack chains.
3. Build a node/edge graph that explains how the signals connect.
"""
from .types import Finding

_SEVERITY = ["low", "medium", "high", "critical"]


def merge_findings(findings: list[Finding]) -> list[Finding]:
    merged: dict[tuple[str, str], Finding] = {}
    for f in findings:
        # Text indicators are one fact per message; identity/URL facts are per domain.
        group = (f.key, "" if f.category == "message" else f.subject)
        old = merged.get(group)
        if old is None:
            merged[group] = f.model_copy()
            continue
        methods = sorted(set(old.detection_method.split("+")) | set(f.detection_method.split("+")))
        sources = sorted(set(old.source_module.split("+")) | set(f.source_module.split("+")))
        if sources != old.source_module.split("+"):
            # Corroboration from another module raises confidence.
            old.confidence = round(min(0.99, 1 - (1 - old.confidence) * (1 - f.confidence * 0.5)), 3)
        else:
            old.confidence = max(old.confidence, f.confidence)
        old.detection_method, old.source_module = "+".join(methods), "+".join(sources)
        old.severity = max(old.severity, f.severity, key=_SEVERITY.index)
        if f.evidence_type == "direct_evidence" and old.evidence_type != "direct_evidence":
            old.evidence_type, old.excerpt, old.verification_status = "direct_evidence", f.excerpt, f.verification_status
    return list(merged.values())


def correlate(findings: list[Finding], identity: dict) -> list[dict]:
    keys = {f.key for f in findings if f.evidence_type == "direct_evidence"}
    company = identity["company"]["value"]
    email_bad = keys & {"free_webmail", "email_domain_mismatch"}
    url_bad = keys & {"lookalike_domain", "url_domain_mismatch"}
    domain_bad = keys & {"new_domain", "lookalike_domain", "suspicious_url", "malicious_url", "tls_issue"}
    chains = []
    sender = "sender" if identity["email"].get("is_sender", True) else "contact email"

    def chain(cid, title, used, why):
        chains.append({"id": cid, "title": title, "signals": sorted(used), "explanation": why})

    if company and email_bad and url_bad:
        chain("impersonation_chain", "Impersonation Chain", email_bad | url_bad,
              f"The message claims {company}, but neither the {sender} domain nor the link is consistent with it.")
    if "upfront_payment" in keys and "urgency" in keys:
        chain("advance_fee", "Advance-Fee Recruitment Scam", {"upfront_payment", "urgency"} | email_bad,
              "An unverified recruiter combines a payment demand with time pressure.")
    if "sensitive_info" in keys and "urgency" in keys and domain_bad:
        chain("credential_harvest", "Credential / PII Harvesting Trap", {"sensitive_info", "urgency"} | domain_bad,
              "A suspicious domain, a request for secrets and time pressure appear together.")
    return chains


def build_graph(findings: list[Finding], identity: dict, chains: list[dict]) -> tuple[list[dict], list[dict]]:
    nodes: dict[str, dict] = {}
    edges: list[dict] = []

    def node(nid, ntype, label, status="unverified", etype="direct_evidence"):
        nodes.setdefault(nid, {"id": nid, "type": ntype, "label": label, "verification_status": status, "evidence_type": etype})
        return nid

    def edge(source, target, relation):
        e = {"source": source, "target": target, "relation": relation}
        if e not in edges:
            edges.append(e)

    message = node("message", "Message", identity.get("content_label", "Submitted content"), "unverified")
    company = recruiter = email = None
    if identity["company"]["value"]:
        company = node("company", "Company", identity["company"]["value"])
    if identity["recruiter"]["value"]:
        recruiter = node("recruiter", "Recruiter", identity["recruiter"]["value"])
    if identity["email"]["domain"]:
        email = node(f"email:{identity['email']['domain']}", "EmailDomain", identity["email"]["domain"], identity["email"]["status"])
    if company:
        source = recruiter or message
        edge(source, company, "CLAIMS_TO_REPRESENT")
        edge(source, company, "UNVERIFIED")
    if email:
        if identity["email"].get("is_sender", True):
            edge(recruiter or message, email, "USES_ADDRESS")
        else:
            edge(message, email, "MENTIONS_ADDRESS")
        if company:
            status = identity["email"]["status"]
            edge(email, company, "MISMATCHES" if status == "flagged" else ("MATCHES" if status == "verified" else "UNVERIFIED"))
    url_nodes = {}
    for u in identity["urls"]:
        nid = node(f"url:{u['domain']}", "ApplicationURL", u["domain"], u["status"])
        url_nodes[u["domain"]] = nid
        edge(message, nid, "LINKS_TO")
        if company:
            edge(nid, company, {"flagged": "MISMATCHES", "verified": "MATCHES"}.get(u["status"], "UNVERIFIED"))

    by_key: dict[str, list[str]] = {}
    for i, f in enumerate(findings):
        nid = node(f"signal:{i}", "MessageIndicator", f.indicator_name, f.verification_status, f.evidence_type)
        by_key.setdefault(f.key, []).append(nid)
        if f.category == "message":
            origin = message
        elif f.category == "identity" and email and f.subject == identity["email"]["domain"]:
            origin = email
        else:
            origin = url_nodes.get(f.subject) or node(f"url:{f.subject}", "ApplicationURL", f.subject, "flagged")
        edge(origin, nid, "TRIGGERS")
    for c in chains:
        cid = node(f"chain:{c['id']}", "Correlation", c["title"], "flagged")
        for key in c["signals"]:
            for nid in by_key.get(key, []):
                edge(nid, cid, "CORROBORATES")
    return list(nodes.values()), edges


def run_engine(raw: list[Finding], identity: dict) -> dict:
    findings = merge_findings(raw)
    chains = correlate(findings, identity)
    nodes, edges = build_graph(findings, identity, chains)
    return {"findings": findings, "correlations": chains, "nodes": nodes, "edges": edges}
