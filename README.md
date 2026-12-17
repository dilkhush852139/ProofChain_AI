# ProofChain AI

**Trust every document. Verify every claim. Preserve every proof.**

An explainable multi-agent platform that investigates digital evidence (PDFs, JPG/PNG screenshots).
Six agents, orchestrated with LangGraph, fingerprint the file, extract its text and claims, look for
forensic and metadata indicators, check claims, build an evidence graph and produce an explainable
risk score plus a downloadable PDF report.

> **Investigation support only.** ProofChain AI reports indicators and uncertainty. It cannot prove a
> document is genuine or fake, and it is not a substitute for an authorized forensic examination.

---

## What is implemented (and what is not)

| Blueprint item | Status in this MVP |
|---|---|
| Auth (register/login, JWT, roles) | ✅ PBKDF2-hashed passwords, JWT. First registered user becomes `admin` |
| Upload + SHA-256 + evidence ID | ✅ Hash stored at upload and **re-verified inside the workflow** (chain of custody) |
| OCR | ✅ PDF text layer always. Scanned PDFs / images need **Tesseract or PaddleOCR** (optional, auto-detected) |
| Metadata + forensics | ✅ PDF: producer/editor tool, modified-after-created, incremental updates, fonts, JS/embedded files. JPEG: EXIF + error-level analysis. PNG: metadata only |
| Claim verification | ⚠️ Rule-based: e-mail domain vs organization, free-mail detection, DNS/HTTPS reachability, payment-request detection. **No company-registry or LLM lookup yet** — other claims stay `unverified` |
| Evidence graph | ✅ Nodes/edges + contradiction detection, rendered as SVG |
| Explainable risk score | ✅ `R = 0.30F + 0.30C + 0.20M + 0.20E` plus transparent override rules, shown in the UI and PDF |
| Human-in-the-loop | ✅ Low confidence / conflicts flag a case; reviewer comments + decision stored |
| LangGraph, 6 agents, parallel document ‖ forensics | ✅ Falls back to sequential if LangGraph is unavailable |
| PDF report | ✅ ReportLab, with report hash stored |
| Audit log | ✅ Every upload, analysis, download and review |
| C2PA | ❌ Not implemented (reported as "Missing" in every result) |
| Celery + Redis, MinIO, pgvector search | ❌ MVP uses FastAPI `BackgroundTasks` and local disk. Schema enables the `vector` extension for later |
| LLM reasoning | ❌ Deliberately none: every finding comes from a deterministic, inspectable rule |

**The image forensics are heuristics.** The thresholds are prototype values tuned on a few synthetic images.
Per the blueprint's own evaluation plan, calibrate them on a labelled dataset (original vs modified PDFs,
genuine vs edited screenshots) and **do not quote accuracy figures until you have measured them.**

---

## Run it on Windows (no Docker, 5 minutes)

Install: **Python 3.11+**, **Node.js 20+**. (Optional OCR: [Tesseract for Windows](https://github.com/UB-Mannheim/tesseract/wiki) + `pip install pytesseract`.)

**Terminal 1 — backend**
```powershell
cd ProofChain-AI\backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Uses SQLite by default, so no database setup is needed. API docs: http://localhost:8000/docs

**Terminal 2 — frontend**
```powershell
cd ProofChain-AI\frontend
npm install
npm run dev
```
Open http://localhost:5173, register, create an investigation, drop in a PDF.

Try the bundled samples in `tests\samples\` — `suspicious_offer_letter.pdf` vs `genuine_style_offer_letter.pdf`.

## Run with Docker (PostgreSQL + pgvector)
```powershell
copy .env.example .env      # then edit SECRET_KEY and POSTGRES_PASSWORD
docker compose up --build
```
App: http://localhost:8080 · API: http://localhost:8000/docs

## Tests
```powershell
cd backend
python ..\tests\test_pipeline.py
```
Builds a suspicious and a clean offer letter, runs the full API flow, and checks that all six agents
complete, the report PDF is produced and the suspicious letter scores higher.

---

## Project layout
```
backend/app/
  agents/        intake · document · forensics · verification · graph · report
  workflows/graph.py   LangGraph: intake → (document ‖ forensics) → verification → graph → report
  main.py        REST API        services.py   runs the workflow + persists results
  models.py      12 tables       auth.py       JWT + password hashing
frontend/src/    pages (Login, Dashboard, NewInvestigation, CaseDetail) + components (report, claims, graph, custody, review)
backend/schema.sql   PostgreSQL schema      docker-compose.yml   db + backend + frontend
```

## API (all except auth require `Authorization: Bearer <token>`)
`POST /api/auth/register` · `POST /api/auth/login` · `POST /api/cases` · `GET /api/cases` ·
`POST /api/evidence/upload` · `GET /api/evidence/{id}` · `POST /api/evidence/{id}/analyze` ·
`GET /api/evidence/{id}/custody` · `GET /api/analysis/{id}` · `GET /api/claims/{id}` ·
`GET /api/graph/{id}` · `GET /api/risk/{id}` · `GET /api/reports/{id}` · `POST|GET /api/review/{id}`

## Privacy notes
- Files are stored under server-generated names; uploaded filenames are never used as paths.
- Set `ENABLE_WEB_CHECKS=false` for offline mode: the only outbound traffic is the DNS/HTTPS claim checks, and no document content is sent anywhere.
- Before production: set a strong `SECRET_KEY`, serve over HTTPS, add rate limiting, and add encryption at rest for `storage/`.

## Suggested next steps
1. Build the labelled evaluation set and run the ablation study (OCR → +forensics → +claims → full workflow).
2. Add a company-registry / official-site lookup to the verification agent.
3. C2PA validation (`c2pa-python`) and a text-region noise analysis for edited PNG screenshots.
4. Move analysis to Celery + Redis and files to MinIO when concurrency matters.
