import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { Logo } from "../components/Layout.jsx";
import { useAuth } from "../context/AuthContext.jsx";

export default function Login() {
  const { user, login, register } = useAuth();
  const nav = useNavigate();
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ name: "", email: "", password: "", confirm: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  if (user) return <Navigate to="/" replace />;

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (mode === "register" && form.password !== form.confirm) return setError("Passwords do not match");
    setBusy(true);
    try {
      if (mode === "login") await login(form.email, form.password);
      else await register(form.name, form.email, form.password);
      nav("/");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="hidden flex-col justify-center bg-gradient-to-br from-ink-800 to-ink-950 p-16 lg:flex">
        <Logo size="text-3xl" />
        <p className="mt-6 max-w-md text-lg text-slate-300">Trust every document. Verify every claim. Preserve every proof.</p>
        <ul className="mt-8 space-y-3 text-slate-400">
          <li>• Six specialised agents investigate each file</li>
          <li>• SHA-256 chain of custody for every upload</li>
          <li>• Claim-level checks with cited sources</li>
          <li>• Explainable risk score, never a bare verdict</li>
        </ul>
      </div>
      <div className="flex items-center justify-center p-6">
        <form onSubmit={submit} className="card w-full max-w-sm space-y-4">
          <h1 className="text-xl font-semibold">{mode === "login" ? "Welcome back" : "Create your account"}</h1>
          {mode === "register" && (
            <div><label className="label">Full name</label><input className="input" required value={form.name} onChange={set("name")} /></div>
          )}
          <div><label className="label">Email</label><input className="input" type="email" required value={form.email} onChange={set("email")} /></div>
          <div><label className="label">Password</label><input className="input" type="password" required minLength={6} value={form.password} onChange={set("password")} /></div>
          {mode === "register" && (
            <div><label className="label">Confirm password</label><input className="input" type="password" required value={form.confirm} onChange={set("confirm")} /></div>
          )}
          {error && <p className="rounded-lg bg-red-500/15 px-3 py-2 text-sm text-red-300">{error}</p>}
          <button className="btn w-full" disabled={busy}>{busy ? "Please wait…" : mode === "login" ? "Sign in" : "Register"}</button>
          <p className="text-center text-sm text-slate-400">
            {mode === "login" ? "No account?" : "Already registered?"}{" "}
            <button type="button" className="text-brand-soft hover:underline" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}>
              {mode === "login" ? "Register" : "Sign in"}
            </button>
          </p>
        </form>
      </div>
    </div>
  );
}
