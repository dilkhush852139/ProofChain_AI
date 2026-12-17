import { useEffect, useState } from "react";
import { api } from "../services/api";

export default function CustodyPanel({ evidenceId }) {
  const [c, setC] = useState(null);
  useEffect(() => { api.custody(evidenceId).then(setC); }, [evidenceId]);
  if (!c) return <p className="text-slate-400">Loading…</p>;
  return (
    <div className="grid gap-5 lg:grid-cols-2">
      <div className="card lg:col-span-2">
        <div className="text-sm text-slate-400">Original SHA-256 (recorded at upload)</div>
        <code className="break-all text-brand-soft">{c.original_sha256}</code>
      </div>
      <div className="card">
        <h3 className="mb-3 font-semibold">Agent runs</h3>
        <ul className="space-y-2 text-sm">
          {c.agent_runs.map((a, i) => (
            <li key={i} className="flex justify-between gap-2"><span>{a.agent} <span className="text-slate-500">v{a.version}</span></span>
              <span className={a.status === "completed" ? "text-emerald-300" : "text-red-300"}>{a.status} · {a.seconds}s</span></li>
          ))}
        </ul>
      </div>
      <div className="card">
        <h3 className="mb-3 font-semibold">Audit trail</h3>
        <ul className="space-y-2 text-sm">
          {c.audit.map((a, i) => (
            <li key={i}><span className="text-slate-500">{new Date(a.at).toLocaleString()}</span> · <span className="font-medium">{a.action.replaceAll("_", " ")}</span>
              {a.detail && <div className="break-all text-xs text-slate-500">{a.detail}</div>}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}
