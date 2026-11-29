import { useArena } from "@/app/providers/arena-context";
import type { ActivePhaseView } from "@/features/arena/hooks/useActivePhaseView";
import { phaseNumberFromId } from "@/lib/phaseId";
import type { EventRecord } from "@/types/api";

/** Kill-chain stages — matches Pratiksha emit order + Ops progression bar. */
export const ATTACKER_STAGES = [
  "Initial Access",
  "Recon",
  "Execution",
  "Exfiltration",
] as const;

const SUBPHASE_INDEX: Record<string, number> = {
  INITIAL_ACCESS: 0,
  "INITIAL ACCESS": 0,
  RECON: 1,
  RECONNAISSANCE: 1,
  EXECUTION: 2,
  EXFILTRATION: 3,
  EXFIL: 3,
};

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

function subphaseIndex(event: EventRecord): number | null {
  const raw = (event.subphaseId || event.subphaseTitle || "").trim().toUpperCase();
  if (!raw) return null;
  const normalized = raw.replace(/[\s-]+/g, "_");
  if (normalized in SUBPHASE_INDEX) return SUBPHASE_INDEX[normalized];
  for (const [key, index] of Object.entries(SUBPHASE_INDEX)) {
    if (normalized.includes(key) || raw.includes(key.replace(/_/g, " "))) {
      return index;
    }
  }
  return null;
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

  const idle =
    phase.status === "IDLE" ||
    (phase.status !== "RUNNING" &&
      phase.status !== "COMPLETED" &&
      phaseEvents.length === 0 &&
      !(backend && (backend.completedTasks ?? 0) > 0));

  if (idle) {
    return {
      percentage: 0,
      avatarPosition: 0,
      avatarUrl: backend?.avatarUrl || "/robotic-avatar.svg",
      stageIndex: 0,
      stageLabel: ATTACKER_STAGES[0],
      eventCount: 0,
      expectedEvents,
      completedTasks: 0,
      totalTasks: backend?.totalTasks ?? expectedEvents,
      status: "idle",
    };
  }

  let furthestStage = -1;
  for (const event of phaseEvents) {
    const index = subphaseIndex(event);
    if (index != null && index > furthestStage) furthestStage = index;
  }

  const backendPct =
    typeof backend?.percentage === "number" && Number.isFinite(backend.percentage)
      ? backend.percentage
      : null;
  const backendStage =
    typeof backend?.stageIndex === "number" &&
    backend.stageIndex >= 0 &&
    backend.stageIndex < ATTACKER_STAGES.length
      ? backend.stageIndex
      : null;

  const countRatio =
    expectedEvents > 0 ? phaseEvents.length / expectedEvents : 0;
  const stageRatio =
    furthestStage >= 0 ? (furthestStage + 1) / ATTACKER_STAGES.length : 0;
  const localPct = Math.min(100, Math.round(Math.max(countRatio, stageRatio) * 100));

  // Prefer backend authority; never invent a mid-bar floor before logs arrive.
  const percentage =
    backendPct != null
      ? Math.round(Math.min(100, Math.max(0, backendPct)))
      : phaseEvents.length === 0
        ? 0
        : localPct;

  const stageIndex =
    backendStage != null
      ? backendStage
      : furthestStage >= 0
        ? furthestStage
        : percentage >= 75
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
    stageLabel:
      backend?.stageLabel && backend.stageLabel.trim()
        ? backend.stageLabel
        : ATTACKER_STAGES[stageIndex],
    eventCount: phaseEvents.length,
    expectedEvents,
    completedTasks: backend?.completedTasks ?? phaseEvents.length,
    totalTasks: backend?.totalTasks ?? expectedEvents,
    status:
      phase.status === "RUNNING"
        ? "running"
        : phase.status === "PAUSED"
          ? "paused"
          : phase.status.toLowerCase(),
  };
}
