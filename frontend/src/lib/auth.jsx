import { createContext, useContext, useState, useEffect, useCallback } from "react";
import { login as apiLogin, fetchMe, setToken, clearToken, getToken, googleSession, logoutApi } from "@/lib/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null); // null = checking, false = anonymous, object = logged
  const [ready, setReady] = useState(false);

  useEffect(() => {
    (async () => {
      // Ritorno da Google OAuth: la sessione la stabilisce AuthCallback
      if (window.location.hash?.includes("session_id=")) {
        setUser(false);
        setReady(true);
        return;
      }
      if (!getToken()) {
        setUser(false);
        setReady(true);
        return;
      }
      try {
        const me = await fetchMe();
        setUser(me);
      } catch {
        clearToken();
        setUser(false);
      } finally {
        setReady(true);
      }
    })();
  }, []);

  const signIn = useCallback(async (email, password) => {
    const data = await apiLogin(email, password);
    setToken(data.token);
    setUser(data.user);
    return data.user;
  }, []);

  const signInGoogle = useCallback(async (sessionId) => {
    const data = await googleSession(sessionId);
    setToken(data.token);
    setUser(data.user);
    return data.user;
  }, []);

  const signOut = useCallback(() => {
    logoutApi().catch(() => {});
    clearToken();
    setUser(false);
  }, []);

  return (
    <AuthContext.Provider value={{ user, ready, signIn, signInGoogle, signOut }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
