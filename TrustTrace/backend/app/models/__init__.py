import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base


def _child():
    return mapped_column(ForeignKey("investigations.id", ondelete="CASCADE"), index=True)


class Investigation(Base):
    __tablename__ = "investigations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)
    status: Mapped[str] = mapped_column(String(20), default="completed")
    input_channel: Mapped[str] = mapped_column(String(20))
    redacted_message: Mapped[str] = mapped_column(Text, default="")
    submitted_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    claimed_company: Mapped[str | None] = mapped_column(String(200), nullable=True)
    claimed_recruiter: Mapped[str | None] = mapped_column(String(200), nullable=True)
    risk_score: Mapped[int] = mapped_column(Integer)
    risk_category: Mapped[str] = mapped_column(String(30), index=True)
    confidence: Mapped[str] = mapped_column(String(10))
    summary: Mapped[str] = mapped_column(Text)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    assessment: Mapped[dict] = mapped_column(JSON, default=dict)

    entities: Mapped["ExtractedEntities"] = relationship(cascade="all, delete-orphan", uselist=False)
    findings: Mapped[list["FindingRow"]] = relationship(cascade="all, delete-orphan", order_by="FindingRow.id")
    graph: Mapped["EvidenceGraphRow"] = relationship(cascade="all, delete-orphan", uselist=False)
    integration_logs: Mapped[list["IntegrationLog"]] = relationship(cascade="all, delete-orphan", order_by="IntegrationLog.id")


class ExtractedEntities(Base):
    __tablename__ = "extracted_entities"
    id: Mapped[int] = mapped_column(primary_key=True)
    investigation_id: Mapped[str] = _child()
    entities: Mapped[dict] = mapped_column(JSON)
    identity: Mapped[dict] = mapped_column(JSON)
    domain_reports: Mapped[list] = mapped_column(JSON)


class FindingRow(Base):
    __tablename__ = "findings"
    id: Mapped[int] = mapped_column(primary_key=True)
    investigation_id: Mapped[str] = _child()
    key: Mapped[str] = mapped_column(String(40))
    indicator_name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(40))
    excerpt: Mapped[str] = mapped_column(Text)
    explanation: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String(10))
    confidence: Mapped[float] = mapped_column(Float)
    detection_method: Mapped[str] = mapped_column(String(80))
    evidence_type: Mapped[str] = mapped_column(String(30))
    verification_status: Mapped[str] = mapped_column(String(20))
    source_module: Mapped[str] = mapped_column(String(80))
    subject: Mapped[str] = mapped_column(String(255), default="")
    weight_applied: Mapped[float] = mapped_column(Float, default=0)


class EvidenceGraphRow(Base):
    __tablename__ = "evidence_graphs"
    id: Mapped[int] = mapped_column(primary_key=True)
    investigation_id: Mapped[str] = _child()
    nodes_json: Mapped[list] = mapped_column(JSON)
    edges_json: Mapped[list] = mapped_column(JSON)
    correlations_json: Mapped[list] = mapped_column(JSON)


class IntegrationLog(Base):
    __tablename__ = "integration_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    investigation_id: Mapped[str] = _child()
    integration_name: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(20))
    note: Mapped[str] = mapped_column(Text, default="")
