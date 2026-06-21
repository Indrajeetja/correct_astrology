import { useEffect, useState } from "react";
import { fetchWallet, topup, confirmPayment, type WalletState } from "../api";
import { useAuth, rupees } from "../auth";

const AMOUNTS = [50, 100, 200, 500];

// Loads the Razorpay checkout script on demand (only when keys are configured).
function loadRazorpay(): Promise<boolean> {
  return new Promise((resolve) => {
    if ((window as any).Razorpay) return resolve(true);
    const s = document.createElement("script");
    s.src = "https://checkout.razorpay.com/v1/checkout.js";
    s.onload = () => resolve(true);
    s.onerror = () => resolve(false);
    document.body.appendChild(s);
  });
}

export function Wallet({ onClose }: { onClose: () => void }) {
  const { refresh } = useAuth();
  const [w, setW] = useState<WalletState | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const reload = () => fetchWallet().then(setW);
  useEffect(() => { reload(); }, []);

  async function addFunds(amount: number) {
    setBusy(true); setMsg(null);
    try {
      const order = await topup(amount);
      if (order.mock) {
        await confirmPayment({ order_id: order.order_id });
        setMsg(`Added ${rupees(order.amount_paise)} (mock).`);
      } else {
        const ok = await loadRazorpay();
        if (!ok) throw new Error("Could not load Razorpay checkout.");
        await new Promise<void>((resolve, reject) => {
          const rzp = new (window as any).Razorpay({
            key: order.razorpay_key_id, order_id: order.order_id,
            amount: order.amount_paise, currency: order.currency,
            name: "Siddhanta Corrected", description: "Wallet top-up",
            handler: async (resp: any) => {
              await confirmPayment({
                order_id: resp.razorpay_order_id,
                razorpay_payment_id: resp.razorpay_payment_id,
                razorpay_signature: resp.razorpay_signature,
              });
              setMsg(`Added ${rupees(order.amount_paise)}.`);
              resolve();
            },
            modal: { ondismiss: () => reject(new Error("Payment cancelled")) },
          });
          rzp.open();
        });
      }
      await reload(); await refresh();
    } catch (e) { setMsg(String((e as Error).message)); }
    finally { setBusy(false); }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal wide" onClick={(e) => e.stopPropagation()}>
        <h2>Wallet</h2>
        {w && (
          <>
            <p className="balance-big">{rupees(w.balance_paise)}</p>
            <p className="sub">
              Top up {w.razorpay_enabled ? "(Razorpay)" : "(mock — no real money)"}:
            </p>
            <div className="row-actions">
              {AMOUNTS.map((a) => (
                <button key={a} disabled={busy} onClick={() => addFunds(a)}>
                  +₹{a}
                </button>
              ))}
            </div>
            {msg && <p className="sub">{msg}</p>}
            <h3>Recent transactions</h3>
            <ul className="evidence-list">
              {w.transactions.length === 0 && <li>No transactions yet.</li>}
              {w.transactions.map((t, i) => (
                <li key={i}>
                  <span style={{ color: t.amount_paise > 0 ? "var(--good)" : "#e57373" }}>
                    {t.amount_paise > 0 ? "+" : ""}{rupees(t.amount_paise)}
                  </span>{" "}— {t.description || t.kind}
                </li>
              ))}
            </ul>
          </>
        )}
      </div>
    </div>
  );
}
