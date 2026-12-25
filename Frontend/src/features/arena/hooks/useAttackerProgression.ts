import { useArena } from "@/app/providers/arena-context";
import type { ActivePhaseView } from "@/features/arena/hooks/useActivePhaseView";
import { phaseNumberFromId } from "@/lib/phaseId";

/** Kill-chain stages — matches Pratiksha emit order + Ops progression bar. */
export const ATTACKER_STAGES = [
  "Initial Access",
  "Recon",
  "Execution",
  "Exfiltration",
] as const;

export interface AttackerProgression {
  percentage: number;
  avatarPosition: number;
  avatarUrl: string;
  stageIndex: number;
  stageLabel: string;
  eventCount: number;
  expectedEvents: number;
  completedTasks?: number;
  totalTasks?: number;
  status: string;
}

/**
 * Attacker progression for the active ops phase.
 * Idle / before Ops start → Initial Access at 0%.
 * After start → follows revealed SIEM logs (Initial Access → Recon → …).
 */
export function useAttackerProgression(
  phase: ActivePhaseView,
): AttackerProgression {
  const { events, simulation } = useArena();
  const backend = simulation?.attackerProgress;

  const phaseEvents = events
    .filter((event) => phaseNumberFromId(event.phaseId) === phase.number)
    .sort((a, b) => (a.sequence ?? 0) - (b.sequence ?? 0));

  const expectedEvents = Math.max(
    backend?.totalTasks ?? 0,
    phase.plan.logDelayMs > 0
      ? Math.floor((phase.durationSeconds * 1000) / phase.plan.logDelayMs)
      : 20,
    20,
  );

  const backendCompleted =
    typeof backend?.completedTasks === "number" &&
    Number.isFinite(backend.completedTasks)
      ? Math.max(0, backend.completedTasks)
      : null;
  const backendTotal =
    typeof backend?.totalTasks === "number" &&
    Number.isFinite(backend.totalTasks) &&
    backend.totalTasks > 0
      ? backend.totalTasks
      : null;

  const hasLogs = phaseEvents.length > 0 || (backendCompleted ?? 0) > 0;
  if (!hasLogs) {
    return {
      percentage: 0,
      avatarPosition: 0,
      avatarUrl: backend?.avatarUrl || "/robotic-avatar.svg",
      stageIndex: 0,
      stageLabel: ATTACKER_STAGES[0],
      eventCount: 0,
      expectedEvents,
      completedTasks: 0,
      totalTasks: backendTotal ?? expectedEvents,
      status: "idle",
    };
  }

  // Strictly log-driven percentage: revealed logs / total logs in this phase.
  // Never jumps to 100% based on questions or stage shortcuts.
  const percentage =
    backendCompleted != null && backendTotal != null
      ? Math.round(Math.min(100, Math.max(0, (backendCompleted / backendTotal) * 100)))
      : Math.round(Math.min(100, Math.max(0, (phaseEvents.length / expectedEvents) * 100)));

  const stageIndex =
    percentage >= 75
      ? 3
      : percentage >= 50
        ? 2
        : percentage >= 25
          ? 1
          : 0;

  return {
    percentage,
    avatarPosition: percentage,
    avatarUrl: backend?.avatarUrl || "/robotic-avatar.svg",
    stageIndex,
    stageLabel: ATTACKER_STAGES[stageIndex],
    eventCount: phaseEvents.length,
    expectedEvents,
    completedTasks: backendCompleted ?? phaseEvents.length,
    totalTasks: backendTotal ?? expectedEvents,
    status:
      phase.status === "RUNNING"
        ? "running"
        : phase.status === "PAUSED"
          ? "paused"
          : phase.status.toLowerCase(),
  };
}
