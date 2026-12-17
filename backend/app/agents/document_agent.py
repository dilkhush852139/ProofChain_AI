"""Agent 2 - Document Intelligence Agent.

Extracts text from PDFs (native text layer first, OCR fallback for scanned pages)
and images (OCR), then pulls out entities: organizations, people, emails, URLs,
phones, dates, amounts and job titles. Produces claims to be verified and flags
missing / inconsistent information.
"""
import re
from pathlib import Path


AGENT_NAME = "Document Intelligence Agent"

_ocr_cache = {"engine": None, "obj": None, "tried": False}

FREE_MAIL = {
    "gmail.com", "yahoo.com", "yahoo.in", "outlook.com", "hotmail.com", "rediffmail.com",
    "proton.me", "protonmail.com", "icloud.com", "aol.com", "live.com", "mail.com",
}

ORG_SUFFIX = r"(?:Pvt\.?\s*Ltd\.?|Private\s+Limited|Limited|Ltd\.?|Inc\.?|LLC|LLP|Corp\.?|Corporation|Technologies|Technology|Solutions|Systems|Software|Services|University|Institute|College)"
ORG_RE = re.compile(rf"\b((?:[A-Z][\w&.\-]+\s+){{0,4}}{ORG_SUFFIX})", re.M)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
URL_RE = re.compile(r"\b(?:https?://|www\.)[^\s<>\"')]+", re.I)
PHONE_RE = re.compile(r"(?<!\d)(?:\+?91[\s\-]?)?[6-9]\d{4}[\s\-]?\d{5}(?!\d)")
DATE_RE = re.compile(
    r"\b(\d{1,2}[\/\-.]\d{1,2}[\/\-.]\d{2,4}|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?,?\s+\d{4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4})\b",
    re.I,
)
AMOUNT_RE = re.compile(r"(?:₹|Rs\.?|INR|USD|\$)\s?[\d,]+(?:\.\d+)?(?:\s?(?:LPA|lakhs?|per annum|p\.a\.|per month|/month))?", re.I)
TITLE_RE = re.compile(
    r"\b((?:Senior |Junior |Lead |Associate |Principal )?(?:Software|Data|Cloud|DevOps|QA|Test|Full[\s\-]?Stack|Backend|Frontend|ML|AI|Business|Systems?|Security|Product|Project|Process)\s+(?:Engineer|Developer|Analyst|Scientist|Manager|Architect|Associate|Intern|Trainee|Executive))\b",
    re.I,
)
NAME_RE = re.compile(r"\b(?:Dear|Name\s*[:\-]|Candidate\s*[:\-]|Mr\.|Ms\.|Mrs\.)\s*([A-Z][a-z]+(?:\s[A-Z][a-z]+){0,2})")
FEE_RE = re.compile(
    r"(registration fee|security deposit|processing fee|training fee|refundable deposit|kit charges|onboarding fee|"
    r"pay(?:ing)?\s+(?:a\s+|an\s+|the\s+)?(?:refundable\s+)?(?:fee|deposit|amount|charges?)|"
    r"transfer\s+(?:the\s+)?(?:amount|fee|money))",
    re.I,
)
URGENCY_RE = re.compile(r"(within\s+\d+\s*(?:hours?|hrs)|immediately|last chance|urgent(?:ly)?|limited slots?)", re.I)


def _get_ocr():
    """Try PaddleOCR, then pytesseract. Both optional."""
    if _ocr_cache["tried"]:
        return _ocr_cache["engine"], _ocr_cache["obj"]
    _ocr_cache["tried"] = True
    try:
        from paddleocr import PaddleOCR  # type: ignore

        _ocr_cache.update(engine="paddleocr", obj=PaddleOCR(use_angle_cls=True, lang="en", show_log=False))
        return _ocr_cache["engine"], _ocr_cache["obj"]
    except Exception:
        pass
    try:
        import pytesseract  # type: ignore

        pytesseract.get_tesseract_version()
        _ocr_cache.update(engine="pytesseract", obj=pytesseract)
        return _ocr_cache["engine"], _ocr_cache["obj"]
    except Exception:
        pass
    return None, None


def ocr_image_bytes(png_or_jpg_bytes: bytes) -> tuple[str, str | None]:
    engine, obj = _get_ocr()
    if engine is None:
        return "", None
    import io

    from PIL import Image

    img = Image.open(io.BytesIO(png_or_jpg_bytes)).convert("RGB")
    if engine == "paddleocr":
        import numpy as np

        result = obj.ocr(np.array(img), cls=True)
        lines = []
        for page in result or []:
            for item in page or []:
                lines.append(item[1][0])
        return "\n".join(lines), engine
    return obj.image_to_string(img), engine


def extract_text(path: str, ext: str) -> tuple[str, dict]:
    info = {"engine": None, "pages": 0, "ocr_used": False, "warnings": []}
    text = ""
    if ext == ".pdf":
        import pymupdf as fitz  # PyMuPDF

        doc = fitz.open(path)
        info["pages"] = doc.page_count
        parts = []
        for page in doc:
            t = page.get_text("text").strip()
            if len(t) < 30:  # probably scanned: rasterize and OCR
                pix = page.get_pixmap(dpi=200)
                ocr_text, engine = ocr_image_bytes(pix.tobytes("png"))
                if engine:
                    info["ocr_used"], info["engine"] = True, engine
                    t = ocr_text
                else:
                    info["warnings"].append(f"Page {page.number + 1} has no text layer and no OCR engine is installed.")
            else:
                info["engine"] = info["engine"] or "pdf-text-layer"
            parts.append(t)
        text = "\n\n".join(parts)
    else:
        data = Path(path).read_bytes()
        text, engine = ocr_image_bytes(data)
        info["pages"] = 1
        if engine:
            info["engine"], info["ocr_used"] = engine, True
        else:
            info["warnings"].append("No OCR engine installed (install paddleocr or pytesseract). Image text could not be extracted.")
    return text, info


def _uniq(items):
    seen, out = set(), []
    for i in items:
        k = i.strip().lower()
        if k and k not in seen:
            seen.add(k)
            out.append(i.strip())
    return out


_SUFFIX_WORDS = {"pvt", "ltd", "private", "limited", "inc", "llc", "llp", "corp", "corporation", "technologies", "technology",
                 "solutions", "systems", "software", "services", "university", "institute", "college"}
_ROLE_WORDS = {"engineer", "developer", "analyst", "manager", "architect", "intern", "trainee", "executive", "scientist"}


def _plausible_org(o: str) -> bool:
    """Reject bare suffix words and role phrases such as 'Software' from 'Software Engineer'."""
    words = [w.strip(".,").lower() for w in o.split()]
    if not words or all(w in _SUFFIX_WORDS for w in words):
        return False
    if len(words) == 2 and words[0] in _SUFFIX_WORDS and words[1] in _ROLE_WORDS:
        return False
    return True


def extract_entities(text: str) -> dict:
    emails = _uniq(EMAIL_RE.findall(text))
    urls = _uniq([u.rstrip(".,;") for u in URL_RE.findall(text)])
    orgs = _uniq([re.sub(r"\s+", " ", o).strip() for o in ORG_RE.findall(text)])
    orgs = [o for o in orgs if _plausible_org(o)]
    return {
        "organizations": orgs[:6],
        "people": _uniq(NAME_RE.findall(text))[:4],
        "emails": emails[:8],
        "urls": urls[:8],
        "phones": _uniq(PHONE_RE.findall(text))[:5],
        "dates": _uniq(DATE_RE.findall(text))[:10],
        "amounts": _uniq(AMOUNT_RE.findall(text))[:6],
        "job_titles": _uniq(TITLE_RE.findall(text))[:4],
        "fee_requests": _uniq([m if isinstance(m, str) else m[0] for m in FEE_RE.findall(text)])[:5],
        "urgency_phrases": _uniq(URGENCY_RE.findall(text))[:4],
    }


def build_claims(ent: dict) -> list[dict]:
    claims = []
    for o in ent["organizations"][:2]:
        claims.append({"type": "organization", "value": o, "text": f"The document was issued by or refers to the organization '{o}'."})
    for e in ent["emails"][:3]:
        claims.append({"type": "email", "value": e, "text": f"The contact email '{e}' belongs to the issuing organization."})
    for u in ent["urls"][:2]:
        claims.append({"type": "url", "value": u, "text": f"The website '{u}' is an official source of the issuing organization."})
    for p in ent["phones"][:1]:
        claims.append({"type": "phone", "value": p, "text": f"The phone number '{p}' is an authorized contact."})
    for a in ent["amounts"][:2]:
        claims.append({"type": "amount", "value": a, "text": f"The amount '{a}' stated in the document is accurate."})
    for t in ent["job_titles"][:1]:
        claims.append({"type": "role", "value": t, "text": f"The role '{t}' is genuinely being offered."})
    for f in ent["fee_requests"][:2]:
        claims.append({"type": "fee_request", "value": f, "text": f"The document asks the recipient to make a payment ('{f}')."})
    return claims


def find_gaps(text: str, ent: dict) -> list[str]:
    gaps = []
    if len(text.strip()) < 30:
        gaps.append("Very little text could be extracted; analysis confidence is low.")
        return gaps
    if not ent["organizations"]:
        gaps.append("No issuing organization could be identified.")
    if not ent["dates"]:
        gaps.append("No dates found in the document.")
    if not ent["emails"] and not ent["phones"] and not ent["urls"]:
        gaps.append("No verifiable contact details (email, phone or website).")
    if not ent["people"]:
        gaps.append("No recipient name detected.")
    return gaps


def run(state: dict) -> dict:
    text, info = extract_text(state["file_path"], state["ext"])
    entities = extract_entities(text)
    return {
        "document": {
            "text": text,
            "char_count": len(text),
            "extraction": info,
            "entities": entities,
            "claims": build_claims(entities),
            "gaps": find_gaps(text, entities),
        }
    }
