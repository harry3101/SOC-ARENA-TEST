import type {
  DatabaseStatus,
  SupportAttacker,
  SupportEventSummary,
  SupportLogs,
  SupportOverview,
  SupportParticipant,
  SupportRunResult,
  SupportStopResult,
  SupportSubsystem,
  SupportTotals,
} from "@/types/api";
import { humanizeKey } from "@/lib/format";
import {
  asRecord,
  isRecord,
  pickBoolean,
  pickNullableNumber,
  pickNumber,
  pickString,
  unwrapObject,
} from "@/lib/normalize/common";
import { normalizeSimulation } from "@/lib/normalize/simulation";

function normalizeCountRecord(value: unknown): Record<string, number> {
  const record = asRecord(value);
  const output: Record<string, number> = {};
  for (const [key, raw] of Object.entries(record)) {
    if (typeof raw === "number" && Number.isFinite(raw)) {
      output[key] = raw;
    } else if (typeof raw === "string" && raw.trim()) {
      const parsed = Number(raw);
      if (Number.isFinite(parsed)) output[key] = parsed;
    }
  }
  return output;
}

export function normalizeSupportAttacker(payload: unknown): SupportAttacker {
  const raw = asRecord(payload);
  const status = pickString(raw, ["status", "state"]) ?? "idle";
  return {
    status,
    running:
      pickBoolean(raw, ["running", "is_running"]) ?? status === "running",
    pid: pickNullableNumber(raw, ["pid"]) ?? undefined,
    startedAt: pickString(raw, ["started_at", "startedAt"]),
    stoppedAt: pickString(raw, ["stopped_at", "stoppedAt"]),
    lastExitCode: pickNullableNumber(raw, ["last_exit_code", "lastExitCode"]),
    lastError: pickString(raw, ["last_error", "lastError"]) ?? null,
    logPath: pickString(raw, ["log_path", "logPath"]),
    apiUrl: pickString(raw, ["api_url", "apiUrl"]),
  };
}

function normalizeSupportParticipant(
  payload: unknown,
  index: number,
): SupportParticipant | null {
  if (!isRecord(payload)) return null;
  const raw = unwrapObject(payload, ["participant", "data"]);
  const participantId = pickString(raw, [
    "participant_id",
    "participantId",
    "id",
  ]);
  if (!participantId) return null;

  return {
    rank: pickNumber(raw, ["rank", "position"], index + 1) || index + 1,
    participantId,
    displayName:
      pickString(raw, ["display_name", "displayName", "name"]) ?? participantId,
    status: pickString(raw, ["status", "state"]) ?? "active",
    score: pickNumber(raw, ["score", "total_score", "points"]),
    completedQuestions: pickNumber(raw, [
      "completed_questions",
      "completedQuestions",
    ]),
    totalQuestions: pickNumber(raw, ["total_questions", "totalQuestions"]),
    completionPercentage: pickNumber(raw, [
      "completion_percentage",
      "completionPercentage",
    ]),
    lastSubmissionAt: pickString(raw, [
      "last_submission_at",
      "lastSubmissionAt",
      "updated_at",
    ]),
    createdAt: pickString(raw, ["created_at", "createdAt"]),
    terminatedAt: pickString(raw, ["terminated_at", "terminatedAt"]),
    isDefault:
      pickBoolean(raw, ["is_default", "isDefault", "default"]) ?? false,
  };
}

function normalizeSupportSubsystem(payload: unknown): SupportSubsystem | null {
  if (!isRecord(payload)) return null;
  const key = pickString(payload, ["key", "id", "name"]);
  if (!key) return null;
  return {
    key,
    label:
      pickString(payload, ["label", "title", "display_name"]) ?? humanizeKey(key),
    status: pickString(payload, ["status", "state"]) ?? "unknown",
    detail: pickString(payload, ["detail", "description", "message"]) ?? "",
  };
}

function normalizeSupportEventSummary(payload: unknown): SupportEventSummary {
  const raw = asRecord(payload);
  return {
    total: pickNumber(raw, ["total", "count", "total_events"]),
    bySeverity: normalizeCountRecord(
      raw.by_severity ?? raw.bySeverity ?? raw.severity_counts,
    ),
    byType: normalizeCountRecord(raw.by_type ?? raw.byType ?? raw.type_counts),
    lastEventAt: pickString(raw, [
      "last_event_at",
      "lastEventAt",
      "latest_event_at",
    ]),
    eventsLastMinute: pickNumber(raw, [
      "events_last_minute",
      "eventsLastMinute",
    ]),
  };
}

function normalizeSupportTotals(payload: unknown): SupportTotals {
  const raw = asRecord(payload);
  return {
    participants: pickNumber(raw, ["participants", "participant_count"]),
    activeParticipants: pickNumber(raw, [
      "active_participants",
      "activeParticipants",
    ]),
    terminatedParticipants: pickNumber(raw, [
      "terminated_participants",
      "terminatedParticipants",
    ]),
    totalEvents: pickNumber(raw, ["total_events", "totalEvents"]),
    totalSubmissions: pickNumber(raw, ["total_submissions", "totalSubmissions"]),
    totalScoreAwarded: pickNumber(raw, [
      "total_score_awarded",
      "totalScoreAwarded",
    ]),
  };
}

function normalizeDatabaseStatus(payload: unknown): DatabaseStatus | null {
  if (!isRecord(payload)) return null;
  return {
    enabled: pickBoolean(payload, ["enabled"]) ?? false,
    mode: pickString(payload, ["mode"]) ?? "memory",
    reachable: pickBoolean(payload, ["reachable"]) ?? false,
    opsPersisted:
      pickBoolean(payload, ["ops_persisted", "opsPersisted"]) ?? false,
    participantsPersisted:
      pickBoolean(payload, ["participants_persisted", "participantsPersisted"]) ??
      false,
    detail: pickString(payload, ["detail", "message"]),
    url: pickString(payload, ["url"]),
  };
}

export function normalizeSupportOverview(payload: unknown): SupportOverview {
  const outer = asRecord(payload);
  const raw = isRecord(outer.overview)
    ? outer.overview
    : unwrapObject(payload, ["overview", "data"]);

  const participantItems = Array.isArray(raw.participants)
    ? raw.participants
    : [];
  const participants = participantItems
    .map((item, index) => normalizeSupportParticipant(item, index))
    .filter((item): item is SupportParticipant => Boolean(item));

  const subsystemItems = Array.isArray(raw.subsystems) ? raw.subsystems : [];
  const subsystems = subsystemItems
    .map((item) => normalizeSupportSubsystem(item))
    .filter((item): item is SupportSubsystem => Boolean(item));

  return {
    scenarioId: pickString(raw, ["scenario_id", "scenarioId", "id"]) ?? "",
    scenarioName: pickString(raw, ["scenario_name", "scenarioName", "name"]),
    scenarioDescription: pickString(raw, [
      "scenario_description",
      "scenarioDescription",
      "description",
    ]),
    serverTime: pickString(raw, ["server_time", "serverTime"]),
    simulation: normalizeSimulation(
      isRecord(raw.simulation) ? raw.simulation : null,
    ),
    attacker: normalizeSupportAttacker(raw.attacker),
    database: normalizeDatabaseStatus(raw.database),
    participants,
    eventSummary: normalizeSupportEventSummary(raw.event_summary),
    subsystems,
    totals: normalizeSupportTotals(raw.totals),
    raw,
  };
}

export function normalizeSupportLogs(payload: unknown): SupportLogs {
  const raw = asRecord(payload);
  const lines = Array.isArray(raw.lines)
    ? raw.lines
        .map((line) => (typeof line === "string" ? line : String(line ?? "")))
        .filter((line) => line.trim().length > 0)
    : [];
  return {
    available: pickBoolean(raw, ["available", "exists"]) ?? lines.length > 0,
    logPath: pickString(raw, ["log_path", "logPath"]),
    lines,
    updatedAt: pickString(raw, ["updated_at", "updatedAt"]),
    attacker: normalizeSupportAttacker(raw.attacker),
    raw,
  };
}

export function normalizeSupportRun(payload: unknown): SupportRunResult {
  const raw = asRecord(payload);
  return {
    message: pickString(raw, ["message"]) ?? "",
    startedSimulation:
      pickBoolean(raw, ["started_simulation", "startedSimulation"]) ?? false,
    startedAttacker:
      pickBoolean(raw, ["started_attacker", "startedAttacker"]) ?? false,
    overview: normalizeSupportOverview(raw.overview ?? raw),
    raw,
  };
}

export function normalizeSupportStop(payload: unknown): SupportStopResult {
  const raw = asRecord(payload);
  return {
    message: pickString(raw, ["message"]) ?? "",
    stoppedSimulation:
      pickBoolean(raw, ["stopped_simulation", "stoppedSimulation"]) ?? false,
    stoppedAttacker:
      pickBoolean(raw, ["stopped_attacker", "stoppedAttacker"]) ?? false,
    overview: normalizeSupportOverview(raw.overview ?? raw),
    raw,
  };
}
