import { apiGet } from "@/services/apiClient";
import { normalizeEvent, normalizeEvents } from "@/lib/normalize";
import type { EventRecord } from "@/types/api";

/** Pull the full kill-chain catalog (all phases), not just the first page. */
const EVENTS_FETCH_LIMIT = 500;

export async function getEvents(
  scenarioId: string,
  force = false,
): Promise<{ events: EventRecord[]; total: number }> {
  const query = new URLSearchParams({
    scenario_id: scenarioId,
    limit: String(EVENTS_FETCH_LIMIT),
    offset: "0",
  });
  const payload = await apiGet<unknown>(`/api/events?${query.toString()}`, {
    force,
  });
  return normalizeEvents(payload);
}

export async function getEvent(
  eventId: string,
  force = false,
): Promise<EventRecord> {
  const payload = await apiGet<unknown>(
    `/api/events/${encodeURIComponent(eventId)}`,
    { force },
  );
  const normalized = normalizeEvent(payload);
  if (!normalized) {
    throw new Error("The backend returned an unreadable event payload.");
  }
  return normalized;
}
