import {
  AUTH_SESSION_STORAGE_KEY,
  AUTH_SESSION_TTL_MS,
  PARTICIPANT_ACCESS_KEY,
  PARTICIPANT_ID_PATTERN,
  PARTICIPANT_STORAGE_KEY,
} from "@/lib/config";

export interface AuthSession {
  teamName: string;
  participantId: string;
  signedInAt: string;
  expiresAt: string;
}

export interface LoginCredentials {
  teamName: string;
  participantId: string;
  accessKey: string;
}

export type LoginResult =
  | { ok: true; session: AuthSession }
  | { ok: false; error: string };

export function normalizeParticipantId(value: string): string {
  return value.trim().toLowerCase();
}

export function validateLoginCredentials(
  credentials: LoginCredentials,
): LoginResult {
  const teamName = credentials.teamName.trim();
  const participantId = normalizeParticipantId(credentials.participantId);
  const accessKey = credentials.accessKey.trim();

  if (!teamName) {
    return { ok: false, error: "Enter a team name so the console can identify you." };
  }
  if (teamName.length > 60) {
    return { ok: false, error: "Team name must be 60 characters or fewer." };
  }
  if (!participantId) {
    return { ok: false, error: "Enter the participant ID issued for this event." };
  }
  if (!PARTICIPANT_ID_PATTERN.test(participantId)) {
    return {
      ok: false,
      error:
        "Participant ID must start with a letter or number and may contain lowercase letters, numbers, dashes, and underscores.",
    };
  }
  if (!accessKey) {
    return { ok: false, error: "Enter the access key provided by the event team." };
  }
  if (PARTICIPANT_ACCESS_KEY && accessKey !== PARTICIPANT_ACCESS_KEY) {
    return { ok: false, error: "That access key does not match this event." };
  }

  const now = Date.now();
  return {
    ok: true,
    session: {
      teamName,
      participantId,
      signedInAt: new Date(now).toISOString(),
      expiresAt: new Date(now + AUTH_SESSION_TTL_MS).toISOString(),
    },
  };
}

export function readAuthSession(): AuthSession | null {
  if (typeof window === "undefined") return null;
  try {
    const stored = window.localStorage.getItem(AUTH_SESSION_STORAGE_KEY);
    if (!stored) return null;

    const parsed = JSON.parse(stored) as Partial<AuthSession>;
    if (
      typeof parsed.teamName !== "string" ||
      typeof parsed.participantId !== "string" ||
      typeof parsed.expiresAt !== "string" ||
      !parsed.teamName.trim() ||
      !PARTICIPANT_ID_PATTERN.test(parsed.participantId)
    ) {
      clearAuthSession();
      return null;
    }

    const expiresAt = Date.parse(parsed.expiresAt);
    if (!Number.isFinite(expiresAt) || expiresAt <= Date.now()) {
      clearAuthSession();
      return null;
    }

    return {
      teamName: parsed.teamName,
      participantId: parsed.participantId,
      signedInAt:
        typeof parsed.signedInAt === "string"
          ? parsed.signedInAt
          : new Date().toISOString(),
      expiresAt: parsed.expiresAt,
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
  } catch {
    // Storage may be unavailable (private mode); the in-memory session still works.
  }
}

export function clearAuthSession(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(AUTH_SESSION_STORAGE_KEY);
  } catch {
    // Ignore storage failures.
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
