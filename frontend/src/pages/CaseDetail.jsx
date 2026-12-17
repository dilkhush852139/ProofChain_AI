import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import ClaimVerification from "../components/ClaimVerification.jsx";
import CustodyPanel from "../components/CustodyPanel.jsx";
import DocumentAnalysis from "../components/DocumentAnalysis.jsx";
import EvidenceGraph from "../components/EvidenceGraph.jsx";
import HumanReview from "../components/HumanReview.jsx";
import InvestigationReport from "../components/InvestigationReport.jsx";
import UploadEvidence from "../components/UploadEvidence.jsx";
import { StatusChip } from "../components/ui.jsx";
import { api } from "../services/api";

const TABS = [
  ["report", "Report"],
  ["document", "Document analysis"],
  ["claims", "Claims"],
  ["graph", "Evidence graph"],
  ["custody", "Chain of custody"],
  ["review", "Human review"],
];

export default function CaseDetail() {
  const { caseId } = useParams();
  const [c, setC] = useState(null);
  const [selected, setSelected] = useState(null);
  const [tab, setTab] = useState("report");
  const [error, setError] = useState("");

  const load = () => api.case(caseId).then((d) => {
    setC(d);
    setSelected((cur) => cur && d.evidence.some((e) => e.evidence_id === cur) ? cur : d.evidence[0]?.evidence_id || null);
  }).catch((e) => setError(e.message));

  useEffect(() => { load(); }, [caseId]);

  // poll while any file is still being analysed
  const busy = c?.evidence.some((e) => e.status === "analyzing" || e.status === "uploaded");
  useEffect(() => {
    if (!busy) return;
    const t = setInterval(load, 2000);
    return () => clearInterval(t);
  }, [busy, caseId]);

  if (error) return <p className="text-red-300">{error}</p>;
  if (!c) return <p className="text-slate-400">Loading…</p>;
  const ev = c.evidence.find((e) => e.evidence_id === selected);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-semibold">{c.title}</h1>
          <p className="text-sm text-slate-400 capitalize">{c.domain} investigation · case #{c.case_id}</p>
        </div>
        <StatusChip status={c.status} />
      </div>

      <UploadEvidence caseId={c.case_id} onUploaded={(e) => { setSelected(e.evidence_id); setTab("report"); load(); }} />

      {c.evidence.length > 0 && (
        <>
          <div className="flex flex-wrap gap-2">
            {c.evidence.map((e) => (
              <button key={e.evidence_id} onClick={() => setSelected(e.evidence_id)}
                className={`rounded-lg border px-3 py-2 text-left text-sm ${e.evidence_id === selected ? "border-brand bg-brand/10" : "border-white/10 hover:bg-white/5"}`}>
                <div className="font-medium">{e.file_name}</div>
                <div className="flex items-center gap-2 text-xs text-slate-400">{e.evidence_id} <StatusChip status={e.status} /></div>
              </button>
            ))}
          </div>

          <div className="flex gap-1 overflow-x-auto border-b border-white/10">
            {TABS.map(([k, label]) => (
              <button key={k} onClick={() => setTab(k)}
                className={`whitespace-nowrap border-b-2 px-4 py-2 text-sm ${tab === k ? "border-brand text-brand-soft" : "border-transparent text-slate-400 hover:text-slate-200"}`}>
                {label}
              </button>
            ))}
          </div>

          {ev && ev.status === "analyzing" && <div className="card text-sky-300">Agents are investigating this file… results appear automatically.</div>}
          {ev && ev.status === "failed" && <div className="card text-red-300">Analysis failed. Check the chain of custody tab and the backend log.</div>}
          {ev && ev.status === "analyzed" && (
            <div key={ev.evidence_id}>
              {tab === "report" && <InvestigationReport evidenceId={ev.evidence_id} onReview={() => setTab("review")} />}
              {tab === "document" && <DocumentAnalysis evidence={ev} />}
              {tab === "claims" && <ClaimVerification evidenceId={ev.evidence_id} />}
              {tab === "graph" && <EvidenceGraph evidenceId={ev.evidence_id} />}
              {tab === "custody" && <CustodyPanel evidenceId={ev.evidence_id} />}
              {tab === "review" && <HumanReview evidenceId={ev.evidence_id} onSaved={load} />}
            </div>
          )}
        </>
      )}
    </div>
  );
}
