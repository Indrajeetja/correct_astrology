import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { fetchMe, getToken, setToken, type AuthUser } from "./api";

interface AuthCtx {
  user: AuthUser | null;
  login: (token: string, user: AuthUser) => void;
  logout: () => void;
  refresh: () => Promise<void>;
}

const Ctx = createContext<AuthCtx>(null!);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);

  useEffect(() => {
    if (getToken()) fetchMe().then(setUser).catch(() => setToken(null));
  }, []);

  const login = (token: string, u: AuthUser) => { setToken(token); setUser(u); };
  const logout = () => { setToken(null); setUser(null); };
  const refresh = async () => {
    if (getToken()) setUser(await fetchMe());
  };

  return <Ctx.Provider value={{ user, login, logout, refresh }}>{children}</Ctx.Provider>;
}

export const rupees = (paise: number) => `₹${(paise / 100).toFixed(2)}`;
