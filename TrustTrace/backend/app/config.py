from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"

# Provisional, illustrative weights. They are NOT validated fraud probabilities.
WEIGHTS: dict[str, int] = {
    "malicious_url": 35,
    "upfront_payment": 25,
    "email_domain_mismatch": 20,
    "sensitive_info": 15,
    "urgency": 10,
    "lookalike_domain": 25,
    "new_domain": 15,
    "free_webmail": 15,
    "unusual_process": 10,
    # Additions beyond the core matrix
    "suspicious_promise": 10,
    "url_domain_mismatch": 10,
    "suspicious_url": 10,
    "tls_issue": 10,
}
# Related signals share a cap so one underlying fact cannot inflate the score.
GROUP_CAPS = {
    "identity": ({"email_domain_mismatch", "free_webmail", "url_domain_mismatch", "lookalike_domain"}, 45),
    "url": ({"malicious_url", "new_domain", "suspicious_url", "tls_issue"}, 45),
}
SYNERGY_PER_CHAIN = 10
SYNERGY_CAP = 15
MALICIOUS_URL_FLOOR = 50
NEW_DOMAIN_DAYS = 30

MAX_MESSAGE_CHARS = 20_000
MAX_URL_CHARS = 2_048
HTTP_TIMEOUT = 5.0
MAX_RESPONSE_BYTES = 256 * 1024


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    llm_provider: str = "openai"
    llm_api_key: str = ""
    llm_model: str = ""
    llm_base_url: str = ""
    llm_timeout_seconds: float = 20.0
    google_safe_browsing_api_key: str = ""
    urlhaus_auth_key: str = ""
    enable_network_checks: bool = True
    database_url: str = ""
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    seed_demo_data: bool = True

    @property
    def db_url(self) -> str:
        return self.database_url or f"sqlite:///{(BACKEND / 'trusttrace.db').as_posix()}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
