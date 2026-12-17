import { useEffect, useState } from "react";
import { api } from "../services/api";

const DECISIONS = [
  ["verified", "Verified by reviewer"],
  ["needs_more_information", "Needs more information"],
  ["rejected_as_suspicious", "Rejected as suspicious"],
];

export default function HumanReview({ evidenceId, onSaved }) {
  const [reviews, setReviews] = useState([]);
  const [comments, setComments] = useState("");
  const [decision, setDecision] = useState("needs_more_information");
  const [error, setError] = useState("");
  const load = () => api.reviews(evidenceId).then(setReviews);
  useEffect(() => { load(); }, [evidenceId]);

  const submit = async (e) => {
    e.preventDefault();
    try {
      await api.submitReview(evidenceId, { comments, decision });
      setComments("");
      await load();
      onSaved?.();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="grid gap-5 lg:grid-cols-2">
      <form onSubmit={submit} className="card space-y-3">
        <h3 className="font-semibold">Investigator review</h3>
        <p className="text-xs text-slate-400">The AI never makes the final call. Record your observations and decision here.</p>
        <div><label className="label">Comments</label><textarea className="input" rows="5" required value={comments} onChange={(e) => setComments(e.target.value)} /></div>
        <div><label className="label">Decision</label>
          <select className="input" value={decision} onChange={(e) => setDecision(e.target.value)}>{DECISIONS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></div>
        {error && <p className="text-sm text-red-300">{error}</p>}
        <button className="btn">Submit review</button>
      </form>
      <div className="card">
        <h3 className="mb-3 font-semibold">Review history</h3>
        {reviews.length === 0 ? <p className="text-sm text-slate-500">No reviews yet.</p> : (
          <ul className="space-y-3 text-sm">
            {reviews.map((r, i) => (
              <li key={i} className="rounded-lg bg-ink-900 p-3"><div className="font-medium">{DECISIONS.find((d) => d[0] === r.decision)?.[1] || r.decision}</div>
                <p className="mt-1 text-slate-300">{r.comments}</p><div className="mt-1 text-xs text-slate-500">{new Date(r.at).toLocaleString()}</div></li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
