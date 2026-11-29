import { useEffect, useState } from "react";

import type { Simulation } from "@/types/api";

export interface SimulationClock {
  elapsedSeconds: number;
  remainingSeconds: number;
  progressPercentage: number;
  running: boolean;
}

/**
 * Derive a ticking countdown from the backend snapshot. The server timestamp
 * plus the local receipt time keeps the display aligned between the 5-second
 * authoritative polls without making the browser the source of truth.
 */
export function useSimulationClock(
  simulation: Simulation | null,
  receivedAt: number | null,
): SimulationClock {
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1_000);
    return () => window.clearInterval(timer);
  }, []);

  const phase = simulation?.currentPhase ?? null;
  const running = simulation?.status === "running" && Boolean(phase);
  if (!phase) {
    return {
      elapsedSeconds: 0,
      remainingSeconds: 0,
      progressPercentage: 0,
      running: false,
    };
  }

  let elapsed = phase.elapsedSeconds;
  let remaining = phase.remainingSeconds;

  const serverTime = simulation?.serverTime ? Date.parse(simulation.serverTime) : Number.NaN;
  const phaseStarted = phase.startedAt ? Date.parse(phase.startedAt) : Number.NaN;
  if (
    running &&
    receivedAt !== null &&
    Number.isFinite(serverTime) &&
    Number.isFinite(phaseStarted)
  ) {
    const estimatedServerNow = serverTime + (now - receivedAt);
    elapsed = Math.max(0, (estimatedServerNow - phaseStarted) / 1000);
    remaining = Math.max(0, phase.durationSeconds - elapsed);
  }

  elapsed = Math.min(phase.durationSeconds, Math.max(0, elapsed));
  remaining = Math.min(phase.durationSeconds, Math.max(0, remaining));

  return {
    elapsedSeconds: elapsed,
    remainingSeconds: remaining,
    progressPercentage:
      phase.durationSeconds > 0
        ? Math.min(100, Math.max(0, (elapsed / phase.durationSeconds) * 100))
        : 0,
    running,
  };
}
