import { useEffect, useRef, useState } from "react";
import {
  startChat, sendChat, chatStatus, endChat, ApiError,
  type BirthForm, type ChatStatus,
} from "../api";
import { useAuth, rupees } from "../auth";

interface Msg { role: "user" | "assistant"; content: string; }

function mmss(s: number) {
  const m = Math.floor(s / 60), sec = s % 60;
  return `${m}:${sec.toString().padStart(2, "0")}`;
}

export function Chat({ form }: { form: BirthForm }) {
  const { user, refresh } = useAuth();
  const [sid, setSid] = useState<number | null>(null);
  const [status, setStatus] = useState<ChatStatus | null>(null);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [tick, setTick] = useState(0);
  const startedRef = useRef<number>(0);

  // Local 1s clock for a live timer; billing truth comes from /status polls.
  useEffect(() => {
    if (!sid || status?.can_chat === false) return;
    const id = setInterval(() => setTick(Math.floor((Date.now() - startedRef.current) / 1000)), 1000);
    return () => clearInterval(id);
  }, [sid, status?.can_chat]);

  // Poll billing every 15s so charges accrue in near-real-time.
  useEffect(() => {
    if (!sid || status?.can_chat === false) return;
    const id = setInterval(async () => {
      try { const s = await chatStatus(sid); setStatus(s); await refresh(); } catch { /* ignore */ }
    }, 15000);
    return () => clearInterval(id);
  }, [sid, status?.can_chat]);

  async function begin() {
    setBusy(true); setErr(null);
    try {
      const r = await startChat(form);
      setSid(r.session_id);
      setStatus(r.status);
      startedRef.current = Date.now();
      setMsgs([{ role: "assistant", content: r.greeting }]);
    } catch (e) {
      setErr(e instanceof ApiError && e.status === 401
        ? "Please sign in to chat." : String((e as Error).message));
    } finally { setBusy(false); }
  }

  async function send() {
    if (!sid || !input.trim()) return;
    const content = input.trim();
    setInput(""); setMsgs((m) => [...m, { role: "user", content }]); setBusy(true);
    try {
      const r = await sendChat(sid, content);
      setMsgs((m) => [...m, { role: "assistant", content: r.reply }]);
      setStatus(r.status); await refresh();
    } catch (e) {
      if (e instanceof ApiError && e.status === 402) {
        setErr("Out of balance — top up your wallet (top bar) to continue.");
        if (sid) chatStatus(sid).then(setStatus).catch(() => {});
      } else setErr(String((e as Error).message));
    } finally { setBusy(false); }
  }

  async function stop() {
    if (sid) { const s = await endChat(sid); setStatus(s); }
    setSid(null);
  }

  if (!user) {
    return (
      <section className="card">
        <h2>Ask the Astrologer <span className="pill pill-off">sign in to chat</span></h2>
        <p className="sub">A Claude-powered chat grounded in your chart. First minute
          free, then ₹10/min from your wallet. Sign in (top right) to begin.</p>
      </section>
    );
  }

  const elapsed = status?.can_chat === false ? (status?.elapsed_seconds ?? tick) : tick;
  const free = status?.free_seconds ?? 60;

  return (
    <section className="card">
      <h2>Ask the Astrologer{" "}
        <span className="pill pill-off">₹{((status?.rate_paise_per_min ?? 1000) / 100)}/min · 1 min free</span>
      </h2>
      {!sid ? (
        <button onClick={begin} disabled={busy}>{busy ? "Starting…" : "Start chat"}</button>
      ) : (
        <>
          <div className="chat-meter">
            <span>⏱ {mmss(elapsed)}</span>
            <span>{elapsed < free ? `free for ${free - elapsed}s` : "billing"}</span>
            <span>charged {rupees(status?.charged_paise ?? 0)}</span>
            <span>balance {rupees(status?.balance_paise ?? user.balance_paise)}</span>
            <button className="link" onClick={stop}>End</button>
          </div>
          <div className="chat-log">
            {msgs.map((m, i) => (
              <div key={i} className={`bubble ${m.role}`}>{m.content}</div>
            ))}
          </div>
          {status?.can_chat === false ? (
            <p className="error">Session ended (out of balance). Top up and start a new chat.</p>
          ) : (
            <div className="chat-input">
              <input value={input} placeholder="Ask about your chart…"
                     onChange={(e) => setInput(e.target.value)}
                     onKeyDown={(e) => e.key === "Enter" && send()} disabled={busy} />
              <button onClick={send} disabled={busy || !input.trim()}>Send</button>
            </div>
          )}
        </>
      )}
      {err && <p className="error">{err}</p>}
    </section>
  );
}
