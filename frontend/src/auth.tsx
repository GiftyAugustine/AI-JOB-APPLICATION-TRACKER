/**
 * Login state for the whole app, using React Context.
 *
 * THE PROBLEM: many components need to know "is someone logged in?" (the
 * navigation bar, the route guard, the login page). Passing that down
 * through every component as props would be messy ("prop drilling").
 *
 * THE SOLUTION: a Context. <AuthProvider> wraps the app once (main.tsx), and
 * any component can call useAuth() to read the token or call login/logout.
 */
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import type { ReactNode } from "react";
import * as api from "./api";

interface AuthContextValue {
  token: string | null;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  // Start with the token saved from a previous visit (if any)
  const [token, setTokenState] = useState<string | null>(api.getToken());

  // useCallback keeps the same function object between renders, so
  // components that depend on it don't re-run their effects needlessly.
  const logout = useCallback(() => {
    api.clearToken();
    setTokenState(null); // state change -> React re-renders -> route guard sends user to /login
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const newToken = await api.login(email, password);
    api.setToken(newToken);
    setTokenState(newToken);
  }, []);

  const register = useCallback(
    async (email: string, password: string) => {
      await api.register(email, password);
      await login(email, password); // log in straight after registering
    },
    [login],
  );

  // If any request comes back 401 (e.g. the token expired after 60 min), log out.
  useEffect(() => {
    api.setUnauthorizedHandler(logout);
  }, [logout]);

  return (
    <AuthContext.Provider value={{ token, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

/** The hook components use: const { token, logout } = useAuth(); */
export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside <AuthProvider>");
  return context;
}
