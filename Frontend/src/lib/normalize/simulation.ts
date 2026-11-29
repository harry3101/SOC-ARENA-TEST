import type {
  AttackerProgress,
  NextPhaseInfo,
  PhaseInfo,
  Simulation,
} from "@/types/api";
import {
  asRecord,
  isRecord,
  pickNullableNumber,
  pickNumber,
  pickString,
  pickStringList,
  unwrapObject,
} from "@/lib/normalize/common";

function normalizeAttackerProgress(payload: unknown): AttackerProgress | null {
  if (!isRecord(payload)) return null;
  const percentage = pickNumber(payload, [
    "percentage",
    "percent",
    "progress_percentage",
    "progress",
  ]);
  return {
    percentage,
    avatarPosition: pickNumber(payload, [
      "avatar_position",
      "avatarPosition",
      "percentage",
    ]),
    avatarUrl: pickString(payload, ["avatar_url", "avatarUrl", "avatar"]),
    stageIndex: pickNumber(payload, ["stage_index", "stageIndex"]),
    stageLabel: pickString(payload, ["stage_label", "stageLabel", "stage"]),
    completedTasks: pickNumber(payload, ["completed_tasks", "completedTasks"]),
    totalTasks: pickNumber(payload, ["total_tasks", "totalTasks"]),
    status: pickString(payload, ["status", "state"]),
  };
}

function normalizePhase(payload: unknown): PhaseInfo | null {
  if (!isRecord(payload)) return null;
  const raw = unwrapObject(payload, ["phase", "data"]);
  const id = pickString(raw, ["id", "phase_id"]);
  if (!id) return null;

  const durationSeconds = pickNumber(raw, [
    "duration_seconds",
    "duration",
    "total_seconds",
  ]);
  const elapsedSeconds = pickNumber(raw, [
    "elapsed_seconds",
    "elapsed",
    "seconds_elapsed",
  ]);
  const remainingSeconds = pickNumber(
    raw,
    ["remaining_seconds", "remaining", "seconds_remaining"],
    Math.max(0, durationSeconds - elapsedSeconds),
  );

  return {
    id,
    name: pickString(raw, ["name", "title", "phase_name"]) ?? id,
    description: pickString(raw, ["description", "summary", "brief"]) ?? "",
    objectives: pickStringList(raw, ["objectives", "goals", "tasks"]),
    questionIds: pickStringList(raw, ["question_ids", "questions"]),
    index: pickNumber(raw, ["index", "order", "phase_index"], 1),
    totalPhases: pickNumber(raw, ["total_phases", "phase_count"], 1),
    startedAt: pickString(raw, ["started_at", "phase_started_at", "start_time"]),
    durationSeconds,
    elapsedSeconds,
    remainingSeconds,
    progressPercentage: pickNumber(raw, [
      "progress_percentage",
      "percent_complete",
      "progress",
    ]),
    status: pickString(raw, ["status", "state"]) ?? "pending",
  };
}

function normalizeNextPhase(payload: unknown): NextPhaseInfo | null {
  if (!isRecord(payload)) return null;
  const raw = unwrapObject(payload, ["phase", "data"]);
  const id = pickString(raw, ["id", "phase_id"]);
  if (!id) return null;

  return {
    id,
    name: pickString(raw, ["name", "title", "phase_name"]) ?? id,
    description: pickString(raw, ["description", "summary", "brief"]) ?? "",
    objectives: pickStringList(raw, ["objectives", "goals", "tasks"]),
    questionIds: pickStringList(raw, ["question_ids", "questions"]),
    index: pickNumber(raw, ["index", "order", "phase_index"], 1),
    totalPhases: pickNumber(raw, ["total_phases", "phase_count"], 1),
    durationSeconds: pickNumber(raw, [
      "duration_seconds",
      "duration",
      "total_seconds",
    ]),
    startsInSeconds: pickNullableNumber(raw, [
      "starts_in_seconds",
      "starts_in",
    ]),
  };
}

export function normalizeSimulation(payload: unknown): Simulation | null {
  const outer = asRecord(payload);
  const raw = pickString(outer, ["scenario_id", "status"])
    ? outer
    : unwrapObject(payload, ["data"]);
  const scenarioId = pickString(raw, ["scenario_id", "scenarioId", "id"]);
  if (!scenarioId) return null;

  const timing = asRecord(raw.simulation);
  const elapsedSeconds = pickNumber(
    timing,
    ["elapsed_seconds", "elapsed"],
    pickNumber(raw, ["elapsed_seconds", "elapsed"]),
  );
  const durationSeconds = pickNumber(
    timing,
    ["duration_seconds", "duration"],
    pickNumber(raw, ["duration_seconds", "duration"]),
  );

  return {
    scenarioId,
    scenarioName: pickString(raw, ["scenario_name", "name"]),
    status: pickString(raw, ["status", "state"]) ?? "idle",
    mode: pickString(raw, ["mode", "simulation_mode"]) ?? "normal",
    runId: pickString(raw, ["run_id", "runId"]),
    startedAt: pickString(raw, ["started_at", "start_time"]),
    stoppedAt: pickString(raw, ["stopped_at", "stop_time"]),
    phaseCount: pickNumber(raw, ["phase_count", "total_phases"]),
    questionCount: pickNumber(raw, ["question_count", "total_questions"]),
    totalPoints: pickNumber(raw, ["total_points", "max_score"]),
    currentPhase: normalizePhase(raw.current_phase),
    nextPhase: normalizeNextPhase(raw.next_phase),
    elapsedSeconds,
    durationSeconds,
    progressPercentage: pickNumber(
      timing,
      ["progress_percentage", "percent_complete", "progress"],
      pickNumber(raw, ["progress_percentage"]),
    ),
    attackerProgress: normalizeAttackerProgress(
      raw.attacker_progress ?? raw.attackerProgress,
    ),
    serverTime: pickString(raw, ["server_time", "serverTime"]),
    raw,
  };
}
