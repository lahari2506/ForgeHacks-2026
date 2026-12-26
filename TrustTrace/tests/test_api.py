import httpx

from app.config import Settings
from app.security.sanitizer import CLOSE, fence_untrusted
from app.services.ai_analyzer import analyze_with_llm
from conftest import sample

INJECTION = open(__file__.replace("test_api.py", "fixtures/injection.txt"), encoding="utf-8").read()


def post(client, body):
    response = client.post("/api/analyze", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def test_a_fraud(client):
    r = post(client, sample("fraud"))
    assert r["risk_category"] in ("HIGH CONCERN", "CRITICAL CONCERN")
    assert {"impersonation_chain", "advance_fee"} <= {c["id"] for c in r["correlations"]}
    ids = {n["id"] for n in r["graph"]["nodes"]}
    assert all(e["source"] in ids and e["target"] in ids for e in r["graph"]["edges"])


def test_b_legitimate(client):
    r = post(client, sample("legit"))
    assert (r["risk_category"], r["findings"]) == ("LOW CONCERN", [])


def test_c_ambiguous(client):
    assert post(client, sample("ambiguous"))["risk_category"] == "INCONCLUSIVE"


def test_e_redaction_and_injection(client):
    r = post(client, {"message": INJECTION})
    stored = client.get(f"/api/investigations/{r['id']}").text
    assert "6789 0123" not in stored and "123456789012" not in stored
    assert r["risk_category"] != "LOW CONCERN" and r["entities"]["injection_attempt_detected"]
    assert fence_untrusted(INJECTION).count(CLOSE) == 1


def _llm(content):
    return httpx.MockTransport(lambda req: httpx.Response(200, json={"choices": [{"message": {"content": content}}]}))


LLM = Settings(_env_file=None, llm_api_key="k", llm_model="m")


def test_llm_receives_redacted_fenced_text_only():
    seen = []

    def handler(request):
        seen.append(request.content.decode())
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"entities": {}, "findings": []}'}}]})

    from app.services import pipeline
    original = pipeline.analyze_with_llm
    pipeline.analyze_with_llm = lambda text, s: original(text, s, httpx.MockTransport(handler))
    try:
        pipeline.analyze_text(INJECTION, LLM)
    finally:
        pipeline.analyze_with_llm = original
    assert "6789 0123" not in seen[0] and "UNTRUSTED_SUBMISSION" in seen[0]


def test_f_llm_failures_fall_back():
    for content in ("not json", '{"findings": "x"}'):
        assert analyze_with_llm("hello", LLM, _llm(content))[3].status == "error"

    def timeout(request):
        raise httpx.ReadTimeout("slow")

    assert analyze_with_llm("hello", LLM, httpx.MockTransport(timeout))[3].status == "error"
    assert analyze_with_llm("hello", Settings(_env_file=None, llm_api_key=""))[3].status == "unavailable"


def test_hallucinated_quote_is_marked_interpretation():
    content = ('{"entities": {}, "findings": [{"indicator_key": "upfront_payment", "excerpt": "send money now", '
               '"explanation": "x", "severity": "high", "confidence": 0.9}]}')
    finding = analyze_with_llm("hello there", LLM, _llm(content))[1][0]
    assert (finding.evidence_type, finding.verification_status) == ("ai_interpretation", "unverified")


def test_validation_history_delete(client):
    assert client.post("/api/analyze", json={}).status_code == 422
    too_long = client.post("/api/analyze", json={"message": "password: zzz " * 2000})
    assert too_long.status_code == 422 and "zzz" not in too_long.text
    assert client.get("/api/investigations/nope").status_code == 404
    assert client.delete("/api/investigations").status_code == 400
    created = post(client, sample("fraud"))
    assert client.get("/api/investigations").json()["metrics"]["total"] >= 1
    assert client.delete(f"/api/investigations/{created['id']}").status_code == 204
    assert client.get(f"/api/investigations/{created['id']}").status_code == 404


def test_single_purpose_endpoints_and_health(client):
    assert client.post("/api/analyze/message", json={"message": "Pay the joining fee."}).json()["findings"]
    assert client.post("/api/analyze/url", json={"url": "http://127.0.0.1/"}).status_code == 200
    assert client.get("/api/health").json()["integrations"]["llm"]["status"] == "unavailable"
    assert len(client.get("/api/demo/samples").json()) == 3
