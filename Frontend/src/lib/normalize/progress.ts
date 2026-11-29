import type {
  Progress,
  SubmissionHistoryItem,
  SubmissionResult,
} from "@/types/api";
import {
  isRecord,
  pickBoolean,
  pickNumber,
  pickString,
  unwrapList,
  unwrapObject,
} from "@/lib/normalize/common";

export function normalizeSubmission(payload: unknown): SubmissionResult {
  const raw = unwrapObject(payload, ["result", "data"]);
  const correct = pickBoolean(raw, ["correct", "is_correct"]);
  if (correct === undefined) {
    throw new Error(
      "The backend submission response did not include a `correct` field. Coordinate the response schema with the backend owner.",
    );
  }

  const totalScore = pickNumber(
    raw,
    ["total_score", "new_total_score", "score"],
    Number.NaN,
  );

  return {
    correct,
    pointsAwarded: pickNumber(raw, [
      "points_awarded",
      "awarded_points",
      "points",
    ]),
    totalScore: Number.isFinite(totalScore) ? totalScore : undefined,
    questionCompleted:
      pickBoolean(raw, ["question_completed", "completed", "is_completed"]) ??
      correct,
    message: pickString(raw, ["message", "feedback", "detail"]),
    raw,
  };
}

function normalizeSubmissionHistory(payload: unknown): SubmissionHistoryItem[] {
  const { items } = unwrapList(payload, [
    "submissions",
    "submission_history",
    "history",
  ]);

  return items
    .map((item, index): SubmissionHistoryItem | null => {
      if (!isRecord(item)) return null;
      const raw = unwrapObject(item, ["submission", "data"]);
      const id =
        pickString(raw, ["id", "submission_id"]) ?? `submission-${index + 1}`;
      return {
        id,
        questionId: pickString(raw, ["question_id", "questionId"]),
        submittedAt: pickString(raw, [
          "submitted_at",
          "timestamp",
          "created_at",
          "time",
        ]),
        correct: pickBoolean(raw, ["correct", "is_correct"]),
        pointsAwarded: pickNumber(raw, [
          "points_awarded",
          "awarded_points",
          "points",
        ]),
      };
    })
    .filter((item): item is SubmissionHistoryItem => Boolean(item))
    .sort((a, b) => {
      const left = a.submittedAt ? Date.parse(a.submittedAt) : 0;
      const right = b.submittedAt ? Date.parse(b.submittedAt) : 0;
      return right - left;
    });
}

export function normalizeProgress(
  payload: unknown,
  fallbackTotalQuestions: number,
): Progress {
  const raw = unwrapObject(payload, ["progress", "data"]);
  const totalQuestions =
    pickNumber(raw, ["total_questions", "question_count", "total"], 0) ||
    fallbackTotalQuestions;
  const completedQuestions = pickNumber(raw, [
    "completed_questions",
    "questions_completed",
    "completed",
    "completed_count",
  ]);
  const remainingQuestions =
    pickNumber(raw, ["remaining_questions", "remaining"], Number.NaN) ||
    Math.max(0, totalQuestions - completedQuestions);

  // The backend already returns completion as a 0-100 percentage. Only scale a
  // ratio when an explicit percentage field is absent, so `1.0` stays 1%.
  const explicitPercentage = pickNumber(
    raw,
    ["completion_percentage", "progress_percentage", "percent_complete"],
    Number.NaN,
  );
  let completionPercentage = 0;
  if (Number.isFinite(explicitPercentage)) {
    completionPercentage = explicitPercentage;
  } else {
    const ratio = pickNumber(raw, ["progress"], Number.NaN);
    if (Number.isFinite(ratio)) {
      completionPercentage = ratio > 0 && ratio <= 1 ? ratio * 100 : ratio;
    } else if (totalQuestions > 0) {
      completionPercentage = (completedQuestions / totalQuestions) * 100;
    }
  }

  // Read history from the unwrapped progress object first. Passing the outer
  // payload here silently dropped nested `progress.submissions`.
  const historySource =
    raw.submissions ??
    raw.submission_history ??
    raw.history ??
    payload;

  return {
    participantId: pickString(raw, ["participant_id", "participantId"]),
    participantName: pickString(raw, [
      "participant_name",
      "participantName",
      "display_name",
    ]),
    participantStatus: pickString(raw, ["participant_status", "participantStatus"]),
    totalScore: pickNumber(raw, [
      "total_score",
      "score",
      "earned_points",
      "points",
    ]),
    totalAvailablePoints: pickNumber(raw, [
      "total_available_points",
      "total_points",
      "available_points",
      "max_score",
    ]),
    completedQuestions,
    totalQuestions,
    remainingQuestions,
    completionPercentage,
    submissions: normalizeSubmissionHistory(historySource),
  };
}
