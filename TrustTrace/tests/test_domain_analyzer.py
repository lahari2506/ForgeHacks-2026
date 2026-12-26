import json

import httpx
import pytest

from app.config import Settings
from app.services import domain_analyzer as da
from app.services.brands import find_lookalike


@pytest.mark.parametrize("host", ["g00gle.com", "rnicrosoft.com", "infosys-careers.xyz", "amazom.com", "google.jobs-apply.top"])
def test_lookalikes(host):
    assert find_lookalike(host)


@pytest.mark.parametrize("host", ["careers.google.com", "amazon.jobs", "github.com", "pineapple.com", "boards.greenhouse.io"])
def test_not_lookalikes(host):
    assert not find_lookalike(host)


def test_structure_flags():
    _, flags = da.structure_flags("http://a.b.c.d.example.xyz/@x")
    assert any("subdomains" in f for f in flags) and any(".xyz" in f for f in flags)


def test_mocked_reputation_hits():
    def handler(request):
        if "safebrowsing" in str(request.url):
            return httpx.Response(200, json={"matches": [{"threatType": "SOCIAL_ENGINEERING"}]})
        return httpx.Response(200, json={"query_status": "ok"})

    t = httpx.MockTransport(handler)
    assert da.check_safe_browsing("http://bad.test", "k", t)["listed"]
    assert da.check_urlhaus("http://bad.test", "k", t)["listed"]


def test_missing_keys_timeouts_and_bad_json():
    assert da.check_safe_browsing("http://x.test", "")["status"] == "unavailable"
    assert da.check_urlhaus("http://x.test", "")["status"] == "unavailable"

    def timeout(request):
        raise httpx.ConnectTimeout("slow")

    assert da.check_urlhaus("http://x.test", "k", httpx.MockTransport(timeout))["status"] == "error"
    garbage = httpx.MockTransport(lambda r: httpx.Response(200, content=b"<html>"))
    assert da.check_safe_browsing("http://x.test", "k", garbage)["status"] == "error"


def test_malformed_urls_do_not_crash(offline):
    for url in ("http://[oops", "::::", "http://", "http://host:999999/"):
        da.analyze_url(url, offline)


def test_listed_url_reaches_high_concern(monkeypatch):
    from app.services.evidence_engine import run_engine
    from app.services.identity_analyzer import analyze_identity
    from app.services.risk_engine import assess

    monkeypatch.setattr(da, "check_urlhaus", lambda *a: {"status": "ok", "listed": True})
    monkeypatch.setattr(da, "check_dns", lambda h: {"status": "unavailable"})
    monkeypatch.setattr(da, "check_rdap", lambda d: {"status": "unavailable"})
    monkeypatch.setattr(da, "check_tls", lambda *a: {"status": "unavailable"})
    monkeypatch.setattr(da, "validate_url", lambda u: (_ for _ in ()).throw(da.BlockedURL("test")))
    _, findings, _ = da.analyze_url("http://malware.badsite.net/x", Settings(_env_file=None, enable_network_checks=True))
    identity, _ = analyze_identity(None, None, None, [], None)
    result = run_engine(findings, identity)
    assert assess(result["findings"], [], identity, True)["risk_score"] >= 50
