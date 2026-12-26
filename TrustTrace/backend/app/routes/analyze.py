from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..samples import SAMPLES
from ..schemas import AnalyzeRequest, MessageRequest, UrlRequest
from ..security.sanitizer import clean_text
from ..services.domain_analyzer import analyze_url
from ..services.evidence_engine import merge_findings
from ..services.identity_analyzer import normalise_domain
from ..services.pipeline import analyze_text, run_investigation
from .serialize import report

router = APIRouter(prefix="/api", tags=["analyze"])


@router.post("/analyze")
def analyze(req: AnalyzeRequest, db: Session = Depends(get_db)):
    return report(run_investigation(req, db, get_settings()))


@router.post("/analyze/message")
def analyze_message_only(req: MessageRequest):
    text, entities, findings, log = analyze_text(req.message, get_settings())
    return {"redacted_message": text, "entities": entities, "findings": merge_findings(findings), "integration_logs": [log]}


@router.post("/analyze/url")
def analyze_url_only(req: UrlRequest):
    domain_report, findings, logs = analyze_url(clean_text(req.url), get_settings(), req.claimed_company,
                                                normalise_domain(req.official_domain))
    return {"domain_report": domain_report, "findings": findings, "integration_logs": logs}


@router.get("/demo/samples")
def samples():
    return SAMPLES
