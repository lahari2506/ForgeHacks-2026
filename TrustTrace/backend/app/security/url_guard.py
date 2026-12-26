"""SSRF protection. Every outbound request that involves submitted data goes through here."""
import ipaddress
import socket
from collections.abc import Callable
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx

from ..config import HTTP_TIMEOUT, MAX_RESPONSE_BYTES

ALLOWED_PORTS = {80, 443, 8080, 8443}
Resolver = Callable[[str], list[str]]


class BlockedURL(ValueError):
    pass


@dataclass
class SafeURL:
    url: str
    scheme: str
    host: str
    port: int
    ips: list[str] = field(default_factory=list)


def system_resolver(host: str) -> list[str]:
    return sorted({info[4][0] for info in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)})


def ip_is_public(value: str) -> bool:
    ip = ipaddress.ip_address(value.split("%")[0])
    if isinstance(ip, ipaddress.IPv6Address):
        embedded = ip.ipv4_mapped or ip.sixtofour
        if embedded:
            ip = embedded
    return ip.is_global and not (ip.is_multicast or ip.is_reserved or ip.is_unspecified)


def literal_ip(host: str) -> str | None:
    """Recognise IP literals, including decimal/hex/octal IPv4 forms."""
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        pass
    try:
        return socket.inet_ntoa(socket.inet_aton(host))
    except OSError:
        return None


def validate_url(url: str, resolver: Resolver = system_resolver) -> SafeURL:
    if any(c.isspace() or ord(c) < 32 for c in url) or "\\" in url:
        raise BlockedURL("URL contains whitespace, control characters or backslashes")
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as exc:
        raise BlockedURL("Malformed URL") from exc
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https"):
        raise BlockedURL(f"Scheme '{scheme or 'none'}' is not allowed")
    host = (parts.hostname or "").rstrip(".").lower()
    if not host:
        raise BlockedURL("URL has no host")
    if parts.username is not None or parts.password is not None:
        raise BlockedURL("URLs containing credentials or '@' are not fetched")
    port = port or (443 if scheme == "https" else 80)
    if port not in ALLOWED_PORTS:
        raise BlockedURL(f"Port {port} is not allowed")
    if host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
        raise BlockedURL("Local hostnames are blocked")
    ip = literal_ip(host)
    if ip:
        ips = [ip]
    else:
        try:
            ips = resolver(host)
        except (OSError, UnicodeError) as exc:
            raise BlockedURL("Host could not be resolved") from exc
    if not ips or not all(ip_is_public(i) for i in ips):
        raise BlockedURL("Host resolves to a private, loopback, link-local or reserved address")
    return SafeURL(url, scheme, host, port, ips)


@dataclass
class FetchResult:
    final_url: str
    status_code: int
    body: bytes
    hops: list[str]


def safe_fetch(url: str, resolver: Resolver = system_resolver, max_redirects: int = 3,
               transport: httpx.BaseTransport | None = None) -> FetchResult:
    """GET with per-hop validation, IP pinning (anti DNS rebinding) and a size cap."""
    hops: list[str] = []
    with httpx.Client(timeout=HTTP_TIMEOUT, follow_redirects=False, transport=transport, trust_env=False) as client:
        for _ in range(max_redirects + 1):
            safe = validate_url(url, resolver)
            hops.append(url)
            parts = urlsplit(url)
            ip = safe.ips[0]
            netloc = f"[{ip}]:{safe.port}" if ":" in ip else f"{ip}:{safe.port}"
            pinned = urlunsplit((safe.scheme, netloc, parts.path or "/", parts.query, ""))
            request = client.build_request("GET", pinned, headers={"Host": parts.netloc, "User-Agent": "TrustTrace/1.0"},
                                           extensions={"sni_hostname": safe.host})
            response = client.send(request, stream=True)
            try:
                location = response.headers.get("location")
                if response.is_redirect and location:
                    url = urljoin(url, location)
                    continue
                body = b""
                for chunk in response.iter_bytes():
                    body += chunk
                    if len(body) > MAX_RESPONSE_BYTES:
                        raise BlockedURL("Response exceeds size limit")
                return FetchResult(url, response.status_code, body, hops)
            finally:
                response.close()
    raise BlockedURL("Too many redirects")
