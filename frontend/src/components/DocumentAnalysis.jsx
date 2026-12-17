import { useEffect, useState } from "react";
import { api } from "../services/api";

const ENTITY_LABELS = {
  organizations: "Organizations", people: "People", emails: "Emails", urls: "Websites", phones: "Phones",
  dates: "Dates", amounts: "Amounts", job_titles: "Job titles", fee_requests: "Payment requests", urgency_phrases: "Urgency language",
};

export default function DocumentAnalysis({ evidence }) {
  const [a, setA] = useState(null);
  useEffect(() => { api.analysis(evidence.evidence_id).then(setA); }, [evidence.evidence_id]);
  if (!a) return <p className="text-slate-400">Loading…</p>;
  const ent = a.extraction?.entities || {};
  const fx = a.forensics;

  return (
    <div className="grid gap-5 lg:grid-cols-2">
      <div className="card lg:col-span-2">
        <h3 className="mb-2 font-semibold">File integrity</h3>
        <div className="grid gap-2 text-sm sm:grid-cols-2">
          <div><span className="text-slate-400">Evidence ID:</span> {a.evidence_id}</div>
          <div><span className="text-slate-400">File:</span> {a.file_name} ({Math.round(a.file_size / 1024)} KB)</div>
          <div className="break-all sm:col-span-2"><span className="text-slate-400">SHA-256:</span> <code className="text-brand-soft">{a.sha256}</code></div>
        </div>
        <p className="mt-2 text-xs text-slate-500">The hash fingerprints the bytes we received. It does not prove the document was genuine before upload.</p>
      </div>

      <div className="card">
        <h3 className="mb-3 font-semibold">Extracted information</h3>
        <p className="mb-3 text-xs text-slate-400">Engine: {a.extraction?.extraction?.engine || "none"} · pages: {a.extraction?.extraction?.pages}</p>
        {(a.extraction?.extraction?.warnings || []).map((w, i) => <p key={i} className="mb-2 text-sm text-amber-300">⚠ {w}</p>)}
        <dl className="space-y-2 text-sm">
          {Object.entries(ENTITY_LABELS).map(([k, label]) => ent[k]?.length ? (
            <div key={k} className="flex gap-3"><dt className="w-32 shrink-0 text-slate-400">{label}</dt><dd className={k === "fee_requests" ? "text-red-300" : ""}>{ent[k].join(" · ")}</dd></div>
          ) : null)}
        </dl>
        {(a.extraction?.gaps || []).length > 0 && (
          <div className="mt-4 rounded-lg bg-slate-500/15 p-3 text-sm"><div className="mb-1 font-medium">Missing information</div>
            <ul className="list-disc pl-5 text-slate-300">{a.extraction.gaps.map((g, i) => <li key={i}>{g}</li>)}</ul></div>
        )}
      </div>

      <div className="card">
        <h3 className="mb-3 font-semibold">Forensic indicators</h3>
        {!fx || fx.findings.length === 0 ? <p className="text-sm text-emerald-300">No suspicious forensic indicators found by the implemented checks.</p> : (
          <ul className="space-y-3">
            {fx.findings.map((f, i) => (
              <li key={i} className="text-sm">
                <div className="flex items-center gap-2"><span className="font-medium">{f.indicator}</span>
                  <span className={`chip ${f.severity >= 30 ? "bg-red-500/15 text-red-300" : f.severity >= 15 ? "bg-amber-400/15 text-amber-300" : "bg-slate-500/25 text-slate-300"}`}>severity {f.severity}</span></div>
                <p className="text-slate-400">{f.detail}</p>
              </li>
            ))}
          </ul>
        )}
        <details className="mt-4 text-sm"><summary className="cursor-pointer text-slate-400">Raw metadata</summary>
          <pre className="mt-2 max-h-60 overflow-auto rounded bg-ink-950 p-3 text-xs">{JSON.stringify(fx?.metadata, null, 2)}</pre></details>
      </div>

      <div className="card lg:col-span-2">
        <h3 className="mb-2 font-semibold">Extracted text</h3>
        <pre className="max-h-72 overflow-auto whitespace-pre-wrap rounded bg-ink-950 p-3 text-xs text-slate-300">{a.text || "(no text extracted)"}</pre>
      </div>
    </div>
  );
}
