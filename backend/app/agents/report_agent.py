"""Agent 6 - Risk Assessment & Report Agent.

R = 0.30*F + 0.30*C + 0.20*M + 0.20*E   (each component normalized 0-100)

Categories (prototype thresholds, NOT validated probabilities):
  0-24 Low | 25-49 Moderate | 50-74 High | 75-100 Critical
High risk does not mean 'fake'. The output always lists the reasons, limits and
what a human should verify. Low confidence routes the case to human review.
"""
from datetime import datetime
from pathlib import Path

from ..config import REPORT_DIR

AGENT_NAME = "Risk Assessment & Report Agent"
WEIGHTS = {"forensic": 0.30, "claims": 0.30, "metadata": 0.20, "consistency": 0.20}


def categorize(score: float) -> str:
    if score < 25:
        return "Low risk indicators"
    if score < 50:
        return "Moderate risk indicators"
    if score < 75:
        return "High risk indicators"
    return "Critical risk indicators"


def build_assessment(state: dict) -> dict:
    forensics, ver, graph = state.get("forensics", {}), state.get("verification", {}), state.get("graph", {})
    doc, intake = state.get("document", {}), state.get("intake", {})
    comp = {
        "forensic": float(forensics.get("forensic_score", 0)),
        "claims": float(ver.get("claim_score", 0)),
        "metadata": float(forensics.get("metadata_score", 0)),
        "consistency": float(graph.get("evidence_score", 0)),
    }
    weighted = round(sum(WEIGHTS[k] * comp[k] for k in WEIGHTS), 1)
    score, floor_notes = weighted, []
    claims_all = ver.get("claims", [])
    # Transparent override rules: a single strong indicator should not be averaged away.
    if any(c["type"] == "fee_request" and c["status"] == "contradicted" for c in claims_all):
        floor_notes.append(("Payment requested from the recipient", 55))
    if any(c["type"] == "email" and c["status"] == "contradicted" for c in claims_all):
        floor_notes.append(("Free-mail contact for an organization", 35))
    if intake and not intake.get("integrity_ok", True):
        floor_notes.append(("File hash changed since upload", 60))
    for _, fl in floor_notes:
        score = max(score, float(fl))

    explanations = []
    top_floor = max((fl for _, fl in floor_notes), default=0)
    for why, fl in sorted(floor_notes, key=lambda x: -x[1]):
        if weighted < top_floor and fl == top_floor:
            explanations.append({"label": "Rule applied", "text": f"Weighted score was {weighted}, raised to at least {fl} because: {why}. Strong single indicators are not averaged away."})
            top_floor = -1  # only one deciding rule
        elif fl < max((f for _, f in floor_notes), default=0):
            explanations.append({"label": "Note", "text": f"Also triggered: {why} (rule minimum {fl}); the higher rule set the final score."})
    for f in forensics.get("findings", []):
        explanations.append({"label": "Detected" if f["severity"] >= 20 else "Note", "text": f"{f['indicator']}: {f['detail']}"})
    for c in ver.get("claims", []):
        label = {"supported": "Supported", "contradicted": "Contradicted", "unverified": "Unverified"}[c["status"]]
        explanations.append({"label": label, "text": f"{c['text']} {c['explanation']}"})
    for g in doc.get("gaps", []):
        explanations.append({"label": "Missing", "text": g})
    explanations.append({"label": "Missing", "text": "No verifiable provenance credentials (C2PA / Content Credentials) were checked in this MVP."})
    for x in graph.get("contradictions", []):
        if not x.startswith("Claim contradicted"):
            explanations.append({"label": "Inconsistent", "text": x})

    # Confidence: how much evidence did we actually have?
    conf = 0.9
    reasons = []
    if doc.get("char_count", 0) < 30:
        conf -= 0.4; reasons.append("Little or no text could be extracted from the file.")
    if not ver.get("claims"):
        conf -= 0.15; reasons.append("No verifiable claims were found.")
    elif ver.get("source_coverage", 0) == 0:
        conf -= 0.15; reasons.append("No claim could be matched with an external source.")
    if forensics.get("metadata", {}).get("error") or forensics.get("metadata", {}).get("ela_error"):
        conf -= 0.1; reasons.append("Part of the forensic analysis failed.")
    statuses = {c["status"] for c in ver.get("claims", [])}
    if "supported" in statuses and "contradicted" in statuses:
        reasons.append("Conflicting evidence: some claims are supported while others are contradicted.")
    if intake and not intake.get("integrity_ok", True):
        reasons.append("File integrity check failed.")
    conf = max(0.1, round(conf, 2))
    needs_review = conf < 0.6 or bool(reasons and ("Conflicting" in " ".join(reasons) or "integrity" in " ".join(reasons)))

    recs = ["Verify the issuer independently using contact details from their official website, not from the document.",
            "Do not make payments or share sensitive documents until the issuer is confirmed."]
    if comp["forensic"] >= 30 or comp["metadata"] >= 30:
        recs.append("Request the original file from the issuer and compare it with this copy.")
    if any(c["type"] == "fee_request" for c in ver.get("claims", [])):
        recs.append("A payment request was detected: legitimate offers rarely require fees. Report suspected fraud to cybercrime.gov.in (India) or your local authority.")
    if needs_review:
        recs.append("Send this case to a human reviewer before relying on the result.")

    return {"risk_score": score, "weighted_score": weighted, "category": categorize(score), "components": comp, "weights": WEIGHTS,
            "explanations": explanations, "recommendations": recs, "needs_human_review": needs_review,
            "review_reasons": reasons, "confidence": conf}


def generate_pdf(state: dict, assess: dict) -> str:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    ev_id = state["evidence_id"]
    path = Path(REPORT_DIR) / f"{ev_id}_report.pdf"
    ss = getSampleStyleSheet()
    small = ParagraphStyle("small", parent=ss["BodyText"], fontSize=9, leading=12)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=colors.HexColor("#0b3d6b"))
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm)

    def P(t, st=small):
        t = str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        return Paragraph(t, st)

    story = [Paragraph("ProofChain AI - Investigation Report", ss["Title"]),
             P(f"Evidence ID: {ev_id}   |   File: {state.get('file_name')}   |   Generated: {datetime.utcnow():%Y-%m-%d %H:%M} UTC"),
             P(f"SHA-256: {state.get('intake', {}).get('sha256')}"), Spacer(1, 8)]

    story += [Paragraph("Overall assessment", h2),
              P(f"{assess['category']} - score {assess['risk_score']}/100, weighted formula {assess['weighted_score']} (analysis confidence {int(assess['confidence'] * 100)}%)"),
              P("This is an investigation-support result based on heuristic indicators. High risk does not mean a document is fake, and low risk does not prove it is genuine. Thresholds are prototype values and have not been validated.")]
    rows = [["Component", "Score (0-100)", "Weight"]] + [[k.title(), f"{assess['components'][k]:.0f}", f"{int(WEIGHTS[k] * 100)}%"] for k in WEIGHTS]
    t = Table(rows, hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0b3d6b")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                           ("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 9)]))
    story += [Spacer(1, 6), t]

    if assess["needs_human_review"]:
        story += [Paragraph("Human review recommended", h2)] + [P(f"- {r}") for r in assess["review_reasons"]]

    story += [Paragraph("Findings and reasons", h2)] + [P(f"[{e['label']}] {e['text']}") for e in assess["explanations"]]

    story.append(Paragraph("Claim-by-claim verification", h2))
    for c in state.get("verification", {}).get("claims", []):
        story.append(P(f"({c['status'].upper()}) {c['text']}"))
        for s in c.get("sources", []):
            story.append(P(f"   Source: {s['url']} - {s['note']} (retrieved {s['retrieved_at']})"))

    story += [Paragraph("Recommended next steps", h2)] + [P(f"- {r}") for r in assess["recommendations"]]
    story += [Paragraph("Limitations", h2),
              P("Automated checks cannot confirm authenticity. Missing metadata is treated as unknown. Source checks are limited to DNS/HTTPS reachability and consistency rules. Not legal evidence; use authorized forensic examination where required.")]
    doc.build(story)
    return str(path)


def run(state: dict) -> dict:
    assess = build_assessment(state)
    try:
        pdf = generate_pdf(state, assess)
    except Exception as e:
        pdf = None
        assess["review_reasons"].append(f"Report PDF generation failed: {e}")
    return {"risk": assess, "report_path": pdf}
