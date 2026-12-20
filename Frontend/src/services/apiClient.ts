import {
  API_BASE_URL,
  API_TIMEOUT_MS,
  AUTH_SESSION_STORAGE_KEY,
  AUTH_TOKEN_STORAGE_KEY,
  GET_CACHE_TTL_MS,
  PARTICIPANT_STORAGE_KEY,
} from "@/lib/config";

export class ApiError extends Error {
  readonly status: number;
  readonly payload: unknown;

  constructor(message: string, status: number, payload?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.payload = payload;
  }
}

const getCache = new Map<string, { expiresAt: number; value: unknown }>();
const inflightGets = new Map<string, Promise<unknown>>();

export function describeErrorPayloadSafe(payload: unknown): string | null {
  if (!payload) return null;
  if (typeof payload === "string") return payload;
  if (typeof payload === "object") {
    const record = payload as Record<string, unknown>;
    const detail = record.detail ?? record.message ?? record.error;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail
        .map((item) => {
          if (typeof item === "string") return item;
          if (item && typeof item === "object") {
            const entry = item as Record<string, unknown>;
            const message = entry.msg ?? entry.message ?? entry.detail;
            if (typeof message === "string") return message;
          }
          return JSON.stringify(item);
        })
        .join("; ");
    }
    try {
      return JSON.stringify(payload);
    } catch {
      return null;
    }
  }
  return null;
}

function readBearerToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

function clearLocalAuthOnUnauthorized(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(AUTH_TOKEN_STORAGE_KEY);
    window.localStorage.removeItem(AUTH_SESSION_STORAGE_KEY);
    window.localStorage.removeItem(PARTICIPANT_STORAGE_KEY);
  } catch {
    // Ignore storage failures.
  }
  getCache.clear();
}

async function parseBody(response: Response): Promise<unknown> {
  const text = await response.text();
  if (!text) return null;
  try {
    return JSON.parse(text) as unknown;
  } catch {
    return text;
  }
}

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), API_TIMEOUT_MS);
  const token = readBearerToken();

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: {
        Accept: "application/json",
        ...(init?.body ? { "Content-Type": "application/json" } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...init?.headers,
      },
      signal: controller.signal,
    });

    const payload = await parseBody(response);

    if (response.status === 401) {
      clearLocalAuthOnUnauthorized();
      throw new ApiError(
        describeErrorPayloadSafe(payload) ?? "Not authenticated",
        401,
        payload,
      );
    }

    if (!response.ok) {
      throw new ApiError(
        describeErrorPayloadSafe(payload) ??
          `Request failed with status ${response.status}.`,
        response.status,
        payload,
      );
    }

    return payload as T;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError(
        `The SOC Arena API did not respond within ${Math.round(
          API_TIMEOUT_MS / 1000,
        )} seconds.`,
        0,
      );
    }
    if (error instanceof TypeError) {
      throw new ApiError(
        `Cannot reach the SOC Arena API at ${API_BASE_URL}. Confirm the FastAPI backend is running and that CORS allows this origin.`,
        0,
      );
    }
    throw error;
  } finally {
    window.clearTimeout(timeout);
  }
}

export interface GetOptions {
  force?: boolean;
  ttlMs?: number;
}

export async function apiGet<T>(
  path: string,
  options: GetOptions = {},
): Promise<T> {
  const { force = false, ttlMs = GET_CACHE_TTL_MS } = options;
  const cached = getCache.get(path);
  if (!force && cached && cached.expiresAt > Date.now()) {
    return cached.value as T;
  }

  const inflight = inflightGets.get(path);
  if (inflight) return inflight as Promise<T>;

  const request = fetchJson<T>(path)
    .then((value) => {
      getCache.set(path, { value, expiresAt: Date.now() + ttlMs });
      return value;
    })
    .finally(() => {
      inflightGets.delete(path);
    });

  inflightGets.set(path, request);
  return request;
}

export async function apiPost<T>(path: string, body?: unknown): Promise<T> {
  return fetchJson<T>(path, {
    method: "POST",
    body: body === undefined ? undefined : JSON.stringify(body),
  });
}

export async function apiPut<T>(path: string, body?: unknown): Promise<T> {
  return fetchJson<T>(path, {
    method: "PUT",
    body: body === undefined ? undefined : JSON.stringify(body),
  });
}

export function invalidateApiCache(pathPrefix?: string) {
  if (!pathPrefix) {
    getCache.clear();
    return;
  }
  for (const key of getCache.keys()) {
    if (key.startsWith(pathPrefix)) getCache.delete(key);
  }
}

export function isApiError(error: unknown): error is ApiError {
  return error instanceof ApiError;
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error) return error.message;
  return "An unexpected error occurred while contacting the SOC Arena API.";
}
