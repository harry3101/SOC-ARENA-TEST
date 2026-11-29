import type { Leaderboard, LeaderboardEntry } from "@/types/api";
import {
  asRecord,
  isRecord,
  pickBoolean,
  pickNumber,
  pickString,
  unwrapList,
  unwrapObject,
} from "@/lib/normalize/common";

function normalizeLeaderboardEntry(
  payload: unknown,
  index: number,
): LeaderboardEntry | null {
  if (!isRecord(payload)) return null;
  const raw = unwrapObject(payload, ["entry", "data"]);
  const participantId = pickString(raw, [
    "participant_id",
    "participantId",
    "id",
    "username",
  ]);
  if (!participantId) return null;

  return {
    rank: pickNumber(raw, ["rank", "position"], index + 1) || index + 1,
    participantId,
    displayName:
      pickString(raw, ["display_name", "name", "participant_name"]) ??
      participantId,
    status: pickString(raw, ["status", "state"]),
    score: pickNumber(raw, ["score", "total_score", "points"]),
    completedQuestions: pickNumber(raw, [
      "completed_questions",
      "questions_completed",
      "completed",
    ]),
    totalQuestions: pickNumber(raw, ["total_questions", "question_count", "total"]),
    completionPercentage: pickNumber(raw, [
      "completion_percentage",
      "completionPercentage",
    ]),
    lastSubmissionAt: pickString(raw, [
      "last_submission_at",
      "last_seen_at",
      "updated_at",
    ]),
    isCurrentParticipant:
      pickBoolean(raw, [
        "is_current_participant",
        "is_current",
        "current",
        "is_self",
      ]) ?? false,
  };
}

export function normalizeLeaderboard(payload: unknown): Leaderboard {
  const outer = asRecord(payload);
  const raw = Array.isArray(outer.entries)
    ? outer
    : unwrapObject(payload, ["leaderboard", "data"]);
  const { items } = unwrapList(raw, ["entries", "leaderboard", "items", "results"]);

  const entries = items
    .map((item, index) => normalizeLeaderboardEntry(item, index))
    .filter((entry): entry is LeaderboardEntry => Boolean(entry))
    .sort((left, right) => {
      if (right.score !== left.score) return right.score - left.score;
      return left.rank - right.rank;
    })
    .map((entry, index) => ({ ...entry, rank: entry.rank || index + 1 }));

  return {
    scenarioId:
      pickString(raw, ["scenario_id", "scenarioId"]) ??
      pickString(outer, ["scenario_id"]) ??
      "",
    entries,
    generatedAt: pickString(raw, ["generated_at", "updated_at"]),
    participantCount: pickNumber(raw, ["participant_count", "total"], entries.length),
  };
}
