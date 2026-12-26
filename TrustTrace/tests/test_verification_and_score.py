import pytest

from app.config import Settings
from app.database import SessionLocal
from app import models
from app.services import domain_analyzer as da
from app.services.identity_analyzer import analyze_identity
from app.services.risk_engine import assess
from app.services.types import Finding
from conftest import sample


def run(client, sample_id):
    return client.post("/api/analyze", json=sample(sample_id)).json()


def statuses(report):
    identity = report["identity"]
    return [identity["company"]["status"], identity["recruiter"]["status"], identity["email"]["status"],
            *[u["status"] for u in identity["urls"]], *[n["verification_status"] for n in report["graph"]["nodes"]]]


def test_scenario_b_is_domain_match_not_verified(client):
    r = run(client, "legit")
    assert (r["risk_score"], r["risk_category"], r["findings"], r["correlations"]) == (0, "LOW CONCERN", [], [])
    assert r["identity"]["email"]["status"] == "domain_match"
    assert [u["status"] for u in r["identity"]["urls"]] == ["domain_match"]
    assert "does not independently confirm" in r["identity"]["email"]["note"]
    assert "verified" not in statuses(r)
    assert r["confidence"] != "high"


def test_skipped_checks_are_unavailable(client):
    r = run(client, "legit")
    for check in da.CHECKS:
        result = r["domain_reports"][0][check]
        assert (result["status"], result["verification_status"]) == ("skipped", "unavailable")


def test_reserved_domain_is_unavailable_even_with_network_enabled():
    report, _, _ = da.analyze_url("https://careers.nimbuslabs.example/x", Settings(_env_file=None, enable_network_checks=True))
    assert {report[c]["verification_status"] for c in da.CHECKS} == {"unavailable"}


@pytest.mark.parametrize("name,result,expected", [
    ("tls", {"status": "ok", "valid": True}, "verified"), ("tls", {"status": "ok", "valid": False}, "flagged"),
    ("dns", {"status": "unavailable"}, "unavailable"), ("rdap", {"status": "ok", "age_days": 3}, "flagged"),
    ("urlhaus", {"status": "ok", "listed": False}, "unverified"), ("urlhaus", {"status": "ok", "listed": True}, "flagged"),
])
def test_external_check_states(name, result, expected):
    assert da.check_status(name, result) == expected


def assert_reconciles(r):
    m = r["score_math"]
    assert round(sum(row["applied"] for row in r["score_breakdown"]), 1) == m["pre_cap_subtotal"]
    assert round(m["indicator_subtotal"] + m["synergy_total"] + m["floor_adjustment"], 1) == m["pre_cap_subtotal"]
    assert round(m["indicator_adjusted_total"] - m["group_cap_reduction"], 1) == m["indicator_subtotal"]
    assert round(m["pre_cap_subtotal"] + m["cap_adjustment"] + m["rounding_adjustment"], 1) == m["final_score"]
    for row in r["score_breakdown"]:
        assert round(row["adjusted_weight"] - row["cap_reduction"], 1) == row["applied"]


def test_scenario_a_math(client):
    r = run(client, "fraud")
    assert (r["risk_score"], r["risk_category"], len(r["findings"]), len(r["correlations"])) == (100, "CRITICAL CONCERN", 7, 3)
    assert len(r["graph"]["edges"]) == 22
    assert_reconciles(r)
    m = r["score_math"]
    assert (m["indicator_base_total"], m["group_cap_reduction"], m["indicator_subtotal"]) == (110, 5, 105)
    assert (m["synergy_total"], m["pre_cap_subtotal"], m["cap_adjustment"]) == (15, 120, -20)
    assert [x["applied"] for x in r["score_breakdown"] if x["type"] == "synergy"] == [10, 5, 0]


def test_scenario_c_has_no_displayed_score(client):
    r = run(client, "ambiguous")
    assert r["risk_category"] == "INCONCLUSIVE" and r["confidence"] == "low"
    assert r["score_math"]["displayed_score"] is None
    assert (r["findings"], r["graph"]["edges"]) == ([], [])


def test_fractional_weights_reconcile():
    finding = Finding(key="urgency", indicator_name="u", category="message", explanation="x", severity="medium",
                      confidence=0.33, detection_method="llm_structured", evidence_type="ai_interpretation",
                      source_module="ai_analyzer")
    identity, _ = analyze_identity(None, None, None, [], None)
    assert_reconciles(assess([finding], [], identity, True))


def test_explanations_present(client):
    r = run(client, "fraud")
    assert set(r["metric_explanations"]) == {"risk_score", "classification", "evidence_confidence"}
    assert "not a probability" in r["weights_note"] and r["executive_summary"].count(". ") <= 2


def test_reports_saved_by_old_version_are_corrected_on_read(client):
    created = run(client, "legit")
    with SessionLocal() as db:
        inv = db.get(models.Investigation, created["id"])
        identity = inv.entities.identity
        inv.entities.identity = {**identity, "email": {**identity["email"], "status": "verified"}}
        inv.assessment = {k: v for k, v in inv.assessment.items() if k not in ("score_math", "executive_summary")}
        db.commit()
    r = client.get(f"/api/investigations/{created['id']}").json()
    assert r["identity"]["email"]["status"] == "domain_match"
    assert r["score_math"]["final_score"] == 0 and r["executive_summary"]


def test_old_score_rows_still_add_up(client):
    created = run(client, "fraud")
    new_fields = ("type", "adjusted_weight", "cap_reduction")
    with SessionLocal() as db:
        inv = db.get(models.Investigation, created["id"])
        rows = [{k: v for k, v in row.items() if k not in new_fields}
                for row in inv.assessment["score_breakdown"] if not row["indicator"].startswith("Correlation")]
        rows.append({"indicator": "Correlation synergy", "base_weight": 10, "applied": 15, "note": ""})
        inv.assessment = {**inv.assessment, "score_breakdown": rows}
        inv.assessment.pop("score_math")
        db.commit()
    m = client.get(f"/api/investigations/{created['id']}").json()["score_math"]
    assert (m["indicator_subtotal"], m["synergy_total"], m["pre_cap_subtotal"], m["final_score"]) == (105, 15, 120, 100)
