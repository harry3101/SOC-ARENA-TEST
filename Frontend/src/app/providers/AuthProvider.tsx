import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import {
  AuthContext,
  type AuthContextValue,
} from "@/app/providers/auth-context";
import {
  clearAuthSession,
  persistAuthSession,
  persistParticipantId,
  readAuthSession,
  validateLoginCredentials,
  type AuthSession,
  type LoginCredentials,
  type LoginResult,
} from "@/features/auth/services/authService";
import { AUTH_SESSION_STORAGE_KEY } from "@/lib/config";

function readInitialSession(): AuthSession | null {
  const stored = readAuthSession();
  if (stored) {
    // ArenaProvider reads this key during its first render.
    persistParticipantId(stored.participantId);
  }
  return stored;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<AuthSession | null>(readInitialSession);

  const login = useCallback((credentials: LoginCredentials): LoginResult => {
    const result = validateLoginCredentials(credentials);
    if (!result.ok) return result;

    persistAuthSession(result.session);
    persistParticipantId(result.session.participantId);
    setSession(result.session);
    return result;
  }, []);

  const logout = useCallback(() => {
    clearAuthSession();
    setSession(null);
  }, []);

  // Expire the local session even when the tab stays open.
  useEffect(() => {
    if (!session) return;
    const expiresAt = Date.parse(session.expiresAt);
    if (!Number.isFinite(expiresAt)) {
      clearAuthSession();
      setSession(null);
      return;
    }

    const timer = window.setTimeout(() => {
      clearAuthSession();
      setSession(null);
    }, Math.max(0, expiresAt - Date.now()));

    return () => window.clearTimeout(timer);
  }, [session]);

  // Keep multiple tabs signed in or out together.
  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      if (event.key !== AUTH_SESSION_STORAGE_KEY) return;
      const next = readAuthSession();
      if (next) persistParticipantId(next.participantId);
      setSession(next);
    };

    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      session,
      isAuthenticated: session !== null,
      login,
      logout,
    }),
    [login, logout, session],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
