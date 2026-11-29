import { apiGet, apiPost, invalidateApiCache } from "@/services/apiClient";
import {
  normalizeSupportLogs,
  normalizeSupportOverview,
  normalizeSupportRun,
  normalizeSupportStop,
} from "@/lib/normalize";
import type {
  SimulationMode,
  SupportLogs,
  SupportOverview,
  SupportRunResult,
  SupportStopResult,
} from "@/types/api";

function invalidateSupport() {
  invalidateApiCache("/api/support");
  invalidateApiCache("/api/progress");
  invalidateApiCache("/api/leaderboard");
  invalidateApiCache("/api/questions");
  invalidateApiCache("/api/simulation");
}

export async function getSupportOverview(
  scenarioId: string,
  force = false,
): Promise<SupportOverview> {
  const query = new URLSearchParams({ scenario_id: scenarioId });
  const payload = await apiGet<unknown>(
    `/api/support/overview?${query.toString()}`,
    { force, ttlMs: 2_000 },
  );
  return normalizeSupportOverview(payload);
}

export async function getSupportLogs(
  lines = 200,
  force = true,
): Promise<SupportLogs> {
  const query = new URLSearchParams({ lines: String(lines) });
  const payload = await apiGet<unknown>(
    `/api/support/logs?${query.toString()}`,
    { force, ttlMs: 1_000 },
  );
  return normalizeSupportLogs(payload);
}

export async function runSupportSimulation(
  scenarioId: string,
  mode: SimulationMode,
): Promise<SupportRunResult> {
  const payload = await apiPost<unknown>("/api/support/run", {
    scenario_id: scenarioId,
    mode,
  });
  invalidateSupport();
  return normalizeSupportRun(payload);
}

export async function stopSupportSimulation(
  scenarioId: string,
): Promise<SupportStopResult> {
  const payload = await apiPost<unknown>("/api/support/stop", {
    scenario_id: scenarioId,
  });
  invalidateSupport();
  return normalizeSupportStop(payload);
}

export async function registerSupportParticipant(
  participantId: string,
  displayName?: string,
): Promise<unknown> {
  const payload = await apiPost<unknown>("/api/support/participants", {
    participant_id: participantId,
    display_name: displayName || undefined,
  });
  invalidateSupport();
  return payload;
}

export async function terminateSupportParticipant(
  participantId: string,
): Promise<unknown> {
  const payload = await apiPost<unknown>(
    `/api/support/participants/${encodeURIComponent(participantId)}/terminate`,
  );
  invalidateSupport();
  return payload;
}

export async function reinstateSupportParticipant(
  participantId: string,
): Promise<unknown> {
  const payload = await apiPost<unknown>(
    `/api/support/participants/${encodeURIComponent(participantId)}/reinstate`,
  );
  invalidateSupport();
  return payload;
}

export async function resetSupportParticipant(
  scenarioId: string,
  participantId: string,
): Promise<unknown> {
  const payload = await apiPost<unknown>(
    `/api/support/participants/${encodeURIComponent(participantId)}/reset`,
    { scenario_id: scenarioId },
  );
  invalidateSupport();
  return payload;
}
