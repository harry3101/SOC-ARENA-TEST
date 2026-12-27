import { createContext, useContext } from "react";

import type {
  OpsState,
  ParticipantOverride,
  PhaseRuntime,
  PlannedPhase,
} from "@/features/ops/types";

export interface WelcomeGateOptions {
  startsAtMs?: number | null;
  durationMinutes?: number | null;
}

export interface OpsContextValue {
  state: OpsState;
  activePhase: PlannedPhase;
  globalLocked: boolean;
  /** True while the pre-event welcome page gate is actively holding participants. */
  welcomeGateActive: boolean;
  /** True when the hackathon has been marked finished from the Ops Panel. */
  finishGateActive: boolean;
  /** True when the last ops hydrate/mutation reached the backend API. */
  backendSync: boolean;
  startPhase: (phaseId: number) => void;
  pausePhase: (phaseId: number) => void;
  restartPhase: (phaseId: number) => void;
  completePhase: (phaseId: number) => void;
  resetPhases: () => void;
  setGlobalLock: (locked: boolean) => void;
  setWelcomeGate: (enabled: boolean, options?: WelcomeGateOptions) => void;
  setFinishGate: (enabled: boolean) => Promise<void>;
  blockParticipant: (participantId: string) => void;
  unblockParticipant: (participantId: string) => void;
  setParticipantMeta: (
    participantId: string,
    meta: Partial<ParticipantOverride>,
  ) => void;
}

export const OpsContext = createContext<OpsContextValue | null>(null);

export function useOps(): OpsContextValue {
  const value = useContext(OpsContext);
  if (!value) {
    throw new Error("useOps must be used inside <OpsStateProvider>.");
  }
  return value;
}

export type PhaseRuntimeMap = Record<number, PhaseRuntime>;
