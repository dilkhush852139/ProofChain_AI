"""Agent 5 - Evidence Graph Agent.

Builds a node/edge graph (document -> entities -> claims -> sources) and finds
contradictions between pieces of evidence. The contradiction count drives the
evidence-inconsistency score E used by the risk model.
"""
from .document_agent import FREE_MAIL
from .verification_agent import _domain_of

AGENT_NAME = "Evidence Graph Agent"

COLORS = {"document": "#38bdf8", "organization": "#a78bfa", "person": "#34d399", "email": "#fbbf24", "url": "#fbbf24",
          "phone": "#fbbf24", "amount": "#f472b6", "role": "#f472b6", "fee_request": "#f87171", "source": "#94a3b8", "claim": "#64748b"}


def run(state: dict) -> dict:
    ev_id = state["evidence_id"]
    doc = state.get("document", {})
    ent = doc.get("entities", {})
    claims = state.get("verification", {}).get("claims", [])
    intake = state.get("intake", {})

    nodes, edges = [], []

    def add_node(nid, label, ntype):
        if not any(n["id"] == nid for n in nodes):
            nodes.append({"id": nid, "label": label[:40], "type": ntype, "color": COLORS.get(ntype, "#64748b")})

    def add_edge(a, b, rel, status="neutral"):
        edges.append({"source": a, "target": b, "relation": rel, "status": status})

    root = f"doc:{ev_id}"
    add_node(root, ev_id, "document")
    for p in ent.get("people", [])[:2]:
        add_node(f"person:{p}", p, "person"); add_edge(root, f"person:{p}", "addressed to")
    for o in ent.get("organizations", [])[:3]:
        add_node(f"org:{o}", o, "organization"); add_edge(root, f"org:{o}", "mentions")

    for i, c in enumerate(claims):
        status = {"supported": "supported", "contradicted": "contradicted"}.get(c["status"], "neutral")
        cid = f"claim:{i}"
        if c["type"] == "organization" and f"org:{c['value']}" in {n["id"] for n in nodes}:
            # the organization node already exists: attach the claim result to it instead of duplicating
            for e in edges:
                if e["target"] == f"org:{c['value']}":
                    e["status"] = status
            cid = f"org:{c['value']}"
        else:
            add_node(cid, c["value"], c["type"])
            add_edge(root, cid, "claims", status)
        for j, s in enumerate(c.get("sources", [])):
            sid = f"src:{i}:{j}"
            add_node(sid, s["type"].replace("_", " "), "source")
            add_edge(cid, sid, "checked against", status)

    contradictions = []
    emails = [e for e in ent.get("emails", [])]
    corp_domains = {_domain_of(e) for e in emails if _domain_of(e) not in FREE_MAIL}
    url_domains = {_domain_of(u) for u in ent.get("urls", [])}
    if len(corp_domains) > 1:
        contradictions.append(f"Multiple different e-mail domains appear in the same document: {', '.join(sorted(corp_domains))}.")
    if corp_domains and url_domains and not (corp_domains & url_domains):
        contradictions.append(f"E-mail domain(s) {', '.join(sorted(corp_domains))} do not match the website domain(s) {', '.join(sorted(url_domains))}.")
    org_roots = {o.split()[0].lower() for o in ent.get("organizations", []) if o.split()}
    if len(org_roots) > 2:
        contradictions.append(f"Several unrelated organization names appear ({', '.join(ent['organizations'][:4])}).")
    if intake and not intake.get("integrity_ok", True):
        contradictions.append("Stored file hash no longer matches the hash recorded at upload.")
    for c in claims:
        if c["status"] == "contradicted":
            contradictions.append(f"Claim contradicted: {c['claim_text'] if 'claim_text' in c else c['text']}")

    # Claim-level contradictions are already scored in C, so only structural ones raise E.
    structural = [x for x in contradictions if not x.startswith("Claim contradicted")]
    e_score = min(100.0, 35.0 * len(structural))
    return {"graph": {"nodes": nodes, "edges": edges, "contradictions": contradictions, "evidence_score": e_score}}
