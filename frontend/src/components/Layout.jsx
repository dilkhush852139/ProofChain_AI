import { Link, NavLink } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";

export function Logo({ size = "text-lg" }) {
  return (
    <span className={`flex items-center gap-2 font-bold ${size}`}>
      <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#1593ff" strokeWidth="1.8">
        <path d="M12 2l8 3v6c0 5-3.4 9-8 11-4.6-2-8-6-8-11V5l8-3z" />
        <path d="M8.5 12l2.5 2.5L15.5 9.5" />
      </svg>
      ProofChain <span className="text-brand">AI</span>
    </span>
  );
}

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  const link = ({ isActive }) =>
    `rounded-lg px-3 py-1.5 text-sm ${isActive ? "bg-brand/20 text-brand-soft" : "text-slate-300 hover:bg-white/5"}`;
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-10 border-b border-white/10 bg-ink-900/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
          <Link to="/"><Logo /></Link>
          <nav className="flex items-center gap-1">
            <NavLink to="/" end className={link}>Dashboard</NavLink>
            <NavLink to="/new" className={link}>New investigation</NavLink>
          </nav>
          <div className="flex items-center gap-3 text-sm">
            <span className="hidden text-slate-400 sm:inline">{user?.name} · {user?.role}</span>
            <button onClick={logout} className="btn-ghost">Sign out</button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6">{children}</main>
      <footer className="mx-auto max-w-6xl px-4 pb-8 text-xs text-slate-500">
        ProofChain AI is an investigation-support tool. Results are indicators, not legal proof of authenticity or forgery.
      </footer>
    </div>
  );
}
