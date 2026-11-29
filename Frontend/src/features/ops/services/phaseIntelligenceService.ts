import { API_BASE_URL, SCENARIO_ID } from "@/lib/config";
import type { PlannedPhase } from "@/features/ops/types";

interface BackendPhase {
  id?: number;
  code?: string;
  phase_id?: string;
  name?: string;
  mitre?: string;
  duration_seconds?: number;
  log_delay_ms?: number;
  log_pace_label?: string;
  summary?: string;
  objectives?: string[];
  milestones?: Array<{ time?: string; text?: string }>;
}

interface PhasesResponse {
  scenario_id?: string;
  phase_count?: number;
  phases?: BackendPhase[];
}

function mapPhase(raw: BackendPhase, index: number): PlannedPhase {
  const id = Number(raw.id ?? index + 1) || index + 1;
  const logDelayMs = Number(raw.log_delay_ms ?? 2000) || 2000;
  return {
    id,
    code: raw.code ?? `PHASE ${String(id).padStart(2, "0")}`,
    name: raw.name ?? `Phase ${id}`,
    mitre: raw.mitre ?? `PHASE ${String(id).padStart(2, "0")}`,
    durationSeconds: Number(raw.duration_seconds ?? 900) || 900,
    logDelayMs,
    logPaceLabel: raw.log_pace_label ?? `1 event / ${(logDelayMs / 1000).toFixed(1)}s`,
    summary: raw.summary ?? "",
    objectives: Array.isArray(raw.objectives)
      ? raw.objectives.filter((item): item is string => typeof item === "string")
      : [],
    milestones: Array.isArray(raw.milestones)
      ? raw.milestones
          .filter((item) => item && typeof item.text === "string")
          .map((item) => ({
            time: String(item.time ?? ""),
            text: String(item.text ?? ""),
          }))
      : [],
  };
}

/** Load Nagasai+Pratiksha phase intelligence from the backend. */
export async function fetchScenarioPhases(
  scenarioId: string = SCENARIO_ID,
): Promise<PlannedPhase[]> {
  const response = await fetch(
    `${API_BASE_URL}/api/scenarios/${encodeURIComponent(scenarioId)}/phases`,
    { headers: { Accept: "application/json" } },
  );
  if (!response.ok) {
    throw new Error(`Phase intelligence failed (${response.status})`);
  }
  const payload = (await response.json()) as PhasesResponse;
  const phases = Array.isArray(payload.phases) ? payload.phases : [];
  if (phases.length === 0) {
    throw new Error("Phase intelligence returned no phases");
  }
  return phases.map(mapPhase);
}
