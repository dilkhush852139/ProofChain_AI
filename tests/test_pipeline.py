"""End-to-end smoke test: builds a suspicious job-offer PDF and runs the full API flow.
Run from the backend folder:  python ../tests/test_pipeline.py
"""
import os, sys, tempfile, time
from pathlib import Path

tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{tmp}/test.db"
os.environ["STORAGE_DIR"] = f"{tmp}/storage"
os.environ["ENABLE_WEB_CHECKS"] = "false"  # keep the test offline and deterministic
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from fastapi.testclient import TestClient
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.main import app

def make_pdf(path, genuine=False):
    c = canvas.Canvas(path, pagesize=A4)
    c.setTitle("Offer"); c.setAuthor("HR")
    lines = (["ABC Tech Pvt. Ltd.", "Offer Letter - 12/01/2026", "Dear Rahul Sharma,",
              "We are pleased to offer you the position of Software Engineer.", "Annual salary: Rs. 8,00,000 per annum.",
              "Contact: hr@abctech.com  Website: www.abctech.com"] if genuine else
             ["ABC Tech Pvt. Ltd.", "OFFER LETTER", "Date: 15 Jan 2026", "Dear Rahul Sharma,",
              "Congratulations! You are selected as Software Engineer at ABC Tech Pvt. Ltd.",
              "Salary: Rs. 18,00,000 per annum", "Pay a refundable security deposit of Rs. 5,000 within 24 hours.",
              "Contact: abc.hr.recruitment@gmail.com  Phone: 9876543210"])
    y = 780
    for l in lines:
        c.drawString(60, y, l); y -= 22
    c.save()

client = TestClient(app)
r = client.post("/api/auth/register", json={"name": "Test", "email": "t@example.com", "password": "secret1"})
assert r.status_code == 200, r.text
H = {"Authorization": f"Bearer {r.json()['token']}"}
assert client.post("/api/auth/login", json={"email": "t@example.com", "password": "bad"}).status_code == 401
assert client.get("/api/cases").status_code == 401

case = client.post("/api/cases", json={"title": "Offer check"}, headers=H).json()
results = {}
for name, genuine in (("suspicious", False), ("clean", True)):
    p = f"{tmp}/{name}.pdf"; make_pdf(p, genuine)
    with open(p, "rb") as f:
        up = client.post("/api/evidence/upload", data={"case_id": case["case_id"]}, files={"file": (f"{name}.pdf", f, "application/pdf")}, headers=H)
    assert up.status_code == 200, up.text
    eid = up.json()["evidence_id"]
    for _ in range(60):  # background task runs in TestClient before returning, but poll anyway
        st = client.get(f"/api/evidence/{eid}", headers=H).json()["status"]
        if st in ("analyzed", "failed"): break
        time.sleep(0.5)
    assert st == "analyzed", st
    risk = client.get(f"/api/risk/{eid}", headers=H).json()
    claims = client.get(f"/api/claims/{eid}", headers=H).json()
    graph = client.get(f"/api/graph/{eid}", headers=H).json()
    rep = client.get(f"/api/reports/{eid}", headers=H)
    cust = client.get(f"/api/evidence/{eid}/custody", headers=H).json()
    assert rep.status_code == 200 and rep.content[:4] == b"%PDF"
    assert len(cust["agent_runs"]) == 6 and all(a["status"] == "completed" for a in cust["agent_runs"]), cust["agent_runs"]
    assert len(graph["nodes"]) > 2
    results[name] = (risk, claims)
    print(f"\n== {name}: {eid} score={risk['risk_score']} ({risk['category']}) conf={risk['confidence']} review={risk['needs_human_review']}")
    print("   components:", risk["components"])
    for c in claims: print(f"   [{c['status']:<12}] {c['type']}: {c['text'][:80]}")

# --- image path: a JPEG and a lossless PNG must analyse without errors ---
from PIL import Image
Image.new("RGB", (400, 200), "white").save(f"{tmp}/shot.png")
Image.effect_noise((400, 200), 40).convert("RGB").save(f"{tmp}/photo.jpg", quality=85)
for fn, mime in (("shot.png", "image/png"), ("photo.jpg", "image/jpeg")):
    with open(f"{tmp}/{fn}", "rb") as f:
        up = client.post("/api/evidence/upload", data={"case_id": case["case_id"]}, files={"file": (fn, f, mime)}, headers=H)
    assert up.status_code == 200, up.text
    eid = up.json()["evidence_id"]
    assert client.get(f"/api/evidence/{eid}", headers=H).json()["status"] == "analyzed", fn
    assert client.get(f"/api/reports/{eid}", headers=H).content[:4] == b"%PDF"
    print(f"== image {fn}: analysed, report ok")
bad = client.post("/api/evidence/upload", data={"case_id": case["case_id"]}, files={"file": ("x.exe", b"MZ", "application/octet-stream")}, headers=H)
assert bad.status_code == 400, "unsupported types must be rejected"

assert results["suspicious"][0]["risk_score"] > results["clean"][0]["risk_score"], "suspicious doc must score higher"
assert any(c["type"] == "fee_request" and c["status"] == "contradicted" for c in results["suspicious"][1])
print("\nALL CHECKS PASSED")
