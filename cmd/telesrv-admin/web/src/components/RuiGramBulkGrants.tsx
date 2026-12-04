import { useState } from "react";
import { api, errorMessage } from "../api";
import { Alert } from "./ui";

type Mode = "stars" | "premium";
type Batch = { ids: number[]; mode: Mode; amount: number; reason: string; key: string };

export function RuiGramBulkGrants({ pageIDs, onDone }: { pageIDs: number[]; onDone: () => void }) {
  const [scope, setScope] = useState<"page" | "all">("page");
  const [mode, setMode] = useState<Mode>("stars");
  const [amount, setAmount] = useState("1000");
  const [reason, setReason] = useState("");
  const [batch, setBatch] = useState<Batch | null>(null);
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState("");
  const [error, setError] = useState("");
  const [failures, setFailures] = useState<string[]>([]);

  const n = Number(amount);
  const valid = Number.isSafeInteger(n) && n > 0 && n <= (mode === "stars" ? 1000000000 : 120) && reason.trim().length > 0;

  async function prepare() {
    if (!valid || busy) return;
    setBusy(true);
    setError("");
    setProgress("");
    setFailures([]);
    setBatch(null);
    try {
      const raw = scope === "all" ? (await api.ruiGramGrantTargets()).ids.map(Number) : pageIDs;
      const ids = [...new Set(raw)];
      if (ids.length === 0) throw new Error("No eligible accounts");
      if (ids.length > 2000 || ids.some(id => !Number.isSafeInteger(id) || id <= 0)) throw new Error("Invalid or oversized account selection");
      const random = Array.from(crypto.getRandomValues(new Uint32Array(2))).map(x => x.toString(16)).join("");
      setBatch({ ids, mode, amount: n, reason: reason.trim(), key: `rui-${Date.now()}-${random}` });
    } catch (e) {
      setError(errorMessage(e));
    } finally { setBusy(false); }
  }

  async function execute() {
    const current = batch;
    if (!current || busy) return;
    setBusy(true);
    setBatch(null);
    setError("");
    setFailures([]);
    const path = current.mode === "stars" ? "/api/actions/grant-stars" : "/api/actions/grant-premium";
    let success = 0;
    const failed: string[] = [];
    // Each grant uses existing permission checks and a distinct auditable
    // command. No automatic retries after a possibly completed write.
    for (let i = 0; i < current.ids.length; i++) {
      const id = current.ids[i];
      setProgress(`Processing ${i+1}/${current.ids.length} · successful: ${success}`);
      const body = { user_id: id, reason: current.reason, ...(current.mode === "stars" ? {amount: current.amount} : {months: current.amount}) };
      try {
        const preview = await api.action(path, {...body, command_id: `dry-${current.key}-${id}`, confirm:false});
        if (!preview.dry_run || preview.error || preview.status !== "completed") throw new Error(preview.error || preview.status);
        const result = await api.action(path, {...body, command_id: `exec-${current.key}-${id}`, confirm:true});
        if (result.error || result.dry_run || result.status !== "completed") throw new Error(result.error || result.status);
        success++;
      } catch (e) {
        failed.push(`#${id}: ${errorMessage(e)}`);
      }
    }
    setFailures(failed);
    setProgress(`Finished: ${success} successful, ${failed.length} failed or uncertain. Check the audit log before repeating any grant.`);
    setBusy(false);
    onDone();
  }

  return <section className="section-block">
    <h3>RuiGram · Bulk grants</h3>
    <p>Grant internal Stars or Premium to a snapshot of accounts. The all-accounts option excludes bots, system users and deleted accounts (up to 2,000).</p>
    <div className="card-body">
      <div className="list-controls">
        <label className="form-field">
          <span>Recipients</span>
          <select value={scope} disabled={busy || !!batch} onChange={e => setScope(e.target.value as "page" | "all")}>
            <option value="page">Current page ({pageIDs.length})</option>
            <option value="all">All eligible accounts</option>
          </select>
        </label>
        <label className="form-field">
          <span>Grant</span>
          <select value={mode} disabled={busy || !!batch} onChange={e => {setMode(e.target.value as Mode);setAmount(e.target.value === "stars" ? "1000" : "120");}}>
            <option value="stars">Stars</option>
            <option value="premium">Premium duration (months)</option>
          </select>
        </label>
        <label className="form-field">
          <span>Amount per account</span>
          <input type="number" min="1" max={mode === "stars" ? 1000000000 : 120} value={amount} disabled={busy || !!batch} onChange={e => setAmount(e.target.value)}/>
        </label>
      </div>
      <label className="form-field">
        <span>Reason (audit log)</span>
        <input value={reason} maxLength={200} disabled={busy || !!batch} onChange={e => setReason(e.target.value)}/>
      </label>
      {error && <Alert>{error}</Alert>}
      {batch && <div>
        <p><strong>Confirm: {batch.ids.length} accounts × {batch.amount} {batch.mode === "stars" ? "Stars" : "months of Premium"}.</strong></p>
        <p>This batch is not atomic. Keep this page open; each account is checked and recorded separately.</p>
        <button className="btn" type="button" onClick={() => setBatch(null)}>Cancel</button>{" "}
        <button className="btn primary" type="button" onClick={() => void execute()} disabled={busy}>Confirm grants</button>
      </div>}
      {!batch && <button className="btn" type="button" disabled={!valid || busy} onClick={() => void prepare()}>Preview recipients</button>}
      {progress && <p role="status">{progress}</p>}
      {failures.length > 0 && <details><summary>Failed or uncertain grants ({failures.length})</summary><pre style={{whiteSpace:"pre-wrap"}}>{failures.join("\n")}</pre></details>}
    </div>
  </section>;
}
