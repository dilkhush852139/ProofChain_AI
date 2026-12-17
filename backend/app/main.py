from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from . import models, schemas
from .agents.intake_agent import make_evidence_id, sha256_bytes, validate_upload
from .auth import create_token, get_current_user, hash_password, verify_password
from .config import CORS_ORIGINS, EVIDENCE_DIR
from .database import Base, engine, get_db
from .services import analyze_evidence, audit

Base.metadata.create_all(bind=engine)

app = FastAPI(title="ProofChain AI", version="1.0.0",
              description="Explainable multi-agent digital evidence verification. Investigation-support only; not legal proof.")
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


# ---------- helpers ----------
def _own_case(db: Session, case_id: int, user: models.User) -> models.Case:
    case = db.get(models.Case, case_id)
    if not case or (case.user_id != user.user_id and user.role not in ("admin", "reviewer")):
        raise HTTPException(404, "Case not found")
    return case


def _own_evidence(db: Session, evidence_id: str, user: models.User) -> models.Evidence:
    ev = db.get(models.Evidence, evidence_id)
    if not ev:
        raise HTTPException(404, "Evidence not found")
    _own_case(db, ev.case_id, user)
    return ev


def _ev_dict(ev: models.Evidence) -> dict:
    return {"evidence_id": ev.evidence_id, "case_id": ev.case_id, "file_name": ev.file_name, "file_type": ev.file_type,
            "file_size": ev.file_size, "sha256": ev.file_hash, "status": ev.status, "uploaded_at": ev.uploaded_at.isoformat()}


# ---------- auth ----------
@app.post("/api/auth/register")
def register(body: schemas.RegisterIn, db: Session = Depends(get_db)):
    if db.query(models.User).filter_by(email=body.email.lower()).first():
        raise HTTPException(400, "Email already registered")
    first = db.query(models.User).count() == 0
    user = models.User(name=body.name, email=body.email.lower(), password_hash=hash_password(body.password),
                       role="admin" if first else "investigator")
    db.add(user); db.commit(); db.refresh(user)
    audit(db, user.user_id, "register")
    return {"token": create_token(user), "user": {"id": user.user_id, "name": user.name, "email": user.email, "role": user.role}}


@app.post("/api/auth/login")
def login(body: schemas.LoginIn, db: Session = Depends(get_db)):
    user = db.query(models.User).filter_by(email=body.email.lower()).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    audit(db, user.user_id, "login")
    return {"token": create_token(user), "user": {"id": user.user_id, "name": user.name, "email": user.email, "role": user.role}}


@app.get("/api/auth/me")
def me(user: models.User = Depends(get_current_user)):
    return {"id": user.user_id, "name": user.name, "email": user.email, "role": user.role}


# ---------- cases ----------
@app.post("/api/cases")
def create_case(body: schemas.CaseIn, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    case = models.Case(user_id=user.user_id, title=body.title, domain=body.domain, description=body.description)
    db.add(case); db.commit(); db.refresh(case)
    audit(db, user.user_id, "case_created", detail=case.title)
    return {"case_id": case.case_id, "title": case.title, "status": case.status}


def _case_summary(db: Session, c: models.Case) -> dict:
    evs = db.query(models.Evidence).filter_by(case_id=c.case_id).all()
    scores = []
    for e in evs:
        r = db.query(models.RiskAssessment).filter_by(evidence_id=e.evidence_id).first()
        if r:
            scores.append({"evidence_id": e.evidence_id, "score": r.risk_score, "category": r.category, "needs_review": r.needs_human_review})
    return {"case_id": c.case_id, "title": c.title, "domain": c.domain, "description": c.description, "status": c.status,
            "created_at": c.created_at.isoformat(), "evidence_count": len(evs), "assessments": scores,
            "evidence": [_ev_dict(e) for e in evs]}


@app.get("/api/cases")
def list_cases(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    q = db.query(models.Case)
    if user.role not in ("admin", "reviewer"):
        q = q.filter_by(user_id=user.user_id)
    return [_case_summary(db, c) for c in q.order_by(models.Case.created_at.desc()).all()]


@app.get("/api/cases/{case_id}")
def get_case(case_id: int, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    return _case_summary(db, _own_case(db, case_id, user))


# ---------- evidence ----------
@app.post("/api/evidence/upload")
async def upload_evidence(background: BackgroundTasks, case_id: int = Form(...), analyze: bool = Form(True),
                          file: UploadFile = File(...), db: Session = Depends(get_db),
                          user: models.User = Depends(get_current_user)):
    _own_case(db, case_id, user)
    data = await file.read()
    ok, msg = validate_upload(file.filename or "", len(data))
    if not ok:
        raise HTTPException(400, msg)
    digest = sha256_bytes(data)
    seq = db.query(models.Evidence).count() + 1
    ev_id = make_evidence_id(seq)
    while db.get(models.Evidence, ev_id):
        seq += 1; ev_id = make_evidence_id(seq)
    ext = Path(file.filename).suffix.lower()
    dest = EVIDENCE_DIR / f"{ev_id}{ext}"  # stored under our own name: never trust user-supplied paths
    dest.write_bytes(data)
    ev = models.Evidence(evidence_id=ev_id, case_id=case_id, file_name=Path(file.filename).name, file_type=ext.lstrip("."),
                         file_size=len(data), file_hash=digest, file_url=str(dest))
    db.add(ev); db.commit()
    audit(db, user.user_id, "evidence_uploaded", ev_id, f"{ev.file_name} sha256={digest}")
    if analyze:
        background.add_task(analyze_evidence, ev_id, user.user_id)
    return _ev_dict(ev)


@app.get("/api/evidence/{evidence_id}")
def get_evidence(evidence_id: str, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    ev = _own_evidence(db, evidence_id, user)
    return {**_ev_dict(ev), "extracted_text": ev.extracted_text, "extraction": ev.extraction}


@app.post("/api/evidence/{evidence_id}/analyze")
def start_analysis(evidence_id: str, background: BackgroundTasks, db: Session = Depends(get_db),
                   user: models.User = Depends(get_current_user)):
    ev = _own_evidence(db, evidence_id, user)
    ev.status = "analyzing"; db.commit()
    background.add_task(analyze_evidence, evidence_id, user.user_id)
    return {"evidence_id": evidence_id, "status": "analyzing"}


@app.get("/api/evidence/{evidence_id}/custody")
def custody(evidence_id: str, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    ev = _own_evidence(db, evidence_id, user)
    logs = db.query(models.AuditLog).filter_by(evidence_id=evidence_id).order_by(models.AuditLog.timestamp).all()
    runs = db.query(models.AgentRun).filter_by(evidence_id=evidence_id).order_by(models.AgentRun.run_id).all()
    return {"evidence_id": evidence_id, "original_sha256": ev.file_hash,
            "audit": [{"action": l.action, "detail": l.detail, "at": l.timestamp.isoformat()} for l in logs],
            "agent_runs": [{"agent": r.agent_name, "version": r.agent_version, "status": r.status, **(r.output or {})} for r in runs]}


# ---------- analysis results ----------
@app.get("/api/analysis/{evidence_id}")
def get_analysis(evidence_id: str, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    ev = _own_evidence(db, evidence_id, user)
    fx = db.query(models.ForensicResult).filter_by(evidence_id=evidence_id).first()
    return {**_ev_dict(ev), "text": ev.extracted_text, "extraction": ev.extraction,
            "forensics": {"findings": fx.findings, "metadata": fx.metadata_info, "forensic_score": fx.forensic_score,
                          "metadata_score": fx.metadata_score} if fx else None}


@app.get("/api/claims/{evidence_id}")
def get_claims(evidence_id: str, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    _own_evidence(db, evidence_id, user)
    out = []
    for c in db.query(models.Claim).filter_by(evidence_id=evidence_id).all():
        srcs = db.query(models.Source).filter_by(claim_id=c.claim_id).all()
        out.append({"claim_id": c.claim_id, "type": c.claim_type, "text": c.claim_text, "status": c.status,
                    "explanation": c.explanation, "confidence": c.confidence,
                    "sources": [{"url": s.source_url, "type": s.source_type, "note": s.note, "retrieved_at": s.retrieved_at.isoformat()} for s in srcs]})
    return out


@app.get("/api/graph/{evidence_id}")
def get_graph(evidence_id: str, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    _own_evidence(db, evidence_id, user)
    row = db.query(models.EvidenceRelationship).filter_by(evidence_id=evidence_id).first()
    return row.node_data if row else {"nodes": [], "edges": [], "contradictions": []}


@app.get("/api/risk/{evidence_id}")
def get_risk(evidence_id: str, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    _own_evidence(db, evidence_id, user)
    r = db.query(models.RiskAssessment).filter_by(evidence_id=evidence_id).first()
    if not r:
        raise HTTPException(404, "No risk assessment yet")
    return {"risk_score": r.risk_score, "category": r.category, "components": r.components, "explanations": r.explanations,
            "recommendations": r.recommendations, "needs_human_review": r.needs_human_review,
            "review_reasons": r.review_reasons, "confidence": r.confidence,
            "disclaimer": "Prototype thresholds, not validated probabilities. High risk does not mean fake."}


@app.get("/api/reports/{evidence_id}")
def download_report(evidence_id: str, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    _own_evidence(db, evidence_id, user)
    rep = db.query(models.Report).filter_by(evidence_id=evidence_id).first()
    if not rep or not Path(rep.report_url).exists():
        raise HTTPException(404, "Report not available")
    audit(db, user.user_id, "report_downloaded", evidence_id)
    return FileResponse(rep.report_url, media_type="application/pdf", filename=f"{evidence_id}_report.pdf")


# ---------- human review ----------
@app.post("/api/review/{evidence_id}")
def submit_review(evidence_id: str, body: schemas.ReviewIn, db: Session = Depends(get_db),
                  user: models.User = Depends(get_current_user)):
    ev = _own_evidence(db, evidence_id, user)
    db.add(models.HumanReview(evidence_id=evidence_id, reviewer_id=user.user_id, comments=body.comments, decision=body.decision))
    case = db.get(models.Case, ev.case_id)
    case.status = "completed"
    db.commit()
    audit(db, user.user_id, "human_review_submitted", evidence_id, body.decision)
    return {"ok": True}


@app.get("/api/review/{evidence_id}")
def list_reviews(evidence_id: str, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    _own_evidence(db, evidence_id, user)
    rows = db.query(models.HumanReview).filter_by(evidence_id=evidence_id).order_by(models.HumanReview.created_at.desc()).all()
    return [{"comments": r.comments, "decision": r.decision, "at": r.created_at.isoformat(), "reviewer_id": r.reviewer_id} for r in rows]


@app.get("/api/health")
def health():
    return {"status": "ok"}
