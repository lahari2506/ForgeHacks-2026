from datetime import timezone

from .. import models


def summary(inv: models.Investigation) -> dict:
    created = inv.created_at if inv.created_at.tzinfo else inv.created_at.replace(tzinfo=timezone.utc)
    return {"id": inv.id, "created_at": created.isoformat(), "input_channel": inv.input_channel,
            "claimed_company": inv.claimed_company, "risk_score": inv.risk_score, "risk_category": inv.risk_category,
            "confidence": inv.confidence, "summary": inv.summary, "is_demo": inv.is_demo}


def report(inv: models.Investigation) -> dict:
    def row(obj, *skip):
        return {c.name: getattr(obj, c.name) for c in obj.__table__.columns if c.name not in ("investigation_id", *skip)}

    return {
        **summary(inv), "status": inv.status, "redacted_message": inv.redacted_message,
        "submitted_url": inv.submitted_url, "claimed_recruiter": inv.claimed_recruiter, **inv.assessment,
        "entities": inv.entities.entities, "identity": inv.entities.identity, "domain_reports": inv.entities.domain_reports,
        "findings": [row(f) for f in inv.findings],
        "graph": {"nodes": inv.graph.nodes_json, "edges": inv.graph.edges_json},
        "correlations": inv.graph.correlations_json,
        "integration_logs": [row(log, "id") for log in inv.integration_logs],
    }
