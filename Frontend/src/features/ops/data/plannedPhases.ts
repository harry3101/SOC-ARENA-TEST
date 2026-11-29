import type { PlannedPhase } from "@/features/ops/types";
import { fetchScenarioPhases } from "@/features/ops/services/phaseIntelligenceService";
import { SCENARIO_ID } from "@/lib/config";

/**
 * Fallback plan used only until `/api/scenarios/{id}/phases` hydrates.
 * Names/summaries match SOC-IDS-001 phase-log-brief + subphase-counts PDFs.
 */
export const FALLBACK_PLANNED_PHASES: PlannedPhase[] = [
  {
    id: 1,
    code: "PHASE 01",
    name: "Initial Script Execution & Workstation Foothold",
    mitre: "TA0001 // INITIAL ACCESS",
    durationSeconds: 900,
    logDelayMs: 3200,
    logPaceLabel: "1 event / 3.2s",
    summary:
      "PowerShell execution establishes the workstation foothold and begins host/network discovery.",
    objectives: [
      "Identify the initial host where script activity established entry.",
      "Identify the scripting interpreter involved in the initial foothold.",
    ],
    milestones: [
      { time: "09:10:00", text: "PowerShell foothold activity on WS-014" },
    ],
  },
  {
    id: 2,
    code: "PHASE 02",
    name: "Direct Access & IDS Detection Rule Suppression",
    mitre: "TA0005 // DEFENSE EVASION",
    durationSeconds: 1200,
    logDelayMs: 2400,
    logPaceLabel: "1 event / 2.4s",
    summary:
      "SSH access reaches the IDS; telemetry records rule inspection, suppression changes, and rule reload.",
    objectives: [
      "Identify the IDS sensor destination IP reached via SSH.",
      "Identify Suricata rule / threshold tampering.",
    ],
    milestones: [
      { time: "09:15:00", text: "SSH pivot from WS-014 to IDS-SENSOR-01" },
    ],
  },
  {
    id: 3,
    code: "PHASE 03",
    name: "Internal Server Remote Access & Administration",
    mitre: "TA0008 // LATERAL MOVEMENT",
    durationSeconds: 1200,
    logDelayMs: 2000,
    logPaceLabel: "1 event / 2.0s",
    summary:
      "The compromised IDS session pivots to the internal server and changes account privileges.",
    objectives: [
      "Trace remote access from the IDS into the internal server segment.",
    ],
    milestones: [
      { time: "09:20:00", text: "Lateral movement into SRV-INT-01" },
    ],
  },
  {
    id: 4,
    code: "PHASE 04",
    name: "Database Server Access & Remote File Transfer",
    mitre: "TA0009 // COLLECTION",
    durationSeconds: 900,
    logDelayMs: 1800,
    logPaceLabel: "1 event / 1.8s",
    summary:
      "A database service account queries customer data and exports records to the application server.",
    objectives: [
      "Identify bulk data access / collection activity.",
    ],
    milestones: [
      { time: "09:25:00", text: "Database export on DB-SRV-01 / SRV-INT-01" },
    ],
  },
  {
    id: 5,
    code: "PHASE 05",
    name: "Archive Creation & External Transfer",
    mitre: "TA0010 // EXFILTRATION",
    durationSeconds: 900,
    logDelayMs: 1500,
    logPaceLabel: "1 event / 1.5s",
    summary:
      "The exported file is archived and sent in an outbound HTTP transfer attempt.",
    objectives: [
      "Identify archive staging and outbound transfer telemetry.",
    ],
    milestones: [
      { time: "09:30:00", text: "Archive creation and external transfer" },
    ],
  },
];

/** Mutable live plan — replaced by backend phase intelligence after hydrate. */
export let PLANNED_PHASES: PlannedPhase[] = FALLBACK_PLANNED_PHASES.map(
  (phase) => ({ ...phase, objectives: [...phase.objectives], milestones: [...phase.milestones] }),
);

let hydratePromise: Promise<PlannedPhase[]> | null = null;
let hydrateListeners = new Set<() => void>();

export function subscribePlannedPhases(listener: () => void): () => void {
  hydrateListeners.add(listener);
  return () => {
    hydrateListeners.delete(listener);
  };
}

function notifyPlannedPhases(): void {
  for (const listener of hydrateListeners) listener();
}

export function replacePlannedPhases(phases: PlannedPhase[]): void {
  if (!phases.length) return;
  PLANNED_PHASES = phases;
  notifyPlannedPhases();
}

/** Pull Nagasai/Pratiksha phase intelligence from the backend once. */
export async function hydratePlannedPhases(
  scenarioId: string = SCENARIO_ID,
): Promise<PlannedPhase[]> {
  if (!hydratePromise) {
    hydratePromise = fetchScenarioPhases(scenarioId)
      .then((phases) => {
        replacePlannedPhases(phases);
        return phases;
      })
      .catch((error) => {
        hydratePromise = null;
        throw error;
      });
  }
  return hydratePromise;
}

export function plannedPhase(phaseId: number): PlannedPhase {
  return PLANNED_PHASES.find((phase) => phase.id === phaseId) ?? PLANNED_PHASES[0];
}

export function plannedPhaseDuration(phaseId: number): number {
  return plannedPhase(phaseId).durationSeconds;
}
