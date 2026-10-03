import { createContext, useContext, useState, useEffect, useCallback } from "react";
import { login as apiLogin, fetchMe, googleSession, logoutApi } from "@/lib/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null); // null = checking, false = anonymous, object = logged
  const [ready, setReady] = useState(false);

  const checkAuth = useCallback(async () => {
    try {
      setUser(await fetchMe());
    } catch {
      setUser(false);
    } finally {
      setReady(true);
    }
  }, []);

  useEffect(() => {
    // Ritorno da Google OAuth: la sessione la stabilisce AuthCallback
    if (window.location.hash?.includes("session_id=")) {
      setUser(false);
      setReady(true);
      return;
    }
    checkAuth();
  }, [checkAuth]);

  const signIn = useCallback(async (email, password) => {
    const data = await apiLogin(email, password);
    setUser(data.user);
    return data.user;
  }, []);

  const signInGoogle = useCallback(async (sessionId) => {
    const data = await googleSession(sessionId);
    setUser(data.user);
    return data.user;
  }, []);

  const signOut = useCallback(async () => {
    try { await logoutApi(); } catch { /* sessione già scaduta */ }
    setUser(false);
  }, []);

  return (
    <AuthContext.Provider value={{ user, ready, signIn, signInGoogle, signOut }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
