import { apiGet } from "@/services/apiClient";
import { normalizeLeaderboard } from "@/lib/normalize";
import type { Leaderboard } from "@/types/api";

export async function getLeaderboard(
  scenarioId: string,
  participantId?: string,
  force = false,
): Promise<Leaderboard> {
  const query = new URLSearchParams({ scenario_id: scenarioId });
  if (participantId) query.set("participant_id", participantId);
  const payload = await apiGet<unknown>(`/api/leaderboard?${query.toString()}`, {
    force,
    ttlMs: 0,
  });
  return normalizeLeaderboard(payload);
}
