export const riskStyle = (category = "") => {
  if (category.startsWith("Critical")) return { text: "text-red-400", bg: "bg-red-500/15", ring: "#f87171" };
  if (category.startsWith("High")) return { text: "text-orange-400", bg: "bg-orange-500/15", ring: "#fb923c" };
  if (category.startsWith("Moderate")) return { text: "text-amber-300", bg: "bg-amber-400/15", ring: "#fcd34d" };
  return { text: "text-emerald-400", bg: "bg-emerald-500/15", ring: "#34d399" };
};

export const statusStyle = {
  supported: "bg-emerald-500/15 text-emerald-300",
  unverified: "bg-amber-400/15 text-amber-300",
  contradicted: "bg-red-500/15 text-red-300",
  analyzed: "bg-emerald-500/15 text-emerald-300",
  analyzing: "bg-sky-500/15 text-sky-300",
  uploaded: "bg-slate-500/20 text-slate-300",
  failed: "bg-red-500/15 text-red-300",
  open: "bg-slate-500/20 text-slate-300",
  completed: "bg-emerald-500/15 text-emerald-300",
  needs_review: "bg-orange-500/15 text-orange-300",
};

export function StatusChip({ status }) {
  return <span className={`chip ${statusStyle[status] || "bg-slate-500/20 text-slate-300"}`}>{String(status).replace("_", " ")}</span>;
}

export function ScoreRing({ score, category, size = 140 }) {
  const s = riskStyle(category);
  const r = size / 2 - 10;
  const c = 2 * Math.PI * r;
  return (
    <div className="relative" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} stroke="rgba(255,255,255,0.08)" strokeWidth="10" fill="none" />
        <circle cx={size / 2} cy={size / 2} r={r} stroke={s.ring} strokeWidth="10" fill="none" strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - Math.min(score, 100) / 100)} />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className={`text-3xl font-bold ${s.text}`}>{Math.round(score)}</span>
        <span className="text-[11px] text-slate-400">/ 100</span>
      </div>
    </div>
  );
}

export const LABEL_STYLE = {
  Detected: "bg-red-500/15 text-red-300",
  Contradicted: "bg-red-500/15 text-red-300",
  Inconsistent: "bg-red-500/15 text-red-300",
  Unverified: "bg-amber-400/15 text-amber-300",
  Missing: "bg-slate-500/25 text-slate-300",
  Supported: "bg-emerald-500/15 text-emerald-300",
  Note: "bg-sky-500/15 text-sky-300",
  "Rule applied": "bg-orange-500/15 text-orange-300",
};
