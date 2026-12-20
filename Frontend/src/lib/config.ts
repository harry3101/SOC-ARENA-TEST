const rawBaseUrl = import.meta.env.VITE_API_BASE_URL as string | undefined;

// Empty string = same-origin (Vite proxies /api → backend). Useful for ngrok.
export const API_BASE_URL = (
  rawBaseUrl === undefined ? "http://localhost:8000" : rawBaseUrl.trim()
).replace(/\/+$/, "");


export const SCENARIO_ID =
  (import.meta.env.VITE_SCENARIO_ID as string | undefined)?.trim() ||
  "SOC-TEST-001";

export const API_TIMEOUT_MS = 20_000;
export const GET_CACHE_TTL_MS = 15_000;
export const EVENT_PAGE_SIZE = 25;

export const PARTICIPANT_STORAGE_KEY = "soc-arena.participant-id";
export const AUTH_SESSION_STORAGE_KEY = "soc-arena.auth-session";
export const AUTH_TOKEN_STORAGE_KEY = "soc-arena.jwt-token";
export const AUTH_SESSION_TTL_MS = 24 * 60 * 60 * 1000;
export const PARTICIPANT_ID_PATTERN = /^[a-z0-9][a-z0-9_-]{0,63}$/;

/** Cache key for ops state; authoritative source is `/api/ops/*` + SSE. */
export const OPS_STATE_STORAGE_KEY = "soc-arena.ops-state";
export const OPS_CHANNEL_NAME = "soc-arena.ops-command";
export const OPS_UNLOCK_STORAGE_KEY = "soc-arena.ops-unlocked";

/** Local admin/support roster. The backend has no team-management endpoint. */
export const ADMIN_TEAM_STORAGE_KEY = "soc-arena.admin-team";

/**
 * Client-side guard for the hidden operations route. This is not backend
 * authentication; set VITE_OPS_ACCESS_KEY in deployment to replace the local
 * default.
 */
export const OPS_ACCESS_KEY =
  (import.meta.env.VITE_OPS_ACCESS_KEY as string | undefined)?.trim() ||
  "ops-command";

/**
 * Optional shared event access key. This is a client-side gate only: the
 * backend has no auth endpoint, so this value is visible in the built bundle.
 * Leave it empty for local/demo events that accept any non-empty access key.
 */
export const PARTICIPANT_ACCESS_KEY =
  (import.meta.env.VITE_PARTICIPANT_ACCESS_KEY as string | undefined)?.trim() ?? "";
