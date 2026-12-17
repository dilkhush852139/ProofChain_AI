"""Runs the LangGraph investigation and persists every result to the database."""
from pathlib import Path

from .agents.intake_agent import sha256_file
from .config import AGENT_VERSION
from .database import SessionLocal
from .models import (AgentRun, AuditLog, Case, Claim, Evidence, EvidenceRelationship, ForensicResult,
                     Report, RiskAssessment, Source)
from .workflows.graph import run_investigation


def audit(db, user_id, action, evidence_id=None, detail=""):
    db.add(AuditLog(user_id=user_id, evidence_id=evidence_id, action=action, detail=detail))
    db.commit()


def analyze_evidence(evidence_id: str, user_id: int | None = None):
    """Background task: opens its own DB session."""
    db = SessionLocal()
    try:
        ev = db.get(Evidence, evidence_id)
        if not ev:
            return
        ev.status = "analyzing"
        case = db.get(Case, ev.case_id)
        if case:
            case.status = "analyzing"
        db.commit()
        audit(db, user_id, "analysis_started", evidence_id)

        state = run_investigation({
            "evidence_id": ev.evidence_id, "file_path": ev.file_url, "file_name": ev.file_name,
            "ext": Path(ev.file_name).suffix.lower(), "expected_hash": ev.file_hash,
        })

        # clear previous results (re-analysis)
        for model in (Claim, ForensicResult, EvidenceRelationship, RiskAssessment, Report):
            if model is Claim:
                ids = [c.claim_id for c in db.query(Claim).filter_by(evidence_id=evidence_id)]
                if ids:
                    db.query(Source).filter(Source.claim_id.in_(ids)).delete(synchronize_session=False)
            db.query(model).filter_by(evidence_id=evidence_id).delete()

        doc, fx, ver, gr, risk = (state.get(k, {}) for k in ("document", "forensics", "verification", "graph", "risk"))
        ev.extracted_text = doc.get("text", "")
        ev.extraction = {"entities": doc.get("entities", {}), "extraction": doc.get("extraction", {}), "gaps": doc.get("gaps", [])}

        for c in ver.get("claims", []):
            row = Claim(evidence_id=evidence_id, claim_type=c["type"], claim_text=c["text"], status=c["status"],
                        explanation=c["explanation"], confidence=c["confidence"])
            db.add(row); db.flush()
            for s in c.get("sources", []):
                db.add(Source(claim_id=row.claim_id, source_url=s["url"], source_type=s["type"], note=s["note"]))

        db.add(ForensicResult(evidence_id=evidence_id, findings=fx.get("findings", []), metadata_info=fx.get("metadata", {}),
                              forensic_score=fx.get("forensic_score", 0), metadata_score=fx.get("metadata_score", 0)))
        db.add(EvidenceRelationship(evidence_id=evidence_id, source_id="graph", target_id="graph", relation="payload", node_data=gr))
        if risk:
            db.add(RiskAssessment(evidence_id=evidence_id, risk_score=risk["risk_score"], category=risk["category"],
                                  components=risk["components"], explanations=risk["explanations"],
                                  recommendations=risk["recommendations"], needs_human_review=risk["needs_human_review"],
                                  review_reasons=risk["review_reasons"], confidence=risk["confidence"]))
        if state.get("report_path"):
            db.add(Report(evidence_id=evidence_id, report_url=state["report_path"], report_hash=sha256_file(state["report_path"])))
        for t in state.get("trace", []):
            db.add(AgentRun(evidence_id=evidence_id, agent_name=t["agent"], agent_version=AGENT_VERSION, status=t["status"],
                            output={"seconds": t["seconds"], "error": t["error"], "at": t["at"]}))

        ev.status = "analyzed"
        if case:
            case.status = "needs_review" if risk.get("needs_human_review") else "completed"
        db.commit()
        audit(db, user_id, "analysis_completed", evidence_id, f"score={risk.get('risk_score')}")
    except Exception as e:
        db.rollback()
        ev = db.get(Evidence, evidence_id)
        if ev:
            ev.status = "failed"
            db.commit()
        audit(db, user_id, "analysis_failed", evidence_id, str(e))
    finally:
        db.close()
