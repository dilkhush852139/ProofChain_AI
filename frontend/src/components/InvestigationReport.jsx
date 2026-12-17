import { useEffect, useState } from "react";
import { LABEL_STYLE, ScoreRing, riskStyle } from "./ui.jsx";
import { api, downloadReport } from "../services/api";

const COMPONENT_NAMES = {
  forensic: ["Document forensics", "30%"],
  claims: ["Claim verification", "30%"],
  metadata: ["Metadata & provenance", "20%"],
  consistency: ["Evidence consistency", "20%"],
};

export default function InvestigationReport({ evidenceId, onReview }) {
  const [r, setR] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api.risk(evidenceId).then(setR).catch((e) => setError(e.message)); }, [evidenceId]);
  if (error) return <p className="text-red-300">{error}</p>;
  if (!r) return <p className="text-slate-400">Loading…</p>;
  const s = riskStyle(r.category);

  return (
    <div className="space-y-5">
      <div className="card flex flex-wrap items-center gap-6">
        <ScoreRing score={r.risk_score} category={r.category} />
        <div className="min-w-[200px] flex-1">
          <div className={`text-xl font-semibold ${s.text}`}>{r.category}</div>
          <p className="mt-1 text-sm text-slate-400">Analysis confidence: {Math.round(r.confidence * 100)}%</p>
          <p className="mt-2 text-xs text-slate-500">{r.disclaimer}</p>
        </div>
        <div className="flex flex-col gap-2">
          <button className="btn" onClick={() => downloadReport(evidenceId)}>Download PDF report</button>
          {r.needs_human_review && <button className="btn-ghost" onClick={onReview}>Send to human review</button>}
        </div>
      </div>

      {r.needs_human_review && (
        <div className="card border-orange-500/40 bg-orange-500/10">
          <div className="font-semibold text-orange-300">Human review recommended</div>
          <ul className="mt-2 list-disc pl-5 text-sm text-slate-300">{r.review_reasons.map((x, i) => <li key={i}>{x}</li>)}</ul>
        </div>
      )}

      <div className="card">
        <h3 className="mb-3 font-semibold">How the score was built</h3>
        <p className="mb-3 text-xs text-slate-400">R = 0.30·Forensics + 0.30·Claims + 0.20·Metadata + 0.20·Consistency, then transparent override rules for strong single indicators.</p>
        <div className="space-y-3">
          {Object.entries(r.components).map(([k, v]) => (
            <div key={k}>
              <div className="mb-1 flex justify-between text-sm"><span>{COMPONENT_NAMES[k][0]} <span className="text-slate-500">({COMPONENT_NAMES[k][1]})</span></span><span>{Math.round(v)}</span></div>
              <div className="h-2 rounded bg-white/10"><div className="h-2 rounded bg-brand" style={{ width: `${Math.min(v, 100)}%` }} /></div>
            </div>
          ))}
        </div>
      </div>

      <div className="card">
        <h3 className="mb-3 font-semibold">Why — findings and reasons</h3>
        <ul className="space-y-2">
          {r.explanations.map((e, i) => (
            <li key={i} className="flex items-start gap-3 text-sm">
              <span className={`chip mt-0.5 shrink-0 ${LABEL_STYLE[e.label] || "bg-slate-500/20 text-slate-300"}`}>{e.label}</span>
              <span className="text-slate-300">{e.text}</span>
            </li>
          ))}
        </ul>
      </div>

      <div className="card">
        <h3 className="mb-3 font-semibold">Recommended next steps</h3>
        <ol className="list-decimal space-y-1 pl-5 text-sm text-slate-300">{r.recommendations.map((x, i) => <li key={i}>{x}</li>)}</ol>
      </div>
    </div>
  );
}
