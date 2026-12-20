const SENSITIVE_KEY_PATTERNS = [
  /^answer$/i,
  /^answer[_-]?key$/i,
  /^answers?[_-]?hash$/i,
  /^correct([_-]?answer)?$/i,
  /^is[_-]?correct$/i,
  /^expected([_-]?answer)?$/i,
  /^solution([_-]?key)?$/i,
  /^ground[_-]?truth$/i,
  /^labels?$/i,
  /^label[_-]?name$/i,
  /^classification$/i,
  /^traffic[_-]?class$/i,
  /suspicion/i,
  /suspicious/i,
  /malicious/i,
  /^analyst([_-].*)?$/i,
  /^conclusion$/i,
  /^verdict$/i,
  /^rationale$/i,
  /^explanation$/i,
  /^hidden$/i,
  /^hidden([_-].*)?$/i,
  /^is[_-]?hidden$/i,
  /^internal([_-].*)?$/i,
  /^private([_-].*)?$/i,
  /^answer[_-]?schema$/i,
];

/**
 * Defense-in-depth: the backend owns the event payload, but the frontend must
 * never render answer keys, analyst conclusions, suspicion labels, or hidden
 * metadata if a response ever includes them.
 */
export function sanitizeForDisplay(value: unknown): unknown {
  if (Array.isArray(value)) {
    return value.map(sanitizeForDisplay);
  }

  if (value && typeof value === "object") {
    const output: Record<string, unknown> = {};
    for (const [key, child] of Object.entries(value as Record<string, unknown>)) {
      if (SENSITIVE_KEY_PATTERNS.some((pattern) => pattern.test(key))) {
        continue;
      }
      const sanitizedChild = sanitizeForDisplay(child);
      const childWasPopulated =
        child !== null &&
        typeof child === "object" &&
        Object.keys(child as Record<string, unknown>).length > 0;
      const childBecameEmpty =
        sanitizedChild !== null &&
        typeof sanitizedChild === "object" &&
        Object.keys(sanitizedChild as Record<string, unknown>).length === 0;
      if (childWasPopulated && childBecameEmpty) {
        continue;
      }
      output[key] = sanitizedChild;
    }
    return output;
  }

  return value;
}

export function sanitizeRecord(
  value: Record<string, unknown>,
): Record<string, unknown> {
  return sanitizeForDisplay(value) as Record<string, unknown>;
}
