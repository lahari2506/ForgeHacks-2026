from pydantic import BaseModel, Field


class Finding(BaseModel):
    key: str                      # canonical indicator id, matches config.WEIGHTS
    indicator_name: str
    category: str                 # message | identity | url
    excerpt: str = ""
    explanation: str
    severity: str                 # low | medium | high | critical
    confidence: float = Field(ge=0, le=1)
    detection_method: str         # deterministic_fallback | deterministic_check | llm_structured
    evidence_type: str = "direct_evidence"
    verification_status: str = "flagged"
    source_module: str
    subject: str = ""             # domain or URL the finding is about
    weight_applied: float = 0


class IntegrationStatus(BaseModel):
    integration_name: str
    status: str                   # ok | unavailable | error | skipped
    note: str = ""
