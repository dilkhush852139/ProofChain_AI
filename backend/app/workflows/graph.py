"""LangGraph workflow:

    intake -> [document || forensics] -> verification -> graph -> report

Document Intelligence and Digital Forensics run in parallel after intake. If the
`langgraph` package is unavailable the same agents run sequentially, so the
pipeline still works.
"""
import operator
import time
from datetime import datetime
from typing import Annotated, Any, TypedDict

from ..agents import document_agent, forensics_agent, graph_agent, intake_agent, report_agent, verification_agent
from ..config import AGENT_VERSION


class InvestigationState(TypedDict, total=False):
    evidence_id: str
    file_path: str
    file_name: str
    ext: str
    expected_hash: str
    intake: dict
    document: dict
    forensics: dict
    verification: dict
    graph: dict
    risk: dict
    report_path: str | None
    trace: Annotated[list, operator.add]


def _wrap(module):
    def node(state: dict) -> dict:
        start = time.time()
        try:
            out = module.run(state)
            status, err = "completed", None
        except Exception as e:  # an agent failure must not crash the investigation
            out, status, err = {}, "failed", str(e)
        out["trace"] = [{
            "agent": module.AGENT_NAME, "version": AGENT_VERSION, "status": status, "error": err,
            "seconds": round(time.time() - start, 2), "at": datetime.utcnow().isoformat() + "Z",
        }]
        return out
    return node


NODES = [
    ("intake", intake_agent),
    ("document", document_agent),
    ("forensics", forensics_agent),
    ("verification", verification_agent),
    ("graph", graph_agent),
    ("report", report_agent),
]


def build_langgraph():
    from langgraph.graph import END, START, StateGraph

    g = StateGraph(InvestigationState)
    for name, mod in NODES:
        g.add_node(name, _wrap(mod))
    g.add_edge(START, "intake")
    g.add_edge("intake", "document")      # fan-out: runs in parallel
    g.add_edge("intake", "forensics")
    g.add_edge(["document", "forensics"], "verification")  # join
    g.add_edge("verification", "graph")
    g.add_edge("graph", "report")
    g.add_edge("report", END)
    return g.compile()


def _run_sequential(state: dict) -> dict:
    state = dict(state)
    state.setdefault("trace", [])
    for _, mod in NODES:
        out = _wrap(mod)(state)
        state["trace"] = state["trace"] + out.pop("trace")
        state.update(out)
    return state


def run_investigation(initial: dict[str, Any]) -> dict:
    initial = {**initial, "trace": []}
    try:
        graph = build_langgraph()
    except Exception:
        return _run_sequential(initial)
    return graph.invoke(initial)
