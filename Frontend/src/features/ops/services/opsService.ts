import { API_BASE_URL } from "@/lib/config";
import { apiGet, apiPost, apiPut } from "@/services/apiClient";
import type { OpsState } from "@/features/ops/types";

export interface FinishReportItem {
  filename: string;
  format: string;
  kind?: "finish" | "reset";
  label?: string;
  sizeBytes: number;
  createdAt: number;
  participantCount: number | null;
}

export type OpsPhaseAction =
  | "start"
  | "pause"
  | "resume"
  | "restart"
  | "complete";

function asOpsState(payload: unknown): OpsState {
  return payload as OpsState;
}

export async function fetchOpsState(scenarioId: string): Promise<OpsState> {
  const query = new URLSearchParams({ scenario_id: scenarioId });
  const payload = await apiGet<unknown>(`/api/ops/state?${query.toString()}`, {
    force: true,
    ttlMs: 0,
  });
  return asOpsState(payload);
}

export async function setOpsGlobalLock(
  scenarioId: string,
  locked: boolean,
): Promise<OpsState> {
  const payload = await apiPost<unknown>("/api/ops/lock", {
    scenario_id: scenarioId,
    locked,
  });
  return asOpsState(payload);
}

export async function setOpsWelcomeGate(
  scenarioId: string,
  enabled: boolean,
  options?: {
    startsAtMs?: number | null;
    durationMinutes?: number | null;
  },
): Promise<OpsState> {
  const payload = await apiPost<unknown>("/api/ops/welcome", {
    scenario_id: scenarioId,
    enabled,
    starts_at_ms: options?.startsAtMs ?? null,
    duration_minutes: options?.durationMinutes ?? null,
  });
  return asOpsState(payload);
}

export async function setOpsFinishGate(
  scenarioId: string,
  enabled: boolean,
): Promise<OpsState> {
  const payload = await apiPost<unknown>("/api/ops/finish", {
    scenario_id: scenarioId,
    enabled,
  });
  return asOpsState(payload);
}

export async function fetchFinishReports(
  scenarioId: string,
): Promise<FinishReportItem[]> {
  const query = new URLSearchParams({ scenario_id: scenarioId });
  const payload = await apiGet<{ reports?: FinishReportItem[] }>(
    `/api/ops/finish/reports?${query.toString()}`,
    { force: true, ttlMs: 0 },
  );
  return Array.isArray(payload?.reports) ? payload.reports : [];
}

export function getFinishReportDownloadUrl(filename: string): string {
  return `${API_BASE_URL}/api/ops/finish/download/${encodeURIComponent(filename)}`;
}

export async function applyOpsPhaseAction(
  scenarioId: string,
  phaseId: number,
  action: OpsPhaseAction,
): Promise<OpsState> {
  const payload = await apiPost<unknown>("/api/ops/phase", {
    scenario_id: scenarioId,
    phase_id: phaseId,
    action,
  });
  return asOpsState(payload);
}

export async function resetOpsState(scenarioId: string): Promise<OpsState> {
  const payload = await apiPost<unknown>("/api/ops/reset", {
    scenario_id: scenarioId,
  });
  return asOpsState(payload);
}

export async function setOpsParticipantBlock(
  scenarioId: string,
  participantId: string,
  blocked: boolean,
): Promise<OpsState> {
  const payload = await apiPost<unknown>("/api/ops/block", {
    scenario_id: scenarioId,
    participant_id: participantId,
    blocked,
  });
  return asOpsState(payload);
}

export async function putOpsState(
  scenarioId: string,
  state: OpsState,
): Promise<OpsState> {
  const payload = await apiPut<unknown>("/api/ops/state", {
    scenario_id: scenarioId,
    state,
  });
  return asOpsState(payload);
}
