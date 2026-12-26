from datetime import timezone

from .. import models
from ..services.domain_analyzer import CHECKS, label_checks
from ..services.risk_engine import METRIC_EXPLANATIONS, WEIGHTS_NOTE, reconcile


def summary(inv: models.Investigation) -> dict:
    created = inv.created_at if inv.created_at.tzinfo else inv.created_at.replace(tzinfo=timezone.utc)
    return {"id": inv.id, "created_at": created.isoformat(), "input_channel": inv.input_channel,
            "claimed_company": inv.claimed_company, "risk_score": inv.risk_score, "risk_category": inv.risk_category,
            "confidence": inv.confidence, "summary": inv.summary, "is_demo": inv.is_demo}


def _upgrade(data: dict) -> dict:
    """Correct reports saved by earlier versions at read time; the database is not rewritten."""
    identity = data["identity"]
    # Identity was only ever compared as text, so a stored "verified" really means "domain_match".
    fix = lambda status: "domain_match" if status == "verified" else status
    email = identity["email"]
    urls = [{**u, "status": fix(u["status"])} for u in identity["urls"]]
    data["identity"] = {**identity, "email": {**email, "status": fix(email["status"])}, "urls": urls}
    data["graph"]["nodes"] = [
        {**n, "verification_status": fix(n["verification_status"])} if n["type"] in ("EmailDomain", "ApplicationURL") else n
        for n in data["graph"]["nodes"]]
    data["domain_reports"] = [label_checks(dict(d)) if all(k in d for k in CHECKS) else d for d in data["domain_reports"]]
    def row_defaults(r: dict) -> dict:
        kind = {"Correlation synergy": "synergy", "Known-malicious floor": "floor"}.get(r["indicator"], "indicator")
        return {"type": kind, "adjusted_weight": r["applied"], "cap_reduction": 0, **r}

    data["score_breakdown"] = [row_defaults(r) for r in data["score_breakdown"]]
    data.setdefault("score_math", reconcile(data["score_breakdown"], data["risk_score"], data["is_inconclusive"]))
    data.setdefault("executive_summary", data["summary"])
    return {**data, "metric_explanations": METRIC_EXPLANATIONS, "weights_note": WEIGHTS_NOTE}


def report(inv: models.Investigation) -> dict:
    def row(obj, *skip):
        return {c.name: getattr(obj, c.name) for c in obj.__table__.columns if c.name not in ("investigation_id", *skip)}

    return _upgrade({
        **summary(inv), "status": inv.status, "redacted_message": inv.redacted_message,
        "submitted_url": inv.submitted_url, "claimed_recruiter": inv.claimed_recruiter, **inv.assessment,
        "entities": inv.entities.entities, "identity": inv.entities.identity, "domain_reports": inv.entities.domain_reports,
        "findings": [row(f) for f in inv.findings],
        "graph": {"nodes": inv.graph.nodes_json, "edges": inv.graph.edges_json},
        "correlations": inv.graph.correlations_json,
        "integration_logs": [row(log, "id") for log in inv.integration_logs],
    })
