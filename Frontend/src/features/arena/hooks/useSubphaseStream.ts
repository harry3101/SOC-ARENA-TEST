import { useEffect, useRef } from "react";

import { API_BASE_URL, SCENARIO_ID } from "@/lib/config";
import { normalizeEvent } from "@/lib/normalize";
import { phaseCodeFromNumber } from "@/lib/phaseId";
import type { EventRecord } from "@/types/api";

interface SubphaseMeta {
  order: number;
  phase_id: string;
  subphase_id: string;
  title: string;
  event_count: number;
  start?: string;
  end?: string;
  stream_url: string;
}

interface SubphasesResponse {
  scenario_id: string;
  phase_id: string;
  total_events: number;
  subphases: SubphaseMeta[];
}

interface SubphaseLogFrame {
  phase_id?: string;
  subphase_id?: string;
  emitted_event?: Record<string, unknown>;
  resumed?: boolean;
  sequence?: number;
  total_subphase_events?: number;
}

interface SubphaseDoneFrame {
  phase_id?: string;
  subphase_id?: string;
  skipped_empty_subphase?: boolean;
  resumed?: boolean;
  resumed_from?: string | null;
  last_event_id_found?: boolean;
  emitted_count?: number;
}

const LAST_ID_STORAGE_PREFIX = "soc-arena.subphase-last-id";
const RECONNECT_DELAY_MS = 1_500;

function readLastEventId(phaseId: string, subphaseId: string): string | null {
  try {
    return window.sessionStorage.getItem(
      `${LAST_ID_STORAGE_PREFIX}.${SCENARIO_ID}.${phaseId}.${subphaseId}`,
    );
  } catch {
    return null;
  }
}

function writeLastEventId(
  phaseId: string,
  subphaseId: string,
  eventId: string,
): void {
  try {
    window.sessionStorage.setItem(
      `${LAST_ID_STORAGE_PREFIX}.${SCENARIO_ID}.${phaseId}.${subphaseId}`,
      eventId,
    );
  } catch {
    // Ignore storage failures.
  }
}

export function clearPhaseSubphaseCursors(phaseNumber: number): void {
  const prefix = `${LAST_ID_STORAGE_PREFIX}.${SCENARIO_ID}.${phaseCodeFromNumber(
    phaseNumber,
  )}.`;
  try {
    const keys: string[] = [];
    for (let i = 0; i < window.sessionStorage.length; i += 1) {
      const key = window.sessionStorage.key(i);
      if (key && key.startsWith(prefix)) keys.push(key);
    }
    for (const key of keys) window.sessionStorage.removeItem(key);
  } catch {
    // Ignore storage failures.
  }
}

/**
 * Connects the Arena UI directly to v2.7's ordered subphase SSE endpoint:
 *   GET /api/stream/{phase_id}/{subphase_id}
 * Streams active subphases sequentially in canonical order and reconnects
 * cleanly using `last_event_id` (matching the server's Last-Event-ID resume).
 */
export function useSubphaseStream({
  enabled,
  phaseNumber,
  phaseStatus,
  delaySeconds = 10.5,
  onEvent,
}: {
  enabled: boolean;
  phaseNumber: number;
  phaseStatus: string;
  delaySeconds?: number;
  onEvent: (event: EventRecord) => void;
}) {
  const onEventRef = useRef(onEvent);
  useEffect(() => {
    onEventRef.current = onEvent;
  }, [onEvent]);

  useEffect(() => {
    if (!enabled) return;
    if (typeof EventSource === "undefined") return;
    if (SCENARIO_ID !== "SOC-IDS-001") return;
    if (phaseStatus === "IDLE" || phaseStatus === "PAUSED") return;

    const phaseId = phaseCodeFromNumber(phaseNumber);
    const delay = phaseStatus === "COMPLETED" ? 0.05 : delaySeconds;
    let disposed = false;
    let activeSource: EventSource | null = null;
    let reconnectTimer: number | null = null;
    let subphases: SubphaseMeta[] = [];
    let currentIndex = 0;

    function clearTimers() {
      if (reconnectTimer !== null) {
        window.clearTimeout(reconnectTimer);
        reconnectTimer = null;
      }
      if (activeSource) {
        activeSource.close();
        activeSource = null;
      }
    }

    function openSubphase(index: number) {
      if (disposed || index >= subphases.length) return;
      currentIndex = index;
      const meta = subphases[index];
      const lastSeen = readLastEventId(phaseId, meta.subphase_id);
      const params = new URLSearchParams({
        scenario_id: SCENARIO_ID,
        delay: String(delay),
      });
      if (lastSeen) {
        params.set("last_event_id", lastSeen);
      }

      const url = `${API_BASE_URL}/api/stream/${encodeURIComponent(
        phaseId,
      )}/${encodeURIComponent(meta.subphase_id)}?${params.toString()}`;

      const source = new EventSource(url);
      activeSource = source;

      source.addEventListener("log", (rawEvent) => {
        if (disposed) return;
        const message = rawEvent as MessageEvent<string>;
        try {
          const payload = JSON.parse(message.data) as SubphaseLogFrame;
          const raw = payload.emitted_event;
          if (!raw) return;
          const eventId = String(
            message.lastEventId || raw.event_id || raw.id || "",
          );
          if (eventId) {
            writeLastEventId(phaseId, meta.subphase_id, eventId);
          }
          const normalized = normalizeEvent({
            ...raw,
            id: eventId || raw.id || raw.event_id,
            event_id: eventId || raw.event_id || raw.id,
            phase_id: payload.phase_id ?? phaseId,
            subphase_id: payload.subphase_id ?? meta.subphase_id,
            subphase_title: meta.title,
            sequence: payload.sequence ?? raw.sequence,
          });
          if (normalized) onEventRef.current(normalized);
        } catch {
          // Ignore malformed frames; stream continues cleanly.
        }
      });

      source.addEventListener("done", (rawEvent) => {
        if (disposed) return;
        try {
          const message = rawEvent as MessageEvent<string>;
          JSON.parse(message.data) as SubphaseDoneFrame;
        } catch {
          // Ignore malformed done payload.
        }
        source.close();
        if (activeSource === source) activeSource = null;
        openSubphase(index + 1);
      });

      source.onerror = () => {
        if (disposed) return;
        source.close();
        if (activeSource === source) activeSource = null;
        if (reconnectTimer !== null) window.clearTimeout(reconnectTimer);
        reconnectTimer = window.setTimeout(() => {
          openSubphase(currentIndex);
        }, RECONNECT_DELAY_MS);
      };
    }

    const controller = new AbortController();
    void (async () => {
      try {
        const res = await fetch(
          `${API_BASE_URL}/api/stream/${encodeURIComponent(
            phaseId,
          )}/subphases?scenario_id=${encodeURIComponent(SCENARIO_ID)}`,
          { signal: controller.signal },
        );
        if (!res.ok || disposed) return;
        const data = (await res.json()) as SubphasesResponse;
        subphases = Array.isArray(data.subphases) ? data.subphases : [];
        if (subphases.length > 0 && !disposed) {
          openSubphase(0);
        }
      } catch {
        // Fallback /api/stream + polling remain active if fetch fails.
      }
    })();

    return () => {
      disposed = true;
      controller.abort();
      clearTimers();
    };
  }, [delaySeconds, enabled, phaseNumber, phaseStatus]);
}
