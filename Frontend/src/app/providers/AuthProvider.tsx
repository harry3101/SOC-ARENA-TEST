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
  loginWithPassword,
  persistAuthSession,
  persistParticipantId,
  readAuthSession,
  registerAccount,
  type AuthSession,
  type LoginCredentials,
  type LoginResult,
  type RegisterCredentials,
} from "@/features/auth/services/authService";
import { AUTH_SESSION_STORAGE_KEY } from "@/lib/config";
import { invalidateApiCache } from "@/services/apiClient";

function readInitialSession(): AuthSession | null {
  const stored = readAuthSession();
  if (stored) {
    persistParticipantId(stored.participantId);
  }
  return stored;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<AuthSession | null>(readInitialSession);

  const login = useCallback(async (credentials: LoginCredentials): Promise<LoginResult> => {
    const result = await loginWithPassword(credentials);
    if (!result.ok) return result;
    persistAuthSession(result.session);
    persistParticipantId(result.session.participantId);
    invalidateApiCache();
    setSession(result.session);
    return result;
  }, []);

  const register = useCallback(
    async (credentials: RegisterCredentials): Promise<LoginResult> => {
      const result = await registerAccount(credentials);
      if (!result.ok) return result;
      persistAuthSession(result.session);
      persistParticipantId(result.session.participantId);
      invalidateApiCache();
      setSession(result.session);
      return result;
    },
    [],
  );

  const logout = useCallback(() => {
    clearAuthSession();
    invalidateApiCache();
    setSession(null);
  }, []);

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
      invalidateApiCache();
      setSession(null);
    }, Math.max(0, expiresAt - Date.now()));

    return () => window.clearTimeout(timer);
  }, [session]);

  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      if (
        event.key !== AUTH_SESSION_STORAGE_KEY &&
        event.key !== "soc-arena.jwt-token"
      ) {
        return;
      }
      const next = readAuthSession();
      if (next) persistParticipantId(next.participantId);
      else invalidateApiCache();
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
      register,
      logout,
    }),
    [login, logout, register, session],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
