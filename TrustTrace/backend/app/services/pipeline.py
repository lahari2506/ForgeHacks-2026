"""Orchestrates a full investigation and persists it."""
from sqlalchemy.orm import Session

from .. import models
from ..config import Settings
from ..schemas import AnalyzeRequest
from ..security.redactor import redact
from ..security.sanitizer import INJECTION_PATTERN, clean_text
from .ai_analyzer import analyze_with_llm
from .brands import registrable_domain
from .domain_analyzer import analyze_url, structure_flags, with_scheme
from .evidence_engine import merge_findings, run_engine
from .identity_analyzer import analyze_identity, normalise_domain
from .message_analyzer import analyze_message
from .risk_engine import assess

MAX_URLS = 3


def analyze_text(message: str, settings: Settings):
    text = redact(clean_text(message))
    entities, findings = analyze_message(text)
    ai_entities, ai_findings, tactics, log = analyze_with_llm(text, settings)
    for key, value in ai_entities.items():
        if not entities.get(key):  # deterministic values win
            entities[key] = value
    entities["social_engineering_tactics"] = tactics
    entities["injection_attempt_detected"] = bool(INJECTION_PATTERN.search(text))
    return text, entities, findings + ai_findings, log


def run_investigation(req: AnalyzeRequest, db: Session, settings: Settings, is_demo: bool = False) -> models.Investigation:
    text, entities, findings, llm_log = analyze_text(req.message, settings)
    logs = [llm_log]
    company = redact(clean_text(req.claimed_company)) or entities.get("company_name")
    recruiter = redact(clean_text(req.recruiter_name)) or entities.get("recruiter_name")
    official = normalise_domain(req.official_domain)

    submitted = clean_text(req.url) if req.url else None
    urls, seen = [], set()
    for url in ([submitted] if submitted else []) + entities.get("urls", []):
        host, _ = structure_flags(url)
        key = host or url
        if key not in seen:
            seen.add(key)
            urls.append(url)
    reports = []
    for url in urls[:MAX_URLS]:
        report, url_findings, url_logs = analyze_url(url, settings, company, official)
        reports.append(report)
        findings += url_findings
        logs += url_logs

    identity, identity_findings = analyze_identity(
        company, recruiter, entities.get("email_address"), [with_scheme(u) for u in urls[:MAX_URLS]], official)
    for u in identity["urls"]:
        u["url"] = redact(u["url"])
    result = run_engine(findings + identity_findings, identity)
    risk = assess(result["findings"], result["correlations"], identity, bool(urls))
    if entities["injection_attempt_detected"]:
        identity["notes"].append("The submission contains text that tries to instruct an analyser. It was treated as data and ignored.")

    inv = models.Investigation(
        input_channel=req.input_channel, redacted_message=text,
        submitted_url=redact(submitted) if submitted else None, claimed_company=company, claimed_recruiter=recruiter,
        risk_score=risk["risk_score"], risk_category=risk["risk_category"], confidence=risk["confidence_level"],
        summary=risk["summary_explanation"], is_demo=is_demo,
        assessment={k: risk[k] for k in ("is_inconclusive", "score_breakdown", "score_math", "executive_summary", "recommended_actions", "disclaimer")},
    )
    inv.entities = models.ExtractedEntities(entities=entities, identity=identity, domain_reports=reports)
    inv.findings = [models.FindingRow(**f.model_dump()) for f in result["findings"]]
    inv.graph = models.EvidenceGraphRow(nodes_json=result["nodes"], edges_json=result["edges"],
                                        correlations_json=result["correlations"])
    inv.integration_logs = [models.IntegrationLog(**log.model_dump()) for log in logs]
    db.add(inv)
    db.commit()
    return inv
