import { useEffect, useMemo, useState } from "react";
import { api } from "../services/api";

const EDGE = { supported: "#34d399", contradicted: "#f87171", neutral: "#64748b" };
const W = 760, H = 460;

// Radial layout: document in the centre, claims on a ring, sources on an outer ring.
function layout(nodes, edges) {
  const pos = {};
  const root = nodes.find((n) => n.type === "document");
  if (root) pos[root.id] = { x: W / 2, y: H / 2 };
  const direct = nodes.filter((n) => n.id !== root?.id && !n.id.startsWith("src:"));
  direct.forEach((n, i) => {
    const a = (2 * Math.PI * i) / Math.max(direct.length, 1) - Math.PI / 2;
    pos[n.id] = { x: W / 2 + Math.cos(a) * 250, y: H / 2 + Math.sin(a) * 150 };
  });
  nodes.filter((n) => n.id.startsWith("src:")).forEach((n) => {
    const parent = edges.find((e) => e.target === n.id)?.source;
    const p = pos[parent] || { x: W / 2, y: H / 2 };
    const dx = p.x - W / 2, dy = p.y - H / 2, len = Math.hypot(dx, dy) || 1;
    pos[n.id] = { x: Math.min(W - 40, Math.max(40, p.x + (dx / len) * 80)), y: Math.min(H - 20, Math.max(20, p.y + (dy / len) * 70)) };
  });
  return pos;
}

export default function EvidenceGraph({ evidenceId }) {
  const [g, setG] = useState(null);
  const [hover, setHover] = useState(null);
  useEffect(() => { api.graph(evidenceId).then(setG); }, [evidenceId]);
  const pos = useMemo(() => (g ? layout(g.nodes, g.edges) : {}), [g]);
  if (!g) return <p className="text-slate-400">Loading…</p>;
  if (!g.nodes.length) return <div className="card text-slate-400">No graph data for this file.</div>;
  const hovered = g.nodes.find((n) => n.id === hover);

  return (
    <div className="space-y-4">
      <div className="card overflow-x-auto p-2">
        <svg viewBox={`0 0 ${W} ${H}`} className="mx-auto w-full min-w-[560px]">
          {g.edges.map((e, i) => pos[e.source] && pos[e.target] && (
            <line key={i} x1={pos[e.source].x} y1={pos[e.source].y} x2={pos[e.target].x} y2={pos[e.target].y}
              stroke={EDGE[e.status]} strokeWidth={e.status === "neutral" ? 1.2 : 2.2} strokeDasharray={e.status === "contradicted" ? "6 4" : undefined} opacity="0.85" />
          ))}
          {g.nodes.map((n) => pos[n.id] && (
            <g key={n.id} transform={`translate(${pos[n.id].x},${pos[n.id].y})`} onMouseEnter={() => setHover(n.id)} onMouseLeave={() => setHover(null)}>
              <circle r={n.type === "document" ? 26 : 17} fill="#0c1a3a" stroke={n.color} strokeWidth="2.5" />
              <text textAnchor="middle" y={n.type === "document" ? 40 : 31} fontSize="10.5" fill="#cbd5e1">{n.label.length > 22 ? n.label.slice(0, 21) + "…" : n.label}</text>
              <text textAnchor="middle" y="4" fontSize="9" fill={n.color}>{n.type === "document" ? "DOC" : n.type.slice(0, 3).toUpperCase()}</text>
            </g>
          ))}
        </svg>
        <div className="flex flex-wrap items-center gap-4 px-3 pb-2 text-xs text-slate-400">
          <span><i className="mr-1 inline-block h-0.5 w-5 bg-emerald-400 align-middle" />supported</span>
          <span><i className="mr-1 inline-block h-0.5 w-5 bg-slate-500 align-middle" />unverified</span>
          <span><i className="mr-1 inline-block h-0.5 w-5 border-t-2 border-dashed border-red-400 align-middle" />contradicted</span>
          {hovered && <span className="ml-auto text-slate-200">{hovered.type}: {hovered.label}</span>}
        </div>
      </div>

      <div className="card">
        <h3 className="mb-2 font-semibold">Contradictions found</h3>
        {g.contradictions.length === 0 ? <p className="text-sm text-emerald-300">No contradictions between evidence items.</p> : (
          <ul className="list-disc space-y-1 pl-5 text-sm text-red-200">{g.contradictions.map((c, i) => <li key={i}>{c}</li>)}</ul>
        )}
      </div>
    </div>
  );
}
