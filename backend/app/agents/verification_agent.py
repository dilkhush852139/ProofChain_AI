"""Agent 4 - Claim Verification Agent.

Every claim gets a status of supported / unverified / contradicted and a list of
sources with retrieval timestamps. The agent NEVER invents a source: where no
evidence is available the claim stays 'unverified'.

Checks (no LLM required):
 - e-mail domain vs organization name, free-mail provider detection
 - DNS resolution and HTTPS reachability of claimed domains (can be disabled)
 - payment requests in recruitment documents (a well-known scam indicator)
 - amounts, phones and roles cannot be confirmed automatically -> unverified
"""
import re
import socket
from datetime import datetime
from urllib.parse import urlparse

from ..config import ENABLE_WEB_CHECKS
from .document_agent import FREE_MAIL

AGENT_NAME = "Claim Verification Agent"


def _domain_of(value: str) -> str:
    v = value.strip()
    if "@" in v:
        return v.split("@")[-1].lower()
    if not v.startswith("http"):
        v = "http://" + v
    return (urlparse(v).hostname or "").lower().removeprefix("www.")


def _org_tokens(org: str) -> list[str]:
    stop = {"pvt", "ltd", "private", "limited", "inc", "llc", "llp", "corp", "corporation", "technologies", "technology", "solutions", "systems", "software", "services", "the", "and", "india"}
    return [t for t in re.findall(r"[a-z0-9]+", org.lower()) if t not in stop and len(t) > 2]


def _dns_ok(domain: str) -> bool:
    try:
        socket.setdefaulttimeout(4)
        socket.gethostbyname(domain)
        return True
    except Exception:
        return False


def _https_status(domain: str):
    try:
        import requests

        r = requests.head(f"https://{domain}", timeout=5, allow_redirects=True)
        return r.status_code, r.url
    except Exception:
        return None, None


def _source(url, stype, note):
    return {"url": url, "type": stype, "note": note, "retrieved_at": datetime.utcnow().isoformat() + "Z"}


def verify_claim(claim: dict, orgs: list[str]) -> dict:
    ctype, value = claim["type"], claim["value"]
    out = {**claim, "status": "unverified", "explanation": "", "confidence": 0.3, "sources": []}

    if ctype in ("email", "url"):
        domain = _domain_of(value)
        tokens = [t for o in orgs for t in _org_tokens(o)]
        matches_org = any(t in domain.replace("-", "").replace(".", "") for t in tokens)
        if ctype == "email" and domain in FREE_MAIL:
            if orgs:
                out.update(status="contradicted", confidence=0.7,
                           explanation=f"Contact uses free-mail provider '{domain}' although the document claims to come from '{orgs[0]}'. Established organizations normally use their own domain.")
            else:
                out["explanation"] = f"Free-mail address ({domain}); no organization to compare against."
            return out
        if domain and ENABLE_WEB_CHECKS:
            if not _dns_ok(domain):
                out.update(status="contradicted" if ctype == "url" else "unverified", confidence=0.6,
                           explanation=f"Domain '{domain}' did not resolve in DNS at check time.")
                out["sources"].append(_source(f"dns://{domain}", "dns_lookup", "No DNS record found"))
                return out
            code, final = _https_status(domain)
            out["sources"].append(_source(final or f"https://{domain}", "domain_check", f"HTTPS status: {code}" if code else "Domain resolves; HTTPS request failed"))
        if matches_org:
            out.update(status="supported", confidence=0.65,
                       explanation=f"Domain '{domain}' contains the organization name. This shows consistency, not authorization: confirm on the official website.")
        else:
            out["explanation"] = f"Domain '{domain}' could not be tied to the stated organization automatically. Verify on the organization's official website."
        return out

    if ctype == "fee_request":
        out.update(status="contradicted", confidence=0.75,
                   explanation="Genuine employers and institutions do not normally require candidates to pay fees or deposits to receive an offer. Treat as a strong scam indicator and verify independently.")
        return out

    if ctype == "organization":
        out["explanation"] = "Organization name extracted. Automatic registry lookup is not configured; check the company on its official site or a government registry (e.g. MCA)."
        return out

    out["explanation"] = {
        "amount": "Amount cannot be confirmed from public sources; confirm directly with the issuer.",
        "phone": "Phone number cannot be matched to an official directory automatically.",
        "role": "Role listing could not be matched to an official careers page automatically.",
    }.get(ctype, "No reliable source available to confirm this claim.")
    return out


def run(state: dict) -> dict:
    doc = state.get("document", {})
    orgs = doc.get("entities", {}).get("organizations", [])
    verified = [verify_claim(c, orgs) for c in doc.get("claims", [])]
    n = len(verified)
    if n:
        contra = sum(1 for c in verified if c["status"] == "contradicted")
        unver = sum(1 for c in verified if c["status"] == "unverified")
        c_score = min(100.0, (contra * 100 + unver * 35) / n)
    else:
        c_score = 40.0  # nothing to check -> uncertainty, not safety
    with_sources = sum(1 for c in verified if c["sources"])
    return {"verification": {"claims": verified, "claim_score": round(c_score, 1), "source_coverage": round(with_sources / n, 2) if n else 0.0}}
