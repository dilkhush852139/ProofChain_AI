import { useRef, useState } from "react";
import { api } from "../services/api";

export default function UploadEvidence({ caseId, onUploaded }) {
  const input = useRef();
  const [drag, setDrag] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const send = async (files) => {
    setError("");
    setBusy(true);
    try {
      for (const f of files) onUploaded(await api.upload(caseId, f));
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
      onDragLeave={() => setDrag(false)}
      onDrop={(e) => { e.preventDefault(); setDrag(false); send([...e.dataTransfer.files]); }}
      className={`rounded-xl border-2 border-dashed p-8 text-center transition ${drag ? "border-brand bg-brand/10" : "border-white/15"}`}
    >
      <p className="font-medium">{busy ? "Uploading and fingerprinting…" : "Drag & drop evidence here"}</p>
      <p className="mt-1 text-sm text-slate-400">PDF, JPG, JPEG, PNG · up to 25 MB · each file is SHA-256 fingerprinted on arrival</p>
      <button className="btn mt-4" disabled={busy} onClick={() => input.current.click()}>Browse files</button>
      <input ref={input} type="file" multiple hidden accept=".pdf,.jpg,.jpeg,.png"
        onChange={(e) => { send([...e.target.files]); e.target.value = ""; }} />
      {error && <p className="mt-3 text-sm text-red-300">{error}</p>}
    </div>
  );
}
