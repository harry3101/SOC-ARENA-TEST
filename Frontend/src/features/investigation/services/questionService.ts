import { apiGet, apiPost } from "@/services/apiClient";
import {
  normalizeHints,
  normalizeQuestions,
  normalizeSubmission,
} from "@/lib/normalize";
import type {
  AnswerValue,
  Hint,
  Question,
  SubmissionResult,
} from "@/types/api";

export async function getQuestions(
  scenarioId: string,
  participantId?: string,
  force = false,
): Promise<Question[]> {
  const query = new URLSearchParams({ scenario_id: scenarioId });
  if (participantId) query.set("participant_id", participantId);
  const payload = await apiGet<unknown>(`/api/questions?${query.toString()}`, {
    force,
  });
  return normalizeQuestions(payload, scenarioId);
}

export async function getHints(
  questionId: string,
  force = false,
): Promise<Hint[]> {
  const payload = await apiGet<unknown>(
    `/api/questions/${encodeURIComponent(questionId)}/hints`,
    { force },
  );
  return normalizeHints(payload);
}

export async function submitAnswer(
  questionId: string,
  answer: AnswerValue,
  participantId?: string,
): Promise<SubmissionResult> {
  const body: { answer: AnswerValue; participant_id?: string } = { answer };
  if (participantId) body.participant_id = participantId;
  const payload = await apiPost<unknown>(
    `/api/questions/${encodeURIComponent(questionId)}/submit`,
    body,
  );
  return normalizeSubmission(payload);
}
