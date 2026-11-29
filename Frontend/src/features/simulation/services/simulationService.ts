import { apiGet, apiPost } from "@/services/apiClient";
import { normalizeSimulation } from "@/lib/normalize";
import type { Simulation, SimulationMode } from "@/types/api";

export async function getSimulation(
  scenarioId: string,
  force = false,
): Promise<Simulation> {
  const query = new URLSearchParams({ scenario_id: scenarioId });
  const payload = await apiGet<unknown>(`/api/simulation/status?${query.toString()}`, {
    force,
    ttlMs: 0,
  });
  const simulation = normalizeSimulation(payload);
  if (!simulation) {
    throw new Error("The backend returned an unreadable simulation status payload.");
  }
  return simulation;
}

export async function startSimulation(
  scenarioId: string,
  mode: SimulationMode,
): Promise<Simulation> {
  const payload = await apiPost<unknown>("/api/simulation/start", {
    scenario_id: scenarioId,
    mode,
  });
  const simulation = normalizeSimulation(payload);
  if (!simulation) {
    throw new Error("The backend did not return simulation state after starting.");
  }
  return simulation;
}

export async function stopSimulation(scenarioId: string): Promise<Simulation> {
  const payload = await apiPost<unknown>("/api/simulation/stop", {
    scenario_id: scenarioId,
  });
  const simulation = normalizeSimulation(payload);
  if (!simulation) {
    throw new Error("The backend did not return simulation state after stopping.");
  }
  return simulation;
}
