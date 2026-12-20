import {
  API_BASE_URL,
  AUTH_SESSION_STORAGE_KEY,
  AUTH_TOKEN_STORAGE_KEY,
  PARTICIPANT_STORAGE_KEY,
} from "@/lib/config";
import { describeErrorPayloadSafe, invalidateApiCache } from "@/services/apiClient";

export { AUTH_TOKEN_STORAGE_KEY };

export interface AuthUser {
  id: string;
  username: string;
  email: string;
  displayName: string;
  participantId: string;
}

export interface AuthSession {
  accessToken: string;
  expiresAt: string;
  user: AuthUser;
  /** @deprecated use user.participantId */
  participantId: string;
  /** @deprecated use user.displayName */
  teamName: string;
  signedInAt: string;
}

export interface LoginCredentials {
  login: string;
  password: string;
}

export interface RegisterCredentials {
  username: string;
  email: string;
  password: string;
  displayName?: string;
}

export type AuthResult =
  | { ok: true; session: AuthSession }
  | { ok: false; error: string };

export type LoginResult = AuthResult;
export type LoginCredentialsLegacy = LoginCredentials;

interface AuthApiResponse {
  access_token: string;
  token_type?: string;
  expires_at: string;
  user: {
    id: string;
    username: string;
    email: string;
    display_name?: string;
    displayName?: string;
    participant_id?: string;
    participantId?: string;
  };
}

function mapSession(payload: AuthApiResponse): AuthSession {
  const username = payload.user.username;
  const displayName =
    payload.user.display_name ||
    payload.user.displayName ||
    username;
  const participantId =
    payload.user.participant_id ||
    payload.user.participantId ||
    username;
  return {
    accessToken: payload.access_token,
    expiresAt: payload.expires_at,
    signedInAt: new Date().toISOString(),
    participantId,
    teamName: displayName,
    user: {
      id: payload.user.id,
      username,
      email: payload.user.email,
      displayName,
      participantId,
    },
  };
}

async function postAuth(path: string, body: unknown): Promise<AuthResult> {
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
      },
      body: JSON.stringify(body),
    });
    const text = await response.text();
    let payload: unknown = null;
    if (text) {
      try {
        payload = JSON.parse(text);
      } catch {
        payload = text;
      }
    }
    if (!response.ok) {
      return {
        ok: false,
        error:
          describeErrorPayloadSafe(payload) ??
          `Request failed with status ${response.status}.`,
      };
    }
    const session = mapSession(payload as AuthApiResponse);
    persistAuthSession(session);
    persistParticipantId(session.participantId);
    return { ok: true, session };
  } catch (error) {
    if (error instanceof TypeError) {
      return {
        ok: false,
        error: `Cannot reach the SOC Arena API at ${API_BASE_URL}.`,
      };
    }
    return {
      ok: false,
      error:
        error instanceof Error
          ? error.message
          : "Authentication failed.",
    };
  }
}

export async function loginWithPassword(
  credentials: LoginCredentials,
): Promise<AuthResult> {
  const login = credentials.login.trim();
  const password = credentials.password;
  if (!login) return { ok: false, error: "Enter your username or email." };
  if (!password || password.length < 8) {
    return { ok: false, error: "Password must be at least 8 characters." };
  }
  return postAuth("/api/auth/login", { login, password });
}

export async function registerAccount(
  credentials: RegisterCredentials,
): Promise<AuthResult> {
  const username = credentials.username.trim().toLowerCase();
  const email = credentials.email.trim().toLowerCase();
  const password = credentials.password;
  const displayName = credentials.displayName?.trim();

  if (!/^[a-z0-9][a-z0-9_-]{2,31}$/.test(username)) {
    return {
      ok: false,
      error:
        "Username must be 3–32 chars (lowercase letters, numbers, dashes, underscores).",
    };
  }
  if (!email.includes("@")) {
    return { ok: false, error: "Enter a valid email address." };
  }
  if (!password || password.length < 8) {
    return { ok: false, error: "Password must be at least 8 characters." };
  }

  return postAuth("/api/auth/register", {
    username,
    email,
    password,
    display_name: displayName || username,
  });
}

export function readAuthSession(): AuthSession | null {
  if (typeof window === "undefined") return null;
  try {
    const stored = window.localStorage.getItem(AUTH_SESSION_STORAGE_KEY);
    const token = window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY);
    if (!stored || !token) {
      clearAuthSession();
      return null;
    }

    const parsed = JSON.parse(stored) as Partial<AuthSession> & {
      accessToken?: string;
      user?: Partial<AuthUser>;
    };

    const accessToken = parsed.accessToken || token;
    const expiresAt = parsed.expiresAt;
    if (!accessToken || typeof expiresAt !== "string") {
      clearAuthSession();
      return null;
    }

    const expiresMs = Date.parse(expiresAt);
    if (!Number.isFinite(expiresMs) || expiresMs <= Date.now()) {
      clearAuthSession();
      return null;
    }

    const participantId =
      parsed.user?.participantId ||
      parsed.participantId ||
      "";
    if (!participantId) {
      clearAuthSession();
      return null;
    }

    const username = parsed.user?.username || participantId;
    const displayName =
      parsed.user?.displayName || parsed.teamName || username;
    const email = parsed.user?.email || "";
    const id = parsed.user?.id || username;

    return {
      accessToken,
      expiresAt,
      signedInAt:
        typeof parsed.signedInAt === "string"
          ? parsed.signedInAt
          : new Date().toISOString(),
      participantId,
      teamName: displayName,
      user: {
        id,
        username,
        email,
        displayName,
        participantId,
      },
    };
  } catch {
    return null;
  }
}

export function persistAuthSession(session: AuthSession): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(
      AUTH_SESSION_STORAGE_KEY,
      JSON.stringify(session),
    );
    window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, session.accessToken);
  } catch {
    // Storage may be unavailable (private mode).
  }
}

export function clearAuthSession(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(AUTH_SESSION_STORAGE_KEY);
    window.localStorage.removeItem(AUTH_TOKEN_STORAGE_KEY);
    window.localStorage.removeItem(PARTICIPANT_STORAGE_KEY);
  } catch {
    // Ignore storage failures.
  }
  invalidateApiCache();
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return (
      window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY) ||
      readAuthSession()?.accessToken ||
      null
    );
  } catch {
    return null;
  }
}

export function persistParticipantId(participantId: string): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(PARTICIPANT_STORAGE_KEY, participantId);
  } catch {
    // Ignore storage failures.
  }
}

export function readStoredParticipantId(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(PARTICIPANT_STORAGE_KEY);
  } catch {
    return null;
  }
}

/** Kept for older imports; JWT login no longer validates client-side keys. */
export function validateLoginCredentials(): LoginResult {
  return {
    ok: false,
    error: "Use username/email and password to sign in against the API.",
  };
}

export function normalizeParticipantId(value: string): string {
  return value.trim().toLowerCase();
}
