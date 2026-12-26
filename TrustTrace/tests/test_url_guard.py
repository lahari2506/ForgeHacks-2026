import httpx
import pytest

from app.security.url_guard import BlockedURL, safe_fetch, validate_url

PUBLIC = lambda host: ["93.184.216.34"]


@pytest.mark.parametrize("url", [
    "http://127.0.0.1/", "http://169.254.169.254/latest/meta-data", "http://10.0.0.5/", "file:///etc/passwd",
    "http://localhost:8000/", "http://[::1]/", "http://192.168.1.1/", "http://172.16.0.1/", "http://2130706433/",
    "http://0x7f.1/", "http://[::ffff:127.0.0.1]/", "ftp://example.com/", "gopher://example.com/",
    "http://user@example.com/", "http://224.0.0.1/", "http://example.com:22/",
])
def test_blocked(url):
    with pytest.raises(BlockedURL):
        validate_url(url, PUBLIC)


def test_private_dns_answer_blocked():
    with pytest.raises(BlockedURL):
        validate_url("https://rebind.example.com", lambda h: ["93.184.216.34", "10.0.0.1"])


def test_redirect_to_metadata_blocked():
    transport = httpx.MockTransport(lambda r: httpx.Response(302, headers={"location": "http://169.254.169.254/"}))
    with pytest.raises(BlockedURL):
        safe_fetch("https://public.example.com", PUBLIC, transport=transport)


def test_size_limit_and_ip_pinning():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, content=b"x" * 300_000)

    with pytest.raises(BlockedURL):
        safe_fetch("https://public.example.com", PUBLIC, transport=httpx.MockTransport(handler))
    assert seen[0].url.host == "93.184.216.34" and seen[0].headers["host"] == "public.example.com"
