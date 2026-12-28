export type PhaseStatus = "IDLE" | "RUNNING" | "PAUSED" | "COMPLETED";

export type OpsView = "operations" | "participants" | "team";

export interface PlannedMilestone {
  time: string;
  text: string;
}

export interface PlannedPhase {
  id: number;
  code: string;
  name: string;
  mitre: string;
  durationSeconds: number;
  logDelayMs: number;
  logPaceLabel: string;
  summary: string;
  objectives: string[];
  milestones: PlannedMilestone[];
}

export interface PhaseRuntime {
  status: PhaseStatus;
  /** Remaining seconds captured when the phase last changed state. */
  remainingSeconds: number;
  /** Epoch milliseconds of the last phase state transition. */
  updatedAt: number;
}

export type ParticipantAccountStatus = "ACTIVE" | "BLOCKED" | "TERMINATED";

export interface ParticipantOverride {
  accountStatus?: "ACTIVE" | "BLOCKED";
  role?: string;
  email?: string;
  teamName?: string;
  addedAt?: string;
}

export interface WelcomeGateState {
  enabled: boolean;
  /** Epoch milliseconds when the hackathon opens automatically, or null for manual launch. */
  startsAt: number | null;
}

export interface FinishGateState {
  enabled: boolean;
  /** Epoch milliseconds when Operations Command finished the event. */
  finishedAt: number | null;
  /** Filename of the latest recorded CSV standings snapshot. */
  reportFile: string | null;
  /** Number of participants captured in the snapshot. */
  participantCount: number;
}

export interface OpsState {
  version: 1;
  revision: number;
  updatedAt: number;
  activePhase: number;
  globalLocked: boolean;
  /** Phase that should resume when the global break lock is released. */
  lockedPhase: number | null;
  welcomeGate: WelcomeGateState;
  finishGate: FinishGateState;
  /** Monotonic epoch; bumping forces all open participant browsers to log out. */
  sessionEpoch: number;
  phases: Record<number, PhaseRuntime>;
  participantOverrides: Record<string, ParticipantOverride>;
}

export type AdminRole = "SUPER_ADMIN" | "PHASE_CONTROLLER" | "SUPPORT_MODERATOR";

export type AdminTeamStatus = "ACTIVE" | "REVOKED";

/** Local admin/support roster until the backend exposes an auth endpoint. */
export interface AdminTeamMember {
  id: string;
  name: string;
  handle: string;
  email: string;
  role: AdminRole;
  status: AdminTeamStatus;
  createdAt: string;
}

export interface AdminTeamMemberInput {
  name: string;
  handle: string;
  email: string;
  role: AdminRole;
}
