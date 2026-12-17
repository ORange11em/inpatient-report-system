"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { apiRequest, SESSION_EXPIRED_EVENT } from "@/lib/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [csrfToken, setCsrfToken] = useState("");
  const [status, setStatus] = useState("loading");

  const request = useRef(0);
  const clearSession = useCallback(() => {
    request.current++;
    setUser(null);
    setCsrfToken("");
    setStatus("unauthenticated");
  }, []);

  const refresh = useCallback(async () => {
    const id = ++request.current;
    try {
      const current = await apiRequest("/auth/me");
      const csrf = await apiRequest("/auth/csrf");
      if (id !== request.current) return null;
      setUser(current);
      setCsrfToken(csrf.csrf_token);
      setStatus("authenticated");
      return current;
    } catch (problem) {
      if (id !== request.current) return null;
      clearSession();
      if (problem.status === 401) return null;
      setStatus("error");
      throw problem;
    }
  }, [clearSession]);

  useEffect(() => {
    window.addEventListener(SESSION_EXPIRED_EVENT, clearSession);
    refresh().catch(() => {});
    return () => {
      request.current++;
      window.removeEventListener(SESSION_EXPIRED_EVENT, clearSession);
    };
  }, [refresh, clearSession]);

  const logout = useCallback(async () => {
    try {
      await apiRequest("/auth/logout", { method: "POST", csrfToken });
    } catch (problem) {
      if (problem.status !== 401 || problem.detail !== "authentication_required") throw problem;
    }
    clearSession();
  }, [csrfToken, clearSession]);

  const value = useMemo(() => ({ user, csrfToken, status, refresh, logout }), [user, csrfToken, status, refresh, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}
