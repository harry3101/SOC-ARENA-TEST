import { createContext, useContext } from "react";
import type {
  AnswerValue,
  EventRecord,
  Hint,
  Leaderboard,
  LeaderboardEntry,
  LoadStatus,
  Progress,
  Question,
  Scenario,
  Simulation,
  SimulationMode,
  SubmissionResult,
} from "@/types/api";

export interface HintResource {
  status: LoadStatus;
  hints: Hint[];
  error: string | null;
}

export type ConnectionStatus = "connecting" | "online" | "offline";
export type StreamStatus = "connecting" | "open" | "reconnecting" | "closed";
export type SimulationAction = "idle" | "starting" | "stopping";

export interface ArenaContextValue {
  scenarioId: string;
  participantId: string;
  setParticipantId: (participantId: string) => void;
  participants: LeaderboardEntry[];
  scenario: Scenario | null;
  scenarioStatus: LoadStatus;
  scenarioError: string | null;
  questions: Question[];
  questionsStatus: LoadStatus;
  questionsError: string | null;
  progress: Progress | null;
  progressStatus: LoadStatus;
  progressError: string | null;
  events: EventRecord[];
  eventsTotal: number;
  eventsStatus: LoadStatus;
  eventsError: string | null;
  hintsByQuestion: Record<string, HintResource>;
  simulation: Simulation | null;
  simulationStatus: LoadStatus;
  simulationError: string | null;
  simulationReceivedAt: number | null;
  simulationAction: SimulationAction;
  leaderboard: Leaderboard | null;
  leaderboardStatus: LoadStatus;
  leaderboardError: string | null;
  streamStatus: StreamStatus;
  streamError: string | null;
  connectionStatus: ConnectionStatus;
  connectionError: string | null;
  lastSyncedAt: Date | null;
  refreshAll: (force?: boolean) => Promise<void>;
  refreshScenario: (force?: boolean) => Promise<void>;
  refreshQuestions: (force?: boolean) => Promise<void>;
  refreshProgress: (force?: boolean) => Promise<void>;
  refreshSimulation: (force?: boolean) => Promise<void>;
  refreshLeaderboard: (force?: boolean) => Promise<void>;
  ensureEvents: (force?: boolean) => Promise<void>;
  loadHints: (questionId: string, force?: boolean) => Promise<void>;
  startSimulation: (mode: SimulationMode) => Promise<void>;
  stopSimulation: () => Promise<void>;
  submitAnswer: (
    questionId: string,
    answer: AnswerValue,
  ) => Promise<SubmissionResult>;
}

export const ArenaContext = createContext<ArenaContextValue | null>(null);

export function useArena(): ArenaContextValue {
  const value = useContext(ArenaContext);
  if (!value) {
    throw new Error("useArena must be used inside <ArenaProvider>.");
  }
  return value;
}
