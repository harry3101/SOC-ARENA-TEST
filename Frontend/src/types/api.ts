export type LoadStatus = "idle" | "loading" | "ready" | "error";

export interface Scenario {
  id: string;
  name: string;
  description: string;
  status: string;
  difficulty: string;
  category: string;
  totalQuestions: number;
  totalPoints: number;
  raw: Record<string, unknown>;
}

export type AnswerFieldType = "text" | "number" | "textarea";

export interface AnswerField {
  name: string;
  label: string;
  type: AnswerFieldType;
  placeholder?: string;
  required: boolean;
  help?: string;
}

export interface Question {
  id: string;
  scenarioId: string;
  prompt: string;
  answerType: string;
  points: number;
  completed: boolean;
  order: number;
  answerFields: AnswerField[];
  phaseId?: string;
  optional: boolean;
  locked: boolean;
  negativeMarkPoints: number;
  freeAttempts: number;
  raw: Record<string, unknown>;
}

export interface Hint {
  id: string;
  text: string;
  order: number;
  penalty?: number;
  locked: boolean;
}

export interface EventRecord {
  id: string;
  timestamp?: string;
  eventType?: string;
  eventId?: string;
  severity?: string;
  phaseId?: string;
  /** Pratiksha kill-chain stage: RECON | INITIAL_ACCESS | EXECUTION | EXFILTRATION */
  subphaseId?: string;
  subphaseTitle?: string;
  hostname?: string;
  username?: string;
  sourceIp?: string;
  destinationIp?: string;
  processName?: string;
  parentProcessName?: string;
  parentProcessId?: string;
  message?: string;
  sequence?: number;
  data: Record<string, unknown>;
}

export interface SubmissionHistoryItem {
  id: string;
  questionId?: string;
  submittedAt?: string;
  correct?: boolean;
  pointsAwarded?: number;
}

export interface Progress {
  participantId?: string;
  participantName?: string;
  participantStatus?: string;
  totalScore: number;
  totalAvailablePoints: number;
  completedQuestions: number;
  totalQuestions: number;
  remainingQuestions: number;
  completionPercentage: number;
  submissions: SubmissionHistoryItem[];
}

export interface SubmissionResult {
  correct: boolean;
  pointsAwarded: number;
  totalScore?: number;
  questionCompleted: boolean;
  message?: string;
  raw: Record<string, unknown>;
}

export type SimulationMode = "demo" | "normal";

export interface PhaseInfo {
  id: string;
  name: string;
  description: string;
  objectives: string[];
  questionIds: string[];
  index: number;
  totalPhases: number;
  startedAt?: string;
  durationSeconds: number;
  elapsedSeconds: number;
  remainingSeconds: number;
  progressPercentage: number;
  status: string;
}

export interface NextPhaseInfo {
  id: string;
  name: string;
  description: string;
  objectives: string[];
  questionIds: string[];
  index: number;
  totalPhases: number;
  durationSeconds: number;
  startsInSeconds?: number | null;
}

export interface AttackerProgress {
  percentage: number;
  avatarPosition?: number;
  avatarUrl?: string;
  stageIndex?: number;
  stageLabel?: string;
  completedTasks?: number;
  totalTasks?: number;
  status?: string;
}

export interface Simulation {
  scenarioId: string;
  scenarioName?: string;
  status: string;
  mode: string;
  runId?: string;
  startedAt?: string;
  stoppedAt?: string;
  phaseCount: number;
  questionCount: number;
  totalPoints: number;
  currentPhase: PhaseInfo | null;
  nextPhase: NextPhaseInfo | null;
  elapsedSeconds: number;
  durationSeconds: number;
  progressPercentage: number;
  attackerProgress?: AttackerProgress | null;
  serverTime?: string;
  raw: Record<string, unknown>;
}

export interface LeaderboardEntry {
  rank: number;
  participantId: string;
  displayName: string;
  status?: string;
  score: number;
  completedQuestions: number;
  totalQuestions: number;
  completionPercentage?: number;
  lastSubmissionAt?: string;
  isCurrentParticipant: boolean;
}

export interface Leaderboard {
  scenarioId: string;
  entries: LeaderboardEntry[];
  generatedAt?: string;
  participantCount: number;
}

export type AnswerValue = string | Record<string, string | number>;

export interface SupportParticipant {
  rank: number;
  participantId: string;
  displayName: string;
  status: string;
  score: number;
  completedQuestions: number;
  totalQuestions: number;
  completionPercentage: number;
  lastSubmissionAt?: string;
  createdAt?: string;
  terminatedAt?: string;
  isDefault: boolean;
}

export interface SupportAttacker {
  status: string;
  running: boolean;
  pid?: number;
  startedAt?: string;
  stoppedAt?: string;
  lastExitCode?: number | null;
  lastError?: string | null;
  logPath?: string;
  apiUrl?: string;
}

export interface SupportSubsystem {
  key: string;
  label: string;
  status: string;
  detail: string;
}

export interface SupportEventSummary {
  total: number;
  bySeverity: Record<string, number>;
  byType: Record<string, number>;
  lastEventAt?: string;
  eventsLastMinute: number;
}

export interface SupportTotals {
  participants: number;
  activeParticipants: number;
  terminatedParticipants: number;
  totalEvents: number;
  totalSubmissions: number;
  totalScoreAwarded: number;
}

export interface DatabaseStatus {
  enabled: boolean;
  mode: string;
  reachable: boolean;
  opsPersisted: boolean;
  participantsPersisted: boolean;
  detail?: string;
  url?: string;
}

export interface SupportOverview {
  scenarioId: string;
  scenarioName?: string;
  scenarioDescription?: string;
  serverTime?: string;
  simulation: Simulation | null;
  attacker: SupportAttacker;
  database?: DatabaseStatus | null;
  participants: SupportParticipant[];
  eventSummary: SupportEventSummary;
  subsystems: SupportSubsystem[];
  totals: SupportTotals;
  raw: Record<string, unknown>;
}

export interface SupportLogs {
  available: boolean;
  logPath?: string;
  lines: string[];
  updatedAt?: string;
  attacker: SupportAttacker;
  raw: Record<string, unknown>;
}

export interface SupportRunResult {
  message: string;
  startedSimulation: boolean;
  startedAttacker: boolean;
  overview: SupportOverview;
  raw: Record<string, unknown>;
}

export interface SupportStopResult {
  message: string;
  stoppedSimulation: boolean;
  stoppedAttacker: boolean;
  overview: SupportOverview;
  raw: Record<string, unknown>;
}

