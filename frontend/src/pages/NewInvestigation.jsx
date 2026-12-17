import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../services/api";

export default function NewInvestigation() {
  const nav = useNavigate();
  const [form, setForm] = useState({ title: "", domain: "employment", description: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const c = await api.createCase(form);
      nav(`/cases/${c.case_id}`);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} className="card mx-auto max-w-xl space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Create new investigation</h1>
        <p className="text-sm text-slate-400">Group related evidence (offer letter, certificates, payslips) in one case.</p>
      </div>
      <div><label className="label">Title</label><input className="input" required placeholder="Offer letter – ABC Tech" value={form.title} onChange={set("title")} /></div>
      <div>
        <label className="label">Domain</label>
        <select className="input" value={form.domain} onChange={set("domain")}>
          {["employment", "education", "finance", "news", "other"].map((d) => <option key={d} value={d}>{d}</option>)}
        </select>
      </div>
      <div><label className="label">Description</label><textarea rows="3" className="input" value={form.description} onChange={set("description")} placeholder="What makes this suspicious? Who sent it?" /></div>
      {error && <p className="text-sm text-red-300">{error}</p>}
      <div className="flex justify-end gap-2">
        <button type="button" className="btn-ghost" onClick={() => nav("/")}>Cancel</button>
        <button className="btn" disabled={busy}>Create investigation</button>
      </div>
    </form>
  );
}
