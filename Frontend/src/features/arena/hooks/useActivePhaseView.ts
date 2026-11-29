import { useOps } from "@/app/providers/ops-context";
import { useArena } from "@/app/providers/arena-context";
import { useOpsPhaseClock } from "@/features/ops/hooks/useOpsPhaseClock";
import type {
  PhaseStatus,
  PlannedMilestone,
  PlannedPhase,
} from "@/features/ops/types";
import type { PhaseInfo } from "@/types/api";

export interface ActivePhaseView {
  plan: PlannedPhase;
  number: number;
  totalPhases: number;
  code: string;
  name: string;
  mitre: string;
  summary: string;
  objectives: string[];
  milestones: PlannedMilestone[];
  status: PhaseStatus;
  remainingSeconds: number;
  elapsedSeconds: number;
  durationSeconds: number;
  progressPercentage: number;
  backendPhase: PhaseInfo | null;
}

/**
 * Merges the admin orchestration plan with the backend's authoritative phase
 * record when the indexes line up. Backend questions and events stay
 * untouched; only the presentation context is combined.
 */
export function useActivePhaseView(): ActivePhaseView {
  const { activePhase } = useOps();
  const { simulation } = useArena();
  const clock = useOpsPhaseClock(activePhase.id);

  const backendPhase = simulation?.currentPhase ?? null;
  // Backend phase intelligence now tracks ops activePhase index.
  const matchesBackend =
    backendPhase !== null &&
    (backendPhase.index === activePhase.id ||
      backendPhase.totalPhases === 1);

  const name =
    matchesBackend && backendPhase.name ? backendPhase.name : activePhase.name;
  const summary =
    matchesBackend && backendPhase.description
      ? backendPhase.description
      : activePhase.summary;
  const objectives =
    matchesBackend && backendPhase.objectives.length > 0
      ? backendPhase.objectives
      : activePhase.objectives;

  return {
    plan: activePhase,
    number: activePhase.id,
    totalPhases: 5,
    code: activePhase.code,
    name,
    mitre: activePhase.mitre,
    summary,
    objectives,
    milestones: activePhase.milestones,
    status: clock.status,
    remainingSeconds: clock.remainingSeconds,
    elapsedSeconds: clock.elapsedSeconds,
    durationSeconds: clock.durationSeconds,
    progressPercentage: clock.progressPercentage,
    backendPhase,
  };
}
