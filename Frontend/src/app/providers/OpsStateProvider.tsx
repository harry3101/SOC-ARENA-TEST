import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";

import {
  OpsContext,
  type OpsContextValue,
  type WelcomeGateOptions,
} from "@/app/providers/ops-context";
import {
  API_BASE_URL,
  OPS_CHANNEL_NAME,
  OPS_STATE_STORAGE_KEY,
  SCENARIO_ID,
} from "@/lib/config";
import {
  PLANNED_PHASES,
  hydratePlannedPhases,
  plannedPhase,
  plannedPhaseDuration,
  subscribePlannedPhases,
} from "@/features/ops/data/plannedPhases";
import {
  applyOpsPhaseAction,
  fetchOpsState,
  resetOpsState,
  setOpsFinishGate,
  setOpsGlobalLock,
  setOpsParticipantBlock,
  setOpsWelcomeGate,
} from "@/features/ops/services/opsService";
import type {
  FinishGateState,
  OpsState,
  ParticipantOverride,
  PhaseRuntime,
  PhaseStatus,
  WelcomeGateState,
} from "@/features/ops/types";
import { isApiError } from "@/services/apiClient";

const PHASE_STATUSES: PhaseStatus[] = [
  "IDLE",
  "RUNNING",
  "PAUSED",
  "COMPLETED",
];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function createDefaultPhases(): Record<number, PhaseRuntime> {
  return Object.fromEntries(
    PLANNED_PHASES.map((phase) => [
      phase.id,
      {
        status: "IDLE" as PhaseStatus,
        remainingSeconds: phase.durationSeconds,
        updatedAt: Date.now(),
      },
    ]),
  );
}

function createDefaultWelcomeGate(): WelcomeGateState {
  return {
    enabled: false,
    startsAt: null,
  };
}

function normalizeWelcomeGate(payload: unknown): WelcomeGateState {
  if (!isRecord(payload)) return createDefaultWelcomeGate();
  const enabled = payload.enabled === true;
  const rawStartsAt = payload.startsAt ?? payload.starts_at;
  let startsAt: number | null = null;
  if (
    typeof rawStartsAt === "number" &&
    Number.isFinite(rawStartsAt) &&
    rawStartsAt > 0
  ) {
    startsAt = Math.floor(rawStartsAt);
  }
  return { enabled, startsAt };
}

function createDefaultFinishGate(): FinishGateState {
  return {
    enabled: false,
    finishedAt: null,
    reportFile: null,
    participantCount: 0,
  };
}

function normalizeFinishGate(payload: unknown): FinishGateState {
  if (!isRecord(payload)) return createDefaultFinishGate();
  const enabled = payload.enabled === true;
  const rawFinishedAt = payload.finishedAt ?? payload.finished_at;
  const finishedAt =
    typeof rawFinishedAt === "number" &&
    Number.isFinite(rawFinishedAt) &&
    rawFinishedAt > 0
      ? Math.floor(rawFinishedAt)
      : null;
  const rawReportFile = payload.reportFile ?? payload.report_file;
  const reportFile =
    typeof rawReportFile === "string" && rawReportFile.trim()
      ? rawReportFile.trim()
      : null;
  const rawCount = payload.participantCount ?? payload.participant_count;
  const participantCount =
    typeof rawCount === "number" && Number.isFinite(rawCount) && rawCount > 0
      ? Math.floor(rawCount)
      : 0;
  return { enabled, finishedAt, reportFile, participantCount };
}

function createDefaultState(): OpsState {
  return {
    version: 1,
    revision: 1,
    updatedAt: Date.now(),
    activePhase: 1,
    globalLocked: false,
    lockedPhase: null,
    welcomeGate: createDefaultWelcomeGate(),
    finishGate: createDefaultFinishGate(),
    sessionEpoch: 2,
    phases: createDefaultPhases(),
    participantOverrides: {},
  };
}

function normalizePhaseRuntime(
  payload: unknown,
  fallback: PhaseRuntime,
): PhaseRuntime {
  if (!isRecord(payload)) return fallback;

  const status =
    typeof payload.status === "string" &&
    PHASE_STATUSES.includes(payload.status as PhaseStatus)
      ? (payload.status as PhaseStatus)
      : fallback.status;
  const remainingSeconds =
    typeof payload.remainingSeconds === "number" &&
    Number.isFinite(payload.remainingSeconds)
      ? Math.max(0, payload.remainingSeconds)
      : fallback.remainingSeconds;
  const updatedAt =
    typeof payload.updatedAt === "number" && Number.isFinite(payload.updatedAt)
      ? payload.updatedAt
      : fallback.updatedAt;

  return { status, remainingSeconds, updatedAt };
}

function normalizeParticipantOverride(
  payload: Record<string, unknown>,
): ParticipantOverride {
  const accountStatus =
    payload.accountStatus === "BLOCKED" || payload.accountStatus === "ACTIVE"
      ? payload.accountStatus
      : undefined;

  return {
    accountStatus,
    role: typeof payload.role === "string" ? payload.role : undefined,
    email: typeof payload.email === "string" ? payload.email : undefined,
    teamName:
      typeof payload.teamName === "string" ? payload.teamName : undefined,
    addedAt: typeof payload.addedAt === "string" ? payload.addedAt : undefined,
  };
}

function normalizeState(payload: unknown): OpsState {
  const fallback = createDefaultState();
  if (!isRecord(payload)) return fallback;

  const activePhase =
    typeof payload.activePhase === "number" &&
    Number.isInteger(payload.activePhase) &&
    payload.activePhase >= 1 &&
    payload.activePhase <= PLANNED_PHASES.length
      ? payload.activePhase
      : fallback.activePhase;

  const phaseSource = isRecord(payload.phases) ? payload.phases : {};
  const phases = Object.fromEntries(
    PLANNED_PHASES.map((phase) => [
      phase.id,
      normalizePhaseRuntime(
        phaseSource[String(phase.id)] ?? phaseSource[phase.id],
        fallback.phases[phase.id],
      ),
    ]),
  ) as Record<number, PhaseRuntime>;

  const overrides: Record<string, ParticipantOverride> = {};
  if (isRecord(payload.participantOverrides)) {
    for (const [participantId, raw] of Object.entries(
      payload.participantOverrides,
    )) {
      if (!isRecord(raw)) continue;
      overrides[participantId] = normalizeParticipantOverride(raw);
    }
  }

  const lockedPhase =
    typeof payload.lockedPhase === "number" &&
    Number.isInteger(payload.lockedPhase) &&
    payload.lockedPhase >= 1 &&
    payload.lockedPhase <= PLANNED_PHASES.length
      ? payload.lockedPhase
      : null;

  return {
    version: 1,
    revision:
      typeof payload.revision === "number" && payload.revision >= 0
        ? Math.floor(payload.revision)
        : fallback.revision,
    updatedAt:
      typeof payload.updatedAt === "number" &&
      Number.isFinite(payload.updatedAt)
        ? payload.updatedAt
        : fallback.updatedAt,
    activePhase,
    globalLocked: payload.globalLocked === true,
    lockedPhase,
    welcomeGate: normalizeWelcomeGate(
      payload.welcomeGate ?? payload.welcome_gate,
    ),
    finishGate: normalizeFinishGate(
      payload.finishGate ?? payload.finish_gate,
    ),
    sessionEpoch:
      typeof payload.sessionEpoch === "number" &&
      Number.isFinite(payload.sessionEpoch)
        ? Math.max(2, Math.floor(payload.sessionEpoch))
        : 2,
    phases,
    participantOverrides: overrides,
  };
}

function readStoredState(): OpsState {
  if (typeof window === "undefined") return createDefaultState();
  try {
    const raw = window.localStorage.getItem(OPS_STATE_STORAGE_KEY);
    if (!raw) return createDefaultState();
    return normalizeState(JSON.parse(raw));
  } catch {
    return createDefaultState();
  }
}

function persistState(state: OpsState): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(OPS_STATE_STORAGE_KEY, JSON.stringify(state));
  } catch {
    // BroadcastChannel still syncs same-origin tabs when storage is blocked.
  }
}

function remainingAt(runtime: PhaseRuntime, now: number): number {
  if (runtime.status !== "RUNNING") return Math.max(0, runtime.remainingSeconds);
  return Math.max(
    0,
    runtime.remainingSeconds - (now - runtime.updatedAt) / 1000,
  );
}

export function OpsStateProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<OpsState>(readStoredState);
  const [backendSync, setBackendSync] = useState(false);
  const [gateNow, setGateNow] = useState(() => Date.now());
  const stateRef = useRef(state);
  const channelRef = useRef<BroadcastChannel | null>(null);
  const scenarioId = SCENARIO_ID;

  // Lightweight 1s tick only while a timed welcome countdown is running so
  // login opens automatically the instant Date.now() >= startsAt.
  useEffect(() => {
    if (!state.welcomeGate.enabled || state.welcomeGate.startsAt == null) {
      return;
    }
    setGateNow(Date.now());
    const timer = window.setInterval(() => {
      setGateNow(Date.now());
    }, 1000);
    return () => window.clearInterval(timer);
  }, [state.welcomeGate.enabled, state.welcomeGate.startsAt]);

  const welcomeGateActive =
    state.welcomeGate.enabled &&
    (state.welcomeGate.startsAt == null ||
      gateNow < state.welcomeGate.startsAt);

  const finishGateActive = state.finishGate.enabled;

  useEffect(() => {
    stateRef.current = state;
  }, [state]);

  const adoptAuthoritative = useCallback((incoming: unknown) => {
    const next = normalizeState(incoming);
    stateRef.current = next;
    setState(next);
    persistState(next);
    channelRef.current?.postMessage(next);
  }, []);

  const applyExternal = useCallback((incoming: unknown) => {
    const next = normalizeState(incoming);
    if (next.revision < stateRef.current.revision) return;
    if (
      next.revision === stateRef.current.revision &&
      next.updatedAt <= stateRef.current.updatedAt
    ) {
      return;
    }
    stateRef.current = next;
    setState(next);
    persistState(next);
  }, []);

  useEffect(() => {
    if (typeof BroadcastChannel === "undefined") return;
    const channel = new BroadcastChannel(OPS_CHANNEL_NAME);
    channelRef.current = channel;
    channel.onmessage = (event: MessageEvent<unknown>) => {
      applyExternal(event.data);
    };
    return () => {
      channel.close();
      channelRef.current = null;
    };
  }, [applyExternal]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const onStorage = (event: StorageEvent) => {
      if (event.key !== OPS_STATE_STORAGE_KEY || !event.newValue) return;
      try {
        applyExternal(JSON.parse(event.newValue));
      } catch {
        // Ignore malformed cross-tab writes.
      }
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, [applyExternal]);

  // Hydrate Nagasai/Pratiksha phase intelligence (storyline + objectives).
  const [phasePlanRevision, setPhasePlanRevision] = useState(0);
  useEffect(() => {
    const unsubscribe = subscribePlannedPhases(() => {
      setPhasePlanRevision((value) => value + 1);
    });
    void hydratePlannedPhases(scenarioId).catch(() => {
      // Keep fallback IDS storyline if API is briefly unavailable.
    });
    return unsubscribe;
  }, [scenarioId]);

  // Hydrate from backend on mount (authoritative across ports/browsers).
  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        const remote = await fetchOpsState(scenarioId);
        if (cancelled) return;
        adoptAuthoritative(remote);
        setBackendSync(true);
      } catch (error) {
        if (cancelled) return;
        setBackendSync(false);
        if (!(isApiError(error) && error.status === 0)) {
          // Keep local cache when API is briefly unavailable.
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [adoptAuthoritative, scenarioId]);

  // Live ops SSE — works for both /arena and /ops-command.
  useEffect(() => {
    if (typeof EventSource === "undefined") return;
    const token =
      typeof window !== "undefined"
        ? window.localStorage.getItem("soc-arena.jwt-token")
        : null;
    const tokenQuery = token ? `&token=${encodeURIComponent(token)}` : "";
    const url = `${API_BASE_URL}/api/stream?scenario_id=${encodeURIComponent(
      scenarioId,
    )}${tokenQuery}`;
    const source = new EventSource(url);
    source.addEventListener("ops", (rawEvent) => {
      const message = rawEvent as MessageEvent<string>;
      try {
        // Backend is authoritative across arena (:3000) and ops (:3001).
        // Do not use the revision gate here — localStorage revisions on one
        // port must never block activePhase changes published by the API.
        adoptAuthoritative(JSON.parse(message.data));
        setBackendSync(true);
      } catch {
        // Ignore malformed frames.
      }
    });
    source.onerror = () => {
      // Polling fallback below covers disconnects.
    };
    return () => source.close();
  }, [adoptAuthoritative, scenarioId]);

  // Poll as a jittered safety net. Skip when hidden/offline so concurrent
  // tabs do not stampede /api/ops/state under heavy load.
  useEffect(() => {
    const baseMs = backendSync ? 25_000 : 12_000;
    const intervalMs = baseMs + Math.floor(Math.random() * 6_000);
    const timer = window.setInterval(() => {
      if (document.hidden || (typeof navigator !== "undefined" && !navigator.onLine)) {
        return;
      }
      void fetchOpsState(scenarioId)
        .then((remote) => {
          adoptAuthoritative(remote);
          setBackendSync(true);
        })
        .catch(() => {
          setBackendSync(false);
        });
    }, intervalMs);
    return () => window.clearInterval(timer);
  }, [adoptAuthoritative, backendSync, scenarioId]);

  const commitLocal = useCallback((updater: (current: OpsState) => OpsState) => {
    const current = stateRef.current;
    const updated = updater(current);
    if (updated === current) return;

    const next: OpsState = {
      ...updated,
      version: 1,
      revision: current.revision + 1,
      updatedAt: Date.now(),
    };
    stateRef.current = next;
    setState(next);
    persistState(next);
    channelRef.current?.postMessage(next);
  }, []);

  const runMutation = useCallback(
    async (
      remote: () => Promise<OpsState>,
      localFallback: (current: OpsState) => OpsState,
    ) => {
      try {
        const next = await remote();
        adoptAuthoritative(next);
        setBackendSync(true);
      } catch {
        setBackendSync(false);
        commitLocal(localFallback);
      }
    },
    [adoptAuthoritative, commitLocal],
  );

  const startPhase = useCallback(
    (phaseId: number) => {
      void runMutation(
        () => applyOpsPhaseAction(scenarioId, phaseId, "start"),
        (current) => {
          const now = Date.now();
          const duration = plannedPhaseDuration(phaseId);
          const phases = { ...current.phases };

          for (const planned of PLANNED_PHASES) {
            const runtime = phases[planned.id];
            if (!runtime) continue;

            if (planned.id === phaseId) {
              const remaining = remainingAt(runtime, now);
              const restart =
                runtime.status === "COMPLETED" || remaining <= 0;
              phases[planned.id] = {
                status: "RUNNING",
                remainingSeconds: restart
                  ? duration
                  : Math.max(0, Math.ceil(remaining)),
                updatedAt: now,
              };
            } else if (runtime.status === "RUNNING") {
              phases[planned.id] = {
                status: "PAUSED",
                remainingSeconds: Math.max(
                  0,
                  Math.ceil(remainingAt(runtime, now)),
                ),
                updatedAt: now,
              };
            }
          }

          return {
            ...current,
            activePhase: phaseId,
            phases,
            lockedPhase: current.globalLocked ? phaseId : null,
          };
        },
      );
    },
    [runMutation, scenarioId],
  );

  const pausePhase = useCallback(
    (phaseId: number) => {
      void runMutation(
        () => applyOpsPhaseAction(scenarioId, phaseId, "pause"),
        (current) => {
          const runtime = current.phases[phaseId];
          if (!runtime || runtime.status !== "RUNNING") return current;
          const now = Date.now();
          return {
            ...current,
            lockedPhase:
              current.lockedPhase === phaseId ? null : current.lockedPhase,
            phases: {
              ...current.phases,
              [phaseId]: {
                status: "PAUSED",
                remainingSeconds: Math.max(
                  0,
                  Math.ceil(remainingAt(runtime, now)),
                ),
                updatedAt: now,
              },
            },
          };
        },
      );
    },
    [runMutation, scenarioId],
  );

  const restartPhase = useCallback(
    (phaseId: number) => {
      void runMutation(
        () => applyOpsPhaseAction(scenarioId, phaseId, "restart"),
        (current) => {
          const now = Date.now();
          return {
            ...current,
            activePhase: phaseId,
            lockedPhase:
              current.lockedPhase === phaseId ? null : current.lockedPhase,
            phases: {
              ...current.phases,
              [phaseId]: {
                status: "IDLE",
                remainingSeconds: plannedPhaseDuration(phaseId),
                updatedAt: now,
              },
            },
          };
        },
      );
    },
    [runMutation, scenarioId],
  );

  const completePhase = useCallback(
    (phaseId: number) => {
      void runMutation(
        () => applyOpsPhaseAction(scenarioId, phaseId, "complete"),
        (current) => {
          const runtime = current.phases[phaseId];
          if (!runtime || runtime.status === "COMPLETED") return current;
          return {
            ...current,
            lockedPhase:
              current.lockedPhase === phaseId ? null : current.lockedPhase,
            phases: {
              ...current.phases,
              [phaseId]: {
                status: "COMPLETED",
                remainingSeconds: 0,
                updatedAt: Date.now(),
              },
            },
          };
        },
      );
    },
    [runMutation, scenarioId],
  );

  const resetPhases = useCallback(() => {
    void runMutation(
      () => resetOpsState(scenarioId),
      (current) => ({
        ...current,
        activePhase: 1,
        globalLocked: false,
        lockedPhase: null,
        phases: createDefaultPhases(),
      }),
    );
  }, [runMutation, scenarioId]);

  const setGlobalLock = useCallback(
    (locked: boolean) => {
      void runMutation(
        () => setOpsGlobalLock(scenarioId, locked),
        (current) => {
          if (locked === current.globalLocked) return current;
          const now = Date.now();
          const phases = { ...current.phases };

          if (locked) {
            const runningId =
              PLANNED_PHASES.find(
                (phase) => phases[phase.id]?.status === "RUNNING",
              )?.id ?? null;

            for (const planned of PLANNED_PHASES) {
              const runtime = phases[planned.id];
              if (runtime?.status === "RUNNING") {
                phases[planned.id] = {
                  status: "PAUSED",
                  remainingSeconds: Math.max(
                    0,
                    Math.ceil(remainingAt(runtime, now)),
                  ),
                  updatedAt: now,
                };
              }
            }

            return {
              ...current,
              globalLocked: true,
              lockedPhase: runningId,
              phases,
            };
          }

          const resumeId = current.lockedPhase;
          if (resumeId != null) {
            const runtime = phases[resumeId];
            if (runtime) {
              phases[resumeId] = {
                status: "RUNNING",
                remainingSeconds:
                  runtime.remainingSeconds > 0
                    ? runtime.remainingSeconds
                    : plannedPhaseDuration(resumeId),
                updatedAt: now,
              };
            }
          }

          return {
            ...current,
            globalLocked: false,
            lockedPhase: null,
            phases,
            activePhase: resumeId ?? current.activePhase,
          };
        },
      );
    },
    [runMutation, scenarioId],
  );

  const setWelcomeGate = useCallback(
    (enabled: boolean, options?: WelcomeGateOptions) => {
      void runMutation(
        () => setOpsWelcomeGate(scenarioId, enabled, options),
        (current) => {
          if (!enabled) {
            return {
              ...current,
              welcomeGate: { enabled: false, startsAt: null },
            };
          }
          const now = Date.now();
          let resolvedStartsAt: number | null = null;
          if (options?.startsAtMs != null && options.startsAtMs > now) {
            resolvedStartsAt = Math.floor(options.startsAtMs);
          } else if (
            options?.durationMinutes != null &&
            options.durationMinutes > 0
          ) {
            resolvedStartsAt = Math.floor(
              now + Math.round(options.durationMinutes * 60_000),
            );
          }
          return {
            ...current,
            welcomeGate: {
              enabled: true,
              startsAt: resolvedStartsAt,
            },
          };
        },
      );
    },
    [runMutation, scenarioId],
  );

  const setFinishGate = useCallback(
    async (enabled: boolean) => {
      await runMutation(
        () => setOpsFinishGate(scenarioId, enabled),
        (current) => ({
          ...current,
          welcomeGate: enabled
            ? { enabled: false, startsAt: null }
            : current.welcomeGate,
          finishGate: {
            ...current.finishGate,
            enabled,
            finishedAt: enabled ? Date.now() : current.finishGate.finishedAt,
          },
        }),
      );
    },
    [runMutation, scenarioId],
  );

  const blockParticipant = useCallback(
    (participantId: string) => {
      void runMutation(
        () => setOpsParticipantBlock(scenarioId, participantId, true),
        (current) => {
          const existing = current.participantOverrides[participantId] ?? {};
          return {
            ...current,
            participantOverrides: {
              ...current.participantOverrides,
              [participantId]: {
                ...existing,
                accountStatus: "BLOCKED",
                addedAt: existing.addedAt ?? new Date().toISOString(),
              },
            },
          };
        },
      );
    },
    [runMutation, scenarioId],
  );

  const unblockParticipant = useCallback(
    (participantId: string) => {
      void runMutation(
        () => setOpsParticipantBlock(scenarioId, participantId, false),
        (current) => {
          const existing = current.participantOverrides[participantId] ?? {};
          return {
            ...current,
            participantOverrides: {
              ...current.participantOverrides,
              [participantId]: {
                ...existing,
                accountStatus: "ACTIVE",
                addedAt: existing.addedAt ?? new Date().toISOString(),
              },
            },
          };
        },
      );
    },
    [runMutation, scenarioId],
  );

  const setParticipantMeta = useCallback(
    (participantId: string, meta: Partial<ParticipantOverride>) => {
      // Metadata is still local-first; block/unblock goes through backend.
      commitLocal((current) => {
        const existing = current.participantOverrides[participantId] ?? {};
        const next: ParticipantOverride = {
          ...existing,
          ...meta,
          addedAt: existing.addedAt ?? new Date().toISOString(),
        };
        return {
          ...current,
          participantOverrides: {
            ...current.participantOverrides,
            [participantId]: next,
          },
        };
      });
    },
    [commitLocal],
  );

  const activePhase = useMemo(
    () => plannedPhase(state.activePhase),
    // phasePlanRevision forces refresh after backend phase intelligence hydrates.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [state.activePhase, phasePlanRevision],
  );

  const value = useMemo<OpsContextValue>(
    () => ({
      state,
      activePhase,
      globalLocked: state.globalLocked,
      welcomeGateActive,
      finishGateActive,
      backendSync,
      startPhase,
      pausePhase,
      restartPhase,
      completePhase,
      resetPhases,
      setGlobalLock,
      setWelcomeGate,
      setFinishGate,
      blockParticipant,
      unblockParticipant,
      setParticipantMeta,
    }),
    [
      activePhase,
      backendSync,
      blockParticipant,
      completePhase,
      finishGateActive,
      pausePhase,
      resetPhases,
      restartPhase,
      setFinishGate,
      setGlobalLock,
      setParticipantMeta,
      setWelcomeGate,
      startPhase,
      state,
      unblockParticipant,
      welcomeGateActive,
    ],
  );

  return <OpsContext.Provider value={value}>{children}</OpsContext.Provider>;
}
