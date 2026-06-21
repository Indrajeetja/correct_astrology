import { useState } from "react";
import { useAuth, rupees } from "../auth";
import { LoginModal } from "./LoginModal";
import { Wallet } from "./Wallet";

export function AccountBar() {
  const { user, logout } = useAuth();
  const [showLogin, setShowLogin] = useState(false);
  const [showWallet, setShowWallet] = useState(false);

  return (
    <div className="account-bar">
      {user ? (
        <>
          <span className="acct-email">{user.email}</span>
          <button className="chip" onClick={() => setShowWallet(true)}>
            {rupees(user.balance_paise)} · Wallet
          </button>
          <button className="chip" onClick={logout}>Sign out</button>
        </>
      ) : (
        <button className="chip primary" onClick={() => setShowLogin(true)}>
          Sign in
        </button>
      )}
      {showLogin && <LoginModal onClose={() => setShowLogin(false)} />}
      {showWallet && <Wallet onClose={() => setShowWallet(false)} />}
    </div>
  );
}
