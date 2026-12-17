import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { StatusChip, riskStyle } from "../components/ui.jsx";
import { api } from "../services/api";

function Stat({ label, value, tone = "text-white" }) {
  return (
    <div className="card">
      <div className={`text-3xl font-bold ${tone}`}>{value}</div>
      <div className="mt-1 text-sm text-slate-400">{label}</div>
    </div>
  );
}

export default function Dashboard() {
  const [cases, setCases] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const load = () => api.cases().then(setCases).catch((e) => setError(e.message));
    load();
    const t = setInterval(load, 5000); // pick up finished analyses
    return () => clearInterval(t);
  }, []);

  if (error) return <p className="text-red-300">{error}</p>;
  if (!cases) return <p className="text-slate-400">Loading…</p>;

  const count = (s) => cases.filter((c) => c.status === s).length;
  const high = cases.filter((c) => c.assessments.some((a) => a.score >= 50)).length;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Dashboard</h1>
          <p className="text-sm text-slate-400">Evidence verification and fraud investigation</p>
        </div>
        <Link to="/new" className="btn">New investigation</Link>
      </div>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <Stat label="Total investigations" value={cases.length} tone="text-brand-soft" />
        <Stat label="Completed" value={count("completed")} tone="text-emerald-400" />
        <Stat label="Needs human review" value={count("needs_review")} tone="text-orange-400" />
        <Stat label="High-risk indicators" value={high} tone="text-red-400" />
      </div>

      <div className="card overflow-x-auto p-0">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-white/10 text-xs uppercase text-slate-400">
            <tr><th className="p-4">Investigation</th><th>Domain</th><th>Files</th><th>Risk</th><th>Status</th><th>Created</th></tr>
          </thead>
          <tbody>
            {cases.length === 0 && (
              <tr><td colSpan="6" className="p-8 text-center text-slate-500">No investigations yet. Start one to upload evidence.</td></tr>
            )}
            {cases.map((c) => {
              const top = c.assessments.slice().sort((a, b) => b.score - a.score)[0];
              return (
                <tr key={c.case_id} className="border-b border-white/5 hover:bg-white/5">
                  <td className="p-4"><Link to={`/cases/${c.case_id}`} className="font-medium text-brand-soft hover:underline">{c.title}</Link></td>
                  <td className="capitalize">{c.domain}</td>
                  <td>{c.evidence_count}</td>
                  <td>{top ? <span className={`font-semibold ${riskStyle(top.category).text}`}>{Math.round(top.score)} · {top.category.split(" ")[0]}</span> : <span className="text-slate-500">—</span>}</td>
                  <td><StatusChip status={c.status} /></td>
                  <td className="text-slate-400">{new Date(c.created_at).toLocaleDateString()}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
