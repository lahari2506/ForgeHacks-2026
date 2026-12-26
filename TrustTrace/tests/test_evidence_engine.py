from app.services.evidence_engine import correlate, merge_findings
from app.services.identity_analyzer import analyze_identity
from app.services.types import Finding


def make(key, **kw):
    base = dict(key=key, indicator_name=key, category="message", explanation="x", severity="high", confidence=0.8,
                detection_method="deterministic_fallback", source_module="message_analyzer")
    return Finding(**{**base, **kw})


def test_merge_boosts_confidence_and_keeps_provenance():
    merged = merge_findings([make("upfront_payment"),
                             make("upfront_payment", detection_method="llm_structured", source_module="ai_analyzer")])
    assert len(merged) == 1 and merged[0].confidence > 0.8
    assert merged[0].detection_method == "deterministic_fallback+llm_structured"


def test_chains_need_all_signals():
    identity, _ = analyze_identity("Infosys", None, None, [], None)
    assert correlate([make("upfront_payment")], identity) == []
    assert [c["id"] for c in correlate([make("upfront_payment"), make("urgency")], identity)] == ["advance_fee"]


def test_unquoted_ai_claims_do_not_form_chains():
    identity, _ = analyze_identity(None, None, None, [], None)
    assert correlate([make("upfront_payment", evidence_type="ai_interpretation"), make("urgency")], identity) == []
