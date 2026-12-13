import { useState } from "react";
import { api, errorMessage } from "../api";
import { Alert } from "./ui";

export function RuiNumber() {
  const [ticket, setTicket] = useState("");
  const [phone, setPhone] = useState("");
  const [reason, setReason] = useState("");
  const [preview, setPreview] = useState(false);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState("");
  const [error, setError] = useState("");
  const valid = /^[0-9A-F]{16}$/.test(ticket) && /^[0-9]{4}$/.test(phone) && !!reason.trim();

  async function submit() {
    if (busy || !valid) return;
    setBusy(true);
    setResult("");
    setError("");
    try {
      const response = await api.action("/api/actions/ruigram-reserve", {
        ticket, phone: "1555000" + phone, reason: reason.trim(), confirm: preview
      });
      if (response.status !== "completed" || response.error || response.dry_run !== !preview) {
        throw new Error(response.error || "Check the operator log before retrying.");
      }
      if (preview) {
        setTicket(""); setPhone(""); setReason("");
        setResult("Number reserved. The applicant can now use /number in RuiGram Auth.");
      }
      setPreview(!preview);
    } catch (e) {
      setError(errorMessage(e));
      setPreview(false);
    } finally { setBusy(false); }
  }

  return <details className="section-block">
    <summary>RuiGram Auth · Reserve a virtual number</summary>
    <div className="card-body">
      <p>For a new account, ask the applicant for the 16-character ticket from /reserve in RuiGram Auth. It expires in 10 minutes. Never ask for a login code.</p>
      <div className="list-controls">
        <label className="form-field">Reservation ticket
          <input autoComplete="off" maxLength={16} disabled={busy || preview} value={ticket}
            onChange={e => setTicket(e.target.value.trim().toUpperCase())} /></label>
        <label className="form-field">+1 555 000 · last four digits
          <input inputMode="numeric" placeholder="0000" maxLength={4} disabled={busy || preview}
            value={phone} onChange={e => setPhone(e.target.value)} /></label>
        <label className="form-field">Reason
          <input maxLength={200} disabled={busy || preview} value={reason} onChange={e => setReason(e.target.value)} /></label>
      </div>
      {error && <Alert>{error}</Alert>}
      {result && <p role="status">{result}</p>}
      {preview && <button className="btn" type="button" disabled={busy} onClick={() => setPreview(false)}>Cancel</button>}{" "}
      <button className="btn primary" type="button" disabled={!valid || busy} onClick={() => void submit()}>
        {preview ? "Reserve +1 555 000 " + phone : "Check availability"}
      </button>
    </div>
  </details>;
}
