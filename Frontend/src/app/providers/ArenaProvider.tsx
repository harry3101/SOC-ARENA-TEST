import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";

import {
  ArenaContext,
  type ConnectionStatus,
  type HintResource,
  type SimulationAction,
  type StreamStatus,
} from "@/app/providers/arena-context";
import { useOps } from "@/app/providers/ops-context";
import { useAuth } from "@/app/providers/auth-context";
import { getAccessToken } from "@/features/auth/services/authService";
import {
  API_BASE_URL,
  PARTICIPANT_STORAGE_KEY,
  SCENARIO_ID,
} from "@/lib/config";
import { normalizeEvent, normalizeSimulation } from "@/lib/normalize";
import { phaseNumberFromId } from "@/lib/phaseId";
import { errorMessage, invalidateApiCache, isApiError } from "@/services/apiClient";
import { getEvents } from "@/features/events/services/eventService";
import { getProgress } from "@/features/progress/services/progressService";
import { getHints, getQuestions, submitAnswer as submitAnswerRequest } from "@/features/investigation/services/questionService";
import { getScenario } from "@/features/dashboard/services/scenarioService";
import { getLeaderboard } from "@/features/leaderboard/services/leaderboardService";
import {
  clearPhaseSubphaseCursors,
} from "@/features/arena/hooks/useSubphaseStream";
import {
  getSimulation,
  startSimulation as startSimulationRequest,
  stopSimulation as stopSimulationRequest,
} from "@/features/simulation/services/simulationService";
import type {
  AnswerValue,
  EventRecord,
  Hint,
  Leaderboard,
  LoadStatus,
  Progress,
  Question,
  Scenario,
  Simulation,
  SimulationMode,
} from "@/types/api";

function isConnectionFailure(error: unknown): boolean {
  return isApiError(error) && error.status === 0;
}

function eventTimestamp(event: EventRecord): number {
  const parsed = event.timestamp ? Date.parse(event.timestamp) : Number.NaN;
  return Number.isFinite(parsed) ? parsed : 0;
}

function compareEvents(left: EventRecord, right: EventRecord): number {
  const sequenceDifference = (left.sequence ?? 0) - (right.sequence ?? 0);
  if (sequenceDifference !== 0) return sequenceDifference;
  const timeDifference = eventTimestamp(left) - eventTimestamp(right);
  if (timeDifference !== 0) return timeDifference;
  return left.id.localeCompare(right.id);
}

const LOGS_STORAGE_PREFIX = "soc-arena.telemetry-cache";

function logsCacheKey(phaseNumber: number): string {
  return `${LOGS_STORAGE_PREFIX}.${SCENARIO_ID}.phase-${phaseNumber}`;
}

function readCachedPhaseLogs(phaseNumber: number): EventRecord[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(logsCacheKey(phaseNumber));
    if (!raw) return [];
    const parsed = JSON.parse(raw) as unknown;
    return Array.isArray(parsed) ? (parsed as EventRecord[]) : [];
  } catch {
    return [];
  }
}

function writeCachedPhaseLogs(phaseNumber: number, logs: EventRecord[]): void {
  if (typeof window === "undefined") return;
  try {
    // Keep cache compact and durable across refreshes / offline drops.
    window.localStorage.setItem(
      logsCacheKey(phaseNumber),
      JSON.stringify(logs.slice(-500)),
    );
  } catch {
    // Ignore storage quota / private-mode failures.
  }
}

function clearCachedPhaseLogs(phaseNumber: number): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(logsCacheKey(phaseNumber));
  } catch {
    // Ignore storage failures.
  }
}

function mergeEvents(
  existing: EventRecord[],
  incoming: EventRecord[],
): EventRecord[] {
  const byId = new Map<string, EventRecord>();
  for (const ev of existing) {
    if (ev?.id) byId.set(ev.id, ev);
  }
  for (const ev of incoming) {
    if (ev?.id) byId.set(ev.id, ev);
  }
  return Array.from(byId.values()).sort(compareEvents);
}

export const DEFAULT_PARTICIPANT_ID = "";

function persistParticipant(participantId: string): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(PARTICIPANT_STORAGE_KEY, participantId);
  } catch {
    // Storage may be unavailable (private mode); selection still works in memory.
  }
}

export function ArenaProvider({ children }: { children: ReactNode }) {
  const { session } = useAuth();
  const { state: opsState } = useOps();
  const activeOpsPhase = opsState.activePhase;
  const activeOpsPhaseStatus =
    opsState.phases[activeOpsPhase]?.status ?? "IDLE";
  const activeOpsPhaseStatusRef = useRef(activeOpsPhaseStatus);
  useEffect(() => {
    activeOpsPhaseStatusRef.current = activeOpsPhaseStatus;
  }, [activeOpsPhaseStatus]);
  const [participantId, setParticipantIdState] = useState<string>(
    () => session?.participantId ?? "",
  );

  const setParticipantId = useCallback((next: string) => {
    const normalized = next.trim().toLowerCase();
    if (!normalized) return;
    persistParticipant(normalized);
    setParticipantIdState((current) =>
      current === normalized ? current : normalized,
    );
  }, []);

  useEffect(() => {
    if (!session?.participantId) return;
    if (session.participantId !== participantId) {
      setParticipantId(session.participantId);
    }
  }, [participantId, session?.participantId, setParticipantId]);

  const [scenario, setScenario] = useState<Scenario | null>(null);
  const [scenarioStatus, setScenarioStatus] = useState<LoadStatus>("idle");
  const [scenarioError, setScenarioError] = useState<string | null>(null);

  const [questions, setQuestions] = useState<Question[]>([]);
  const [questionsStatus, setQuestionsStatus] = useState<LoadStatus>("idle");
  const [questionsError, setQuestionsError] = useState<string | null>(null);

  const [progress, setProgress] = useState<Progress | null>(null);
  const [progressStatus, setProgressStatus] = useState<LoadStatus>("idle");
  const [progressError, setProgressError] = useState<string | null>(null);

  const [events, setEvents] = useState<EventRecord[]>([]);
  const [eventsTotal, setEventsTotal] = useState(0);
  const [eventsStatus, setEventsStatus] = useState<LoadStatus>("idle");
  const [eventsError, setEventsError] = useState<string | null>(null);

  const [simulation, setSimulation] = useState<Simulation | null>(null);
  const [simulationStatus, setSimulationStatus] = useState<LoadStatus>("idle");
  const [simulationError, setSimulationError] = useState<string | null>(null);
  const [simulationReceivedAt, setSimulationReceivedAt] = useState<number | null>(
    null,
  );
  const [simulationAction, setSimulationAction] =
    useState<SimulationAction>("idle");

  const [leaderboard, setLeaderboard] = useState<Leaderboard | null>(null);
  const [leaderboardStatus, setLeaderboardStatus] = useState<LoadStatus>("idle");
  const [leaderboardError, setLeaderboardError] = useState<string | null>(null);

  const [streamStatus, setStreamStatus] = useState<StreamStatus>("connecting");
  const [streamError, setStreamError] = useState<string | null>(null);

  const [hintsByQuestion, setHintsByQuestion] = useState<
    Record<string, HintResource>
  >({});
  const [connectionStatus, setConnectionStatus] =
    useState<ConnectionStatus>("connecting");
  const [lastSyncedAt, setLastSyncedAt] = useState<Date | null>(null);

  const questionsRef = useRef<Question[]>([]);
  const progressRef = useRef<Progress | null>(null);
  const eventsStatusRef = useRef<LoadStatus>("idle");
  const liveEventIdsRef = useRef<Set<string>>(new Set());
  const previousRunIdRef = useRef<string | undefined>(undefined);
  const hintsCacheRef = useRef(new Map<string, Hint[]>());
  const hintsInflightRef = useRef(new Map<string, Promise<void>>());
  const connectionRef = useRef<ConnectionStatus>("connecting");

  useEffect(() => {
    questionsRef.current = questions;
  }, [questions]);

  useEffect(() => {
    progressRef.current = progress;
  }, [progress]);

  useEffect(() => {
    eventsStatusRef.current = eventsStatus;
  }, [eventsStatus]);

  const markOnline = useCallback(() => {
    if (connectionRef.current !== "online") {
      connectionRef.current = "online";
      setConnectionStatus("online");
    }
  }, []);

  const markConnectionFailure = useCallback((error: unknown) => {
    if (isConnectionFailure(error) && connectionRef.current !== "offline") {
      connectionRef.current = "offline";
      setConnectionStatus("offline");
    }
  }, []);

  const applySimulation = useCallback((next: Simulation) => {
    setSimulation(next);
    setSimulationStatus("ready");
    setSimulationError(null);
    setSimulationReceivedAt(Date.now());
  }, []);

  const loadScenario = useCallback(
    async (force = false) => {
      setScenarioStatus((current) => (current === "ready" ? current : "loading"));
      setScenarioError(null);
      try {
        const next = await getScenario(SCENARIO_ID, force);
        setScenario(next);
        setScenarioStatus("ready");
        markOnline();
      } catch (error) {
        markConnectionFailure(error);
        setScenarioError(errorMessage(error));
        setScenarioStatus("error");
      }
    },
    [markConnectionFailure, markOnline],
  );

  const loadQuestions = useCallback(
    async (force = false, silent = false) => {
      if (!silent || questionsRef.current.length === 0) {
        setQuestionsStatus((current) => (current === "ready" ? current : "loading"));
      }
      setQuestionsError(null);
      try {
        const next = await getQuestions(SCENARIO_ID, participantId, force);
        questionsRef.current = next;
        setQuestions(next);
        setQuestionsStatus("ready");
        setLastSyncedAt(new Date());
        markOnline();
      } catch (error) {
        markConnectionFailure(error);
        setQuestionsError(errorMessage(error));
        if (questionsRef.current.length === 0) setQuestionsStatus("error");
      }
    },
    [markConnectionFailure, markOnline, participantId],
  );

  const loadProgress = useCallback(
    async (force = false) => {
      if (!progressRef.current) setProgressStatus("loading");
      setProgressError(null);
      try {
        const next = await getProgress(
          SCENARIO_ID,
          participantId,
          questionsRef.current.length,
          force,
        );
        progressRef.current = next;
        setProgress(next);
        setProgressStatus("ready");
        setLastSyncedAt(new Date());
        markOnline();
      } catch (error) {
        markConnectionFailure(error);
        setProgressError(errorMessage(error));
        if (!progressRef.current) setProgressStatus("error");
      }
    },
    [markConnectionFailure, markOnline, participantId],
  );

  const loadSimulation = useCallback(
    async (force = false) => {
      setSimulationStatus((current) =>
        current === "ready" ? current : "loading",
      );
      setSimulationError(null);
      try {
        const next = await getSimulation(SCENARIO_ID, force);
        applySimulation(next);
        previousRunIdRef.current = next.runId;
        markOnline();
      } catch (error) {
        markConnectionFailure(error);
        setSimulationError(errorMessage(error));
        setSimulationStatus((current) =>
          current === "ready" ? current : "error",
        );
      }
    },
    [applySimulation, markConnectionFailure, markOnline],
  );

  const loadLeaderboard = useCallback(
    async (force = false) => {
      setLeaderboardStatus((current) =>
        current === "ready" ? current : "loading",
      );
      setLeaderboardError(null);
      try {
        const next = await getLeaderboard(SCENARIO_ID, participantId, force);
        setLeaderboard(next);
        setLeaderboardStatus("ready");
        markOnline();
      } catch (error) {
        markConnectionFailure(error);
        setLeaderboardError(errorMessage(error));
        setLeaderboardStatus((current) =>
          current === "ready" ? current : "error",
        );
      }
    },
    [markConnectionFailure, markOnline, participantId],
  );

  const refreshAll = useCallback(
    async (force = false) => {
      await Promise.allSettled([
        loadScenario(force),
        loadQuestions(force),
        loadProgress(force),
        loadSimulation(force),
        loadLeaderboard(force),
      ]);
    },
    [loadLeaderboard, loadProgress, loadQuestions, loadScenario, loadSimulation],
  );

  useEffect(() => {
    // Participant switches invalidate per-participant views. Clear cached
    // question/progress state before reloading so stale completion flags and
    // scores never flash for the newly selected analyst.
    questionsRef.current = [];
    progressRef.current = null;
    hintsCacheRef.current.clear();
    setQuestions([]);
    setProgress(null);
    setHintsByQuestion({});
    void refreshAll();
  }, [participantId, refreshAll]);

  const ensureEvents = useCallback(
    async (force = false) => {
      const isPhaseIdle = () => activeOpsPhaseStatusRef.current === "IDLE";
      // Never show or fetch telemetry logs until Ops Command starts the phase.
      if (isPhaseIdle()) {
        clearCachedPhaseLogs(activeOpsPhase);
        liveEventIdsRef.current = new Set();
        setEvents([]);
        setEventsTotal(0);
        setEventsError(null);
        eventsStatusRef.current = "ready";
        setEventsStatus("ready");
        return;
      }
      if (!force && eventsStatusRef.current === "ready") return;
      if (!force && eventsStatusRef.current === "loading") return;

      eventsStatusRef.current = "loading";
      setEventsStatus((current) => (current === "ready" ? current : "loading"));
      setEventsError(null);
      try {
        const next = await getEvents(SCENARIO_ID, force);
        // Guard against an in-flight response arriving after admin clicked Reset.
        if (isPhaseIdle()) {
          clearCachedPhaseLogs(activeOpsPhase);
          liveEventIdsRef.current = new Set();
          setEvents([]);
          setEventsTotal(0);
          eventsStatusRef.current = "ready";
          setEventsStatus("ready");
          return;
        }
        // Merge with existing/cached logs so a refresh, offline drop, or server
        // hiccup NEVER makes already-received telemetry disappear until Reset.
        const phaseIncoming = next.events.filter((event) => {
          const eventPhase = phaseNumberFromId(event.phaseId);
          return eventPhase == null || eventPhase === activeOpsPhase;
        });
        setEvents((current) => {
          const merged = mergeEvents(
            current.length > 0 ? current : readCachedPhaseLogs(activeOpsPhase),
            phaseIncoming,
          );
          liveEventIdsRef.current = new Set(merged.map((event) => event.id));
          setEventsTotal(merged.length);
          writeCachedPhaseLogs(activeOpsPhase, merged);
          return merged;
        });
        setEventsStatus("ready");
        eventsStatusRef.current = "ready";
        setLastSyncedAt(new Date());
        markOnline();
      } catch (error) {
        markConnectionFailure(error);
        setEventsError(errorMessage(error));
        // Keep already-cached logs visible while offline / reconnecting.
        setEvents((current) => {
          if (current.length > 0) return current;
          const cached = readCachedPhaseLogs(activeOpsPhase);
          if (cached.length > 0) {
            liveEventIdsRef.current = new Set(cached.map((e) => e.id));
            setEventsTotal(cached.length);
          }
          return cached;
        });
        setEventsStatus((current) => (current === "ready" ? current : "ready"));
        eventsStatusRef.current = "ready";
      }
    },
    [activeOpsPhase, markConnectionFailure, markOnline],
  );

  const appendLiveEvent = useCallback(
    (event: EventRecord) => {
      // Hold telemetry completely empty until admin clicks Start.
      if (activeOpsPhaseStatusRef.current === "IDLE") return;
      // Drop SSE frames from other ops phases so SIEM never mixes kill-chains.
      const eventPhase = phaseNumberFromId(event.phaseId);
      if (eventPhase != null && eventPhase !== activeOpsPhase) return;
      if (liveEventIdsRef.current.has(event.id)) return;
      liveEventIdsRef.current.add(event.id);
      setEvents((current) => {
        const next = mergeEvents(current, [event]);
        setEventsTotal(next.length);
        writeCachedPhaseLogs(activeOpsPhase, next);
        return next;
      });
      if (eventsStatusRef.current !== "ready") {
        eventsStatusRef.current = "ready";
        setEventsStatus("ready");
        setEventsError(null);
      }
    },
    [activeOpsPhase],
  );

  // Persist logs across refreshes/offline/pause/reconnect. Clear ONLY when
  // Ops Command resets the phase back to IDLE (or switches to a new phase).
  const prevOpsPhaseRef = useRef<number>(activeOpsPhase);
  useEffect(() => {
    activeOpsPhaseStatusRef.current = activeOpsPhaseStatus;
    const phaseChanged = prevOpsPhaseRef.current !== activeOpsPhase;
    prevOpsPhaseRef.current = activeOpsPhase;

    if (activeOpsPhaseStatus === "IDLE") {
      clearPhaseSubphaseCursors(activeOpsPhase);
      clearCachedPhaseLogs(activeOpsPhase);
      liveEventIdsRef.current = new Set();
      setEvents([]);
      setEventsTotal(0);
      eventsStatusRef.current = "ready";
      setEventsStatus("ready");
      setEventsError(null);
      return;
    }

    // Hydrate cached logs immediately so refresh/offline never flashes empty.
    const cached = readCachedPhaseLogs(activeOpsPhase);
    if (phaseChanged || liveEventIdsRef.current.size === 0) {
      liveEventIdsRef.current = new Set(cached.map((event) => event.id));
      setEvents(cached);
      setEventsTotal(cached.length);
      eventsStatusRef.current = cached.length > 0 ? "ready" : "idle";
      setEventsStatus(cached.length > 0 ? "ready" : "idle");
    }
    void ensureEvents(true);
  }, [activeOpsPhase, activeOpsPhaseStatus, ensureEvents]);

  const loadHints = useCallback(
    async (questionId: string, force = false) => {
      const cached = hintsCacheRef.current.get(questionId);
      if (cached && !force) {
        setHintsByQuestion((current) => ({
          ...current,
          [questionId]: { status: "ready", hints: cached, error: null },
        }));
        return;
      }

      const inflight = hintsInflightRef.current.get(questionId);
      if (inflight) return inflight;

      setHintsByQuestion((current) => ({
        ...current,
        [questionId]: {
          status: "loading",
          hints: cached ?? [],
          error: null,
        },
      }));

      const request = getHints(questionId, force)
        .then((hints) => {
          hintsCacheRef.current.set(questionId, hints);
          setHintsByQuestion((current) => ({
            ...current,
            [questionId]: { status: "ready", hints, error: null },
          }));
          markOnline();
        })
        .catch((error: unknown) => {
          markConnectionFailure(error);
          setHintsByQuestion((current) => ({
            ...current,
            [questionId]: {
              status: "error",
              hints: cached ?? [],
              error: errorMessage(error),
            },
          }));
        })
        .finally(() => {
          hintsInflightRef.current.delete(questionId);
        });

      hintsInflightRef.current.set(questionId, request);
      return request;
    },
    [markConnectionFailure, markOnline],
  );

  const submitAnswer = useCallback(
    async (questionId: string, answer: AnswerValue) => {
      const result = await submitAnswerRequest(
        questionId,
        answer,
        participantId,
      );
      await Promise.allSettled([
        loadQuestions(true, true),
        loadProgress(true),
        loadLeaderboard(true),
      ]);
      return result;
    },
    [loadLeaderboard, loadProgress, loadQuestions, participantId],
  );

  const startSimulation = useCallback(
    async (mode: SimulationMode) => {
      setSimulationAction("starting");
      setSimulationError(null);
      try {
        const next = await startSimulationRequest(SCENARIO_ID, mode);
        applySimulation(next);
        previousRunIdRef.current = next.runId;
        invalidateApiCache("/api/");

        liveEventIdsRef.current = new Set();
        setEvents([]);
        setEventsTotal(0);
        eventsStatusRef.current = "idle";
        setEventsStatus("idle");

        await Promise.allSettled([
          loadQuestions(true, true),
          loadProgress(true),
          loadLeaderboard(true),
          ensureEvents(true),
          loadScenario(true),
        ]);
        markOnline();
      } catch (error) {
        markConnectionFailure(error);
        const message = errorMessage(error);
        setSimulationError(message);
        setSimulationStatus((current) =>
          current === "ready" ? current : "error",
        );
        throw error;
      } finally {
        setSimulationAction("idle");
      }
    },
    [
      applySimulation,
      ensureEvents,
      loadLeaderboard,
      loadProgress,
      loadQuestions,
      loadScenario,
      markConnectionFailure,
      markOnline,
    ],
  );

  const stopSimulation = useCallback(async () => {
    setSimulationAction("stopping");
    setSimulationError(null);
    try {
      const next = await stopSimulationRequest(SCENARIO_ID);
      applySimulation(next);
      previousRunIdRef.current = next.runId;
      invalidateApiCache("/api/");
      markOnline();
    } catch (error) {
      markConnectionFailure(error);
      setSimulationError(errorMessage(error));
      throw error;
    } finally {
      setSimulationAction("idle");
    }
  }, [applySimulation, markConnectionFailure, markOnline]);

  // Live SSE subscription. The backend publishes simulation transitions,
  // synthetic events, and progress-change notifications.
  useEffect(() => {
    if (typeof EventSource === "undefined") {
      setStreamStatus("closed");
      setStreamError("This browser does not support Server-Sent Events.");
      return;
    }

    const token = getAccessToken();
    if (!token || !participantId) {
      setStreamStatus("closed");
      setStreamError("Sign in to open the live stream.");
      return;
    }

    const url = `${API_BASE_URL}/api/stream?scenario_id=${encodeURIComponent(
      SCENARIO_ID,
    )}&token=${encodeURIComponent(token)}`;
    const source = new EventSource(url);
    let disposed = false;

    source.onopen = () => {
      if (disposed) return;
      setStreamStatus("open");
      setStreamError(null);
      markOnline();
    };

    source.onerror = () => {
      if (disposed) return;
      setStreamStatus("reconnecting");
      setStreamError(
        `Live stream interrupted. Reconnecting to ${API_BASE_URL}; falling back to polling while disconnected.`,
      );
    };

    source.addEventListener("simulation", (rawEvent) => {
      const message = rawEvent as MessageEvent<string>;
      try {
        const parsed = normalizeSimulation(JSON.parse(message.data));
        if (!parsed) return;
        const runChanged =
          Boolean(previousRunIdRef.current) &&
          previousRunIdRef.current !== parsed.runId;
        previousRunIdRef.current = parsed.runId;
        applySimulation(parsed);
        markOnline();
        // Never wipe already-received logs on reconnect/run change; only merge
        // newly revealed server events (Reset clears logs via IDLE status).
        if (
          runChanged &&
          parsed.status === "running" &&
          activeOpsPhaseStatusRef.current !== "IDLE"
        ) {
          void ensureEvents(true);
        }
      } catch {
        // Malformed stream frames are ignored; REST polling remains available.
      }
    });

    source.addEventListener("event", (rawEvent) => {
      const message = rawEvent as MessageEvent<string>;
      try {
        const parsed = normalizeEvent(JSON.parse(message.data));
        if (parsed) appendLiveEvent(parsed);
        markOnline();
      } catch {
        // Ignore malformed frames.
      }
    });

    // Debounce + jitter progress refreshes so concurrent submissions from
    // dozens/hundreds of participants never create a request storm.
    let leaderboardTimer: number | null = null;
    let selfTimer: number | null = null;
    source.addEventListener("progress", (rawEvent) => {
      const message = rawEvent as MessageEvent<string>;
      let payload: Record<string, unknown> = {};
      try {
        payload = JSON.parse(message.data) as Record<string, unknown>;
      } catch {
        payload = {};
      }
      const action = typeof payload.action === "string" ? payload.action : "";
      const targetPid =
        typeof payload.participant_id === "string"
          ? payload.participant_id.trim().toLowerCase()
          : "";
      const isGlobalReset =
        action === "phase_reset" || action === "full_reset" || !targetPid;
      const isSelf = targetPid === participantId.trim().toLowerCase();

      if (isGlobalReset || isSelf) {
        if (selfTimer !== null) window.clearTimeout(selfTimer);
        selfTimer = window.setTimeout(() => {
          selfTimer = null;
          void loadProgress(true);
          void loadQuestions(true, true);
        }, isGlobalReset ? 250 + Math.floor(Math.random() * 600) : 150);
      }

      if (leaderboardTimer === null) {
        const jitterMs = isGlobalReset
          ? 300 + Math.floor(Math.random() * 700)
          : 2_000 + Math.floor(Math.random() * 2_000);
        leaderboardTimer = window.setTimeout(() => {
          leaderboardTimer = null;
          void loadLeaderboard(true);
        }, jitterMs);
      }
    });

    return () => {
      disposed = true;
      if (leaderboardTimer !== null) window.clearTimeout(leaderboardTimer);
      if (selfTimer !== null) window.clearTimeout(selfTimer);
      source.close();
    };
  }, [
    activeOpsPhase,
    appendLiveEvent,
    applySimulation,
    ensureEvents,
    loadLeaderboard,
    loadProgress,
    loadQuestions,
    markOnline,
    participantId,
  ]);

  // Light simulation clock sync with jitter so concurrent tabs never stampede.
  useEffect(() => {
    const baseMs = streamStatus === "open" ? 30_000 : 18_000;
    const intervalMs = baseMs + Math.floor(Math.random() * 6_000);
    const timer = window.setInterval(() => {
      if (document.hidden || (typeof navigator !== "undefined" && !navigator.onLine)) {
        return;
      }
      void loadSimulation(true);
    }, intervalMs);
    return () => window.clearInterval(timer);
  }, [loadSimulation, streamStatus]);

  // Jittered fallback polling only while SSE is disconnected (never wipes logs).
  useEffect(() => {
    if (streamStatus === "open") return;
    const intervalMs = 22_000 + Math.floor(Math.random() * 8_000);
    const timer = window.setInterval(() => {
      if (document.hidden || (typeof navigator !== "undefined" && !navigator.onLine)) {
        return;
      }
      void loadProgress(true);
      void loadQuestions(true, true);
      void loadLeaderboard(true);
      if (activeOpsPhaseStatusRef.current !== "IDLE") {
        void ensureEvents(true);
      }
    }, intervalMs);
    return () => window.clearInterval(timer);
  }, [
    ensureEvents,
    loadLeaderboard,
    loadProgress,
    loadQuestions,
    streamStatus,
  ]);

  const connectionError = useMemo(() => {
    if (connectionStatus !== "offline") return null;
    return (
      scenarioError ??
      simulationError ??
      progressError ??
      questionsError ??
      eventsError ??
      leaderboardError ??
      "The SOC Arena API is unreachable."
    );
  }, [
    connectionStatus,
    eventsError,
    leaderboardError,
    progressError,
    questionsError,
    scenarioError,
    simulationError,
  ]);

  const participants = useMemo(
    () => leaderboard?.entries ?? [],
    [leaderboard],
  );

  const value = useMemo(
    () => ({
      scenarioId: SCENARIO_ID,
      participantId,
      setParticipantId,
      participants,
      scenario,
      scenarioStatus,
      scenarioError,
      questions,
      questionsStatus,
      questionsError,
      progress,
      progressStatus,
      progressError,
      events,
      eventsTotal,
      eventsStatus,
      eventsError,
      hintsByQuestion,
      simulation,
      simulationStatus,
      simulationError,
      simulationReceivedAt,
      simulationAction,
      leaderboard,
      leaderboardStatus,
      leaderboardError,
      streamStatus,
      streamError,
      connectionStatus,
      connectionError,
      lastSyncedAt,
      refreshAll,
      refreshScenario: loadScenario,
      refreshQuestions: loadQuestions,
      refreshProgress: loadProgress,
      refreshSimulation: loadSimulation,
      refreshLeaderboard: loadLeaderboard,
      ensureEvents,
      loadHints,
      startSimulation,
      stopSimulation,
      submitAnswer,
    }),
    [
      connectionError,
      connectionStatus,
      ensureEvents,
      events,
      eventsError,
      eventsStatus,
      eventsTotal,
      hintsByQuestion,
      lastSyncedAt,
      leaderboard,
      leaderboardError,
      leaderboardStatus,
      loadHints,
      loadLeaderboard,
      loadProgress,
      loadQuestions,
      loadScenario,
      loadSimulation,
      participantId,
      participants,
      progress,
      progressError,
      progressStatus,
      questions,
      questionsError,
      questionsStatus,
      refreshAll,
      scenario,
      scenarioError,
      scenarioStatus,
      setParticipantId,
      simulation,
      simulationAction,
      simulationError,
      simulationReceivedAt,
      simulationStatus,
      startSimulation,
      stopSimulation,
      streamError,
      streamStatus,
      submitAnswer,
    ],
  );

  return <ArenaContext.Provider value={value}>{children}</ArenaContext.Provider>;
}
