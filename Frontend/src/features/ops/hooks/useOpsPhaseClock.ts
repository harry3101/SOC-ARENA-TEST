import { useEffect, useState } from "react";

import { useOps } from "@/app/providers/ops-context";
import { plannedPhase } from "@/features/ops/data/plannedPhases";
import type { PhaseRuntime, PhaseStatus } from "@/features/ops/types";

export interface OpsPhaseClock {
  remainingSeconds: number;
  elapsedSeconds: number;
  durationSeconds: number;
  progressPercentage: number;
  status: PhaseStatus;
  running: boolean;
}

/**
 * The orchestration countdown is derived locally from the last phase
 * transition. Every tab can render the same clock without every tab writing
 * to shared state each second.
 */
export function useOpsPhaseClock(phaseId: number): OpsPhaseClock {
  const { state } = useOps();
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1_000);
    return () => window.clearInterval(timer);
  }, []);

  const planned = plannedPhase(phaseId);
  const runtime: PhaseRuntime = state.phases[phaseId] ?? {
    status: "IDLE",
    remainingSeconds: planned.durationSeconds,
    updatedAt: now,
  };

  const running = runtime.status === "RUNNING" && !state.globalLocked;
  let remaining = runtime.remainingSeconds;
  if (running) {
    remaining = Math.max(
      0,
      runtime.remainingSeconds - (now - runtime.updatedAt) / 1000,
    );
  }
  if (runtime.status === "COMPLETED") remaining = 0;

  const duration = planned.durationSeconds;
  const elapsed = Math.max(0, duration - remaining);

  return {
    remainingSeconds: Math.ceil(remaining),
    elapsedSeconds: elapsed,
    durationSeconds: duration,
    progressPercentage:
      duration > 0 ? Math.min(100, Math.max(0, (elapsed / duration) * 100)) : 0,
    status: runtime.status,
    running,
  };
}
