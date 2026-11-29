import { apiGet } from "@/services/apiClient";
import { normalizeProgress } from "@/lib/normalize";
import type { Progress } from "@/types/api";

export async function getProgress(
  scenarioId: string,
  participantId?: string,
  fallbackTotalQuestions = 0,
  force = false,
): Promise<Progress> {
  const query = new URLSearchParams({ scenario_id: scenarioId });
  if (participantId) query.set("participant_id", participantId);
  const payload = await apiGet<unknown>(`/api/progress?${query.toString()}`, {
    force,
  });
  return normalizeProgress(payload, fallbackTotalQuestions);
}
