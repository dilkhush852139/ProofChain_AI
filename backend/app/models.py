from datetime import datetime

from sqlalchemy import JSON, Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from .database import Base


def _now():
    return datetime.utcnow()


class User(Base):
    __tablename__ = "users"
    user_id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    email = Column(String(200), unique=True, index=True, nullable=False)
    password_hash = Column(String(300), nullable=False)
    role = Column(String(30), default="investigator")  # investigator | reviewer | admin
    created_at = Column(DateTime, default=_now)


class Case(Base):
    __tablename__ = "cases"
    case_id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.user_id"), index=True)
    title = Column(String(200), nullable=False)
    domain = Column(String(50), default="employment")
    description = Column(Text, default="")
    status = Column(String(30), default="open")  # open | analyzing | completed | needs_review
    created_at = Column(DateTime, default=_now)
    evidence = relationship("Evidence", back_populates="case")


class Evidence(Base):
    __tablename__ = "evidence"
    evidence_id = Column(String(40), primary_key=True)  # e.g. PC-2026-001
    case_id = Column(Integer, ForeignKey("cases.case_id"), index=True)
    file_name = Column(String(255))
    file_type = Column(String(20))
    file_size = Column(Integer)
    file_hash = Column(String(64))  # SHA-256 captured at upload (chain of custody)
    file_url = Column(String(500))
    status = Column(String(30), default="uploaded")  # uploaded | analyzing | analyzed | failed
    uploaded_at = Column(DateTime, default=_now)
    extracted_text = Column(Text, default="")
    extraction = Column(JSON, default=dict)  # entities, ocr engine, warnings
    case = relationship("Case", back_populates="evidence")


class Claim(Base):
    __tablename__ = "claims"
    claim_id = Column(Integer, primary_key=True)
    evidence_id = Column(String(40), ForeignKey("evidence.evidence_id"), index=True)
    claim_type = Column(String(40))
    claim_text = Column(Text)
    status = Column(String(20))  # supported | unverified | contradicted
    explanation = Column(Text, default="")
    confidence = Column(Float, default=0.0)


class Source(Base):
    __tablename__ = "sources"
    source_id = Column(Integer, primary_key=True)
    claim_id = Column(Integer, ForeignKey("claims.claim_id"), index=True)
    source_url = Column(String(500))
    source_type = Column(String(40))
    note = Column(Text, default="")
    retrieved_at = Column(DateTime, default=_now)


class AgentRun(Base):
    __tablename__ = "agent_runs"
    run_id = Column(Integer, primary_key=True)
    evidence_id = Column(String(40), index=True)
    agent_name = Column(String(60))
    agent_version = Column(String(20))
    status = Column(String(20))
    output = Column(JSON, default=dict)
    started_at = Column(DateTime, default=_now)


class ForensicResult(Base):
    __tablename__ = "forensic_results"
    result_id = Column(Integer, primary_key=True)
    evidence_id = Column(String(40), index=True)
    findings = Column(JSON, default=list)
    metadata_info = Column(JSON, default=dict)
    forensic_score = Column(Float, default=0.0)
    metadata_score = Column(Float, default=0.0)


class EvidenceRelationship(Base):
    __tablename__ = "evidence_relationships"
    relationship_id = Column(Integer, primary_key=True)
    evidence_id = Column(String(40), index=True)
    source_id = Column(String(80))
    target_id = Column(String(80))
    relation = Column(String(60))
    node_data = Column(JSON, default=dict)  # holds the full graph payload on the first row


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"
    assessment_id = Column(Integer, primary_key=True)
    evidence_id = Column(String(40), index=True)
    risk_score = Column(Float)
    category = Column(String(40))
    components = Column(JSON, default=dict)
    explanations = Column(JSON, default=list)
    recommendations = Column(JSON, default=list)
    needs_human_review = Column(Boolean, default=False)
    review_reasons = Column(JSON, default=list)
    confidence = Column(Float, default=0.0)
    created_at = Column(DateTime, default=_now)


class HumanReview(Base):
    __tablename__ = "human_reviews"
    review_id = Column(Integer, primary_key=True)
    evidence_id = Column(String(40), index=True)
    reviewer_id = Column(Integer, ForeignKey("users.user_id"))
    comments = Column(Text)
    decision = Column(String(40))
    created_at = Column(DateTime, default=_now)


class Report(Base):
    __tablename__ = "reports"
    report_id = Column(Integer, primary_key=True)
    evidence_id = Column(String(40), index=True)
    report_url = Column(String(500))
    report_hash = Column(String(64))
    created_at = Column(DateTime, default=_now)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    log_id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=True)
    evidence_id = Column(String(40), nullable=True)
    action = Column(String(200))
    detail = Column(Text, default="")
    timestamp = Column(DateTime, default=_now)
