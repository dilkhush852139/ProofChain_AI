import { useEffect, useState } from "react";
import { StatusChip } from "./ui.jsx";
import { api } from "../services/api";

export default function ClaimVerification({ evidenceId }) {
  const [claims, setClaims] = useState(null);
  useEffect(() => { api.claims(evidenceId).then(setClaims); }, [evidenceId]);
  if (!claims) return <p className="text-slate-400">Loading…</p>;
  if (!claims.length) return <div className="card text-slate-400">No verifiable claims were extracted from this file.</div>;

  const tally = (s) => claims.filter((c) => c.status === s).length;
  return (
    <div className="space-y-4">
      <div className="flex gap-3 text-sm">
        <span className="chip bg-emerald-500/15 text-emerald-300">{tally("supported")} supported</span>
        <span className="chip bg-amber-400/15 text-amber-300">{tally("unverified")} unverified</span>
        <span className="chip bg-red-500/15 text-red-300">{tally("contradicted")} contradicted</span>
      </div>
      {claims.map((c) => (
        <div key={c.claim_id} className="card">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <p className="font-medium">{c.text}</p>
            <StatusChip status={c.status} />
          </div>
          <p className="mt-2 text-sm text-slate-400">{c.explanation}</p>
          {c.sources.map((s, i) => (
            <p key={i} className="mt-2 break-all text-xs text-slate-500">
              Source: {s.url.startsWith("http") ? <a className="text-brand-soft hover:underline" href={s.url} target="_blank" rel="noreferrer">{s.url}</a> : s.url} — {s.note} · retrieved {new Date(s.retrieved_at).toLocaleString()}
            </p>
          ))}
          {c.sources.length === 0 && <p className="mt-2 text-xs text-slate-600">No external source was available for this claim; it is not treated as confirmed.</p>}
        </div>
      ))}
    </div>
  );
}
