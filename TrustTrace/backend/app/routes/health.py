from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..config import WEIGHTS, get_settings
from ..database import get_db

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health(db: Session = Depends(get_db)):
    s = get_settings()
    try:
        db.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        database = "error"
    net = "enabled" if s.enable_network_checks else "disabled"
    return {"status": "ok" if database == "ok" else "degraded", "database": database, "integrations": {
        "llm": {"status": "configured" if s.llm_api_key and s.llm_model else "unavailable",
                "provider": s.llm_provider if s.llm_api_key else None},
        "google_safe_browsing": "configured" if s.google_safe_browsing_api_key and s.enable_network_checks else "unavailable",
        "urlhaus": "configured" if s.urlhaus_auth_key and s.enable_network_checks else "unavailable",
        "rdap": net, "dns": net, "tls": net}}


@router.get("/settings")
def settings_info():
    return {"weights": WEIGHTS, "note": "Provisional illustrative weights, not validated probabilities."}
