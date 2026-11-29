export type UnknownRecord = Record<string, unknown>;

export function isRecord(value: unknown): value is UnknownRecord {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}

export function asRecord(value: unknown): UnknownRecord {
  return isRecord(value) ? value : {};
}

export function pickString(
  source: UnknownRecord,
  keys: string[],
): string | undefined {
  for (const key of keys) {
    const value = source[key];
    if (typeof value === "string" && value.trim()) return value.trim();
    if (typeof value === "number" && Number.isFinite(value)) return String(value);
  }
  return undefined;
}

export function pickNumber(
  source: UnknownRecord,
  keys: string[],
  fallback = 0,
): number {
  for (const key of keys) {
    const value = source[key];
    if (typeof value === "number" && Number.isFinite(value)) return value;
    if (typeof value === "string" && value.trim()) {
      const parsed = Number(value);
      if (Number.isFinite(parsed)) return parsed;
    }
  }
  return fallback;
}

export function pickBoolean(
  source: UnknownRecord,
  keys: string[],
): boolean | undefined {
  for (const key of keys) {
    const value = source[key];
    if (typeof value === "boolean") return value;
    if (typeof value === "string") {
      const normalized = value.trim().toLowerCase();
      if (["true", "yes", "1", "completed", "correct", "solved"].includes(normalized)) {
        return true;
      }
      if (["false", "no", "0", "pending", "incorrect", "unsolved"].includes(normalized)) {
        return false;
      }
    }
    if (typeof value === "number") return value !== 0;
  }
  return undefined;
}

export function unwrapList(
  payload: unknown,
  keys: string[],
): { items: unknown[]; total?: number } {
  if (Array.isArray(payload)) {
    return { items: payload };
  }

  const record = asRecord(payload);
  for (const key of keys) {
    const candidate = record[key];
    if (Array.isArray(candidate)) {
      return {
        items: candidate,
        total: pickNumber(record, ["total", "count", "total_count"], candidate.length),
      };
    }
  }

  if (Array.isArray(record.data)) {
    return {
      items: record.data,
      total: pickNumber(record, ["total", "count", "total_count"], record.data.length),
    };
  }

  return { items: [] };
}

export function unwrapObject(payload: unknown, keys: string[]): UnknownRecord {
  const record = asRecord(payload);
  for (const key of keys) {
    const candidate = record[key];
    if (isRecord(candidate)) return candidate;
  }
  return record;
}

export function pickStringList(source: UnknownRecord, keys: string[]): string[] {
  for (const key of keys) {
    const value = source[key];
    if (Array.isArray(value)) {
      return value
        .map((item) => (typeof item === "string" ? item.trim() : ""))
        .filter(Boolean);
    }
  }
  return [];
}

export function pickNullableNumber(
  source: UnknownRecord,
  keys: string[],
): number | null {
  for (const key of keys) {
    const value = source[key];
    if (typeof value === "number" && Number.isFinite(value)) return value;
    if (typeof value === "string" && value.trim()) {
      const parsed = Number(value);
      if (Number.isFinite(parsed)) return parsed;
    }
  }
  return null;
}
