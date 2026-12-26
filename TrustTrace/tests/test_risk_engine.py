from app.services.identity_analyzer import analyze_identity
from app.services.risk_engine import assess, category_for
from app.services.types import Finding


def test_category_boundaries():
    assert [category_for(s).split()[0] for s in (0, 24, 25, 49, 50, 74, 75, 100)] == \
        ["LOW", "LOW", "MODERATE", "MODERATE", "HIGH", "HIGH", "CRITICAL", "CRITICAL"]


def test_cap_prevents_inflation():
    findings = [Finding(key=k, indicator_name=k, category="identity", explanation="x", severity="high", confidence=0.9,
                        detection_method="deterministic_check", source_module="identity_analyzer")
                for k in ("free_webmail", "email_domain_mismatch", "lookalike_domain", "url_domain_mismatch")]
    identity, _ = analyze_identity("Infosys", None, "a@gmail.com", [], None)
    assert assess(findings, [], identity, False)["risk_score"] == 45
