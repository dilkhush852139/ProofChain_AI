const TOKEN_KEY = "proofchain_token";

export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (t) => (t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY));

async function request(path, { method = "GET", body, form, blob } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body) headers["Content-Type"] = "application/json";
  const res = await fetch(`/api${path}`, { method, headers, body: form || (body ? JSON.stringify(body) : undefined) });
  if (res.status === 401 && token) {
    setToken(null);
    window.location.href = "/login";
    throw new Error("Session expired");
  }
  if (!res.ok) {
    let msg = res.statusText;
    try {
      const j = await res.json();
      msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch {}
    throw new Error(msg);
  }
  return blob ? res.blob() : res.json();
}

export const api = {
  register: (b) => request("/auth/register", { method: "POST", body: b }),
  login: (b) => request("/auth/login", { method: "POST", body: b }),
  me: () => request("/auth/me"),
  cases: () => request("/cases"),
  case: (id) => request(`/cases/${id}`),
  createCase: (b) => request("/cases", { method: "POST", body: b }),
  upload: (caseId, file) => {
    const f = new FormData();
    f.append("case_id", caseId);
    f.append("file", file);
    return request("/evidence/upload", { method: "POST", form: f });
  },
  evidence: (id) => request(`/evidence/${id}`),
  reanalyze: (id) => request(`/evidence/${id}/analyze`, { method: "POST" }),
  analysis: (id) => request(`/analysis/${id}`),
  claims: (id) => request(`/claims/${id}`),
  graph: (id) => request(`/graph/${id}`),
  risk: (id) => request(`/risk/${id}`),
  custody: (id) => request(`/evidence/${id}/custody`),
  reviews: (id) => request(`/review/${id}`),
  submitReview: (id, b) => request(`/review/${id}`, { method: "POST", body: b }),
  report: (id) => request(`/reports/${id}`, { blob: true }),
};

export async function downloadReport(id) {
  const blob = await api.report(id);
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${id}_report.pdf`;
  a.click();
  URL.revokeObjectURL(url);
}
