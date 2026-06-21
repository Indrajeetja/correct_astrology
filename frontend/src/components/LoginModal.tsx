import { useState } from "react";
import { requestOtp, verifyOtp } from "../api";
import { useAuth } from "../auth";

export function LoginModal({ onClose }: { onClose: () => void }) {
  const { login } = useAuth();
  const [step, setStep] = useState<"email" | "code">("email");
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [devOtp, setDevOtp] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function send() {
    setBusy(true); setErr(null);
    try {
      const r = await requestOtp(email, name);
      setDevOtp(r.dev_otp ?? null);
      setStep("code");
    } catch (e) { setErr(String((e as Error).message)); }
    finally { setBusy(false); }
  }

  async function verify() {
    setBusy(true); setErr(null);
    try {
      const r = await verifyOtp(email, code);
      login(r.token, r.user);
      onClose();
    } catch (e) { setErr(String((e as Error).message)); }
    finally { setBusy(false); }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h2>Sign in</h2>
        {step === "email" ? (
          <>
            <p className="sub">We'll email you a one-time code — no password.</p>
            <label>Email
              <input type="email" value={email} autoFocus
                     onChange={(e) => setEmail(e.target.value)}
                     placeholder="you@example.com" /></label>
            <label>Name (optional)
              <input value={name} onChange={(e) => setName(e.target.value)} /></label>
            <button onClick={send} disabled={busy || !email}>
              {busy ? "Sending…" : "Send code"}
            </button>
          </>
        ) : (
          <>
            <p className="sub">Enter the 6-digit code sent to {email}.</p>
            {devOtp && <p className="dev-otp">Dev mode code: <b>{devOtp}</b></p>}
            <label>Code
              <input value={code} autoFocus inputMode="numeric"
                     onChange={(e) => setCode(e.target.value)} /></label>
            <div className="row-actions">
              <button className="link" onClick={() => setStep("email")}>← back</button>
              <button onClick={verify} disabled={busy || code.length < 4}>
                {busy ? "Verifying…" : "Verify & sign in"}
              </button>
            </div>
          </>
        )}
        {err && <p className="error">{err}</p>}
      </div>
    </div>
  );
}
