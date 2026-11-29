import { apiGet } from "@/services/apiClient";
import { normalizeScenario } from "@/lib/normalize";
import type { Scenario } from "@/types/api";

export async function getScenario(
  scenarioId: string,
  force = false,
): Promise<Scenario> {
  const payload = await apiGet<unknown>(
    `/api/scenarios/${encodeURIComponent(scenarioId)}`,
    { force },
  );
  return normalizeScenario(payload, scenarioId);
}
