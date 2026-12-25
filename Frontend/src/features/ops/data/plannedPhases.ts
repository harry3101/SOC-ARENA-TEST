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
    name: "Phishing-to-Session Hijack",
    mitre: "TA0001 // INITIAL ACCESS",
    durationSeconds: 1200,
    logDelayMs: 10600,
    logPaceLabel: "1 event / 10.6s",
    summary:
      "IdP SignInLogs, OAuth AuditLogs, and proxy logs modeling impossible travel, TokenReplay, and MailboxRuleCreated -> ForwardAll.",
    objectives: [
      "Identify the compromised corporate user account and phishing domain.",
      "Trace the impossible-travel TokenReplay and external forwarding rule.",
    ],
    milestones: [
      { time: "09:10:00", text: "Suspicious session replay tied to sess_98f2a on WS-014" },
    ],
  },
  {
    id: 2,
    code: "PHASE 02",
    name: "Exposed Service-to-Lateral Pivot",
    mitre: "TA0008 // LATERAL MOVEMENT",
    durationSeconds: 1200,
    logDelayMs: 10600,
    logPaceLabel: "1 event / 10.6s",
    summary:
      "Edge HTTP upload (POST /api/upload), nginx->/bin/sh child shell recon, Zeek internal port scan to 10.20.4.0/24, and SSH lateral hop as svc_web.",
    objectives: [
      "Identify the uploaded script and nginx child shell command on WEB-DMZ-01.",
      "Trace the internal subnet scan and SSH publickey pivot to SRV-APP-04.",
    ],
    milestones: [
      { time: "09:15:00", text: "HTTP upload & lateral SSH pivot from WEB-DMZ-01 to SRV-APP-04" },
    ],
  },
  {
    id: 3,
    code: "PHASE 03",
    name: "Secret Staging-to-Encoded Payload",
    mitre: "TA0009 // COLLECTION",
    durationSeconds: 1200,
    logDelayMs: 10600,
    logPaceLabel: "1 event / 10.6s",
    summary:
      "PowerShell EID 4104 / auditd logs containing an encrypted secret blob paired with /evidence/backup_helper.conf (AES-128-CBC + XOR 0x4F).",
    objectives: [
      "Identify the staging host, config artifact, and hidden cache directory.",
      "Trace the db_admin bulk export and staged archive on SRV-APP-04.",
    ],
    milestones: [
      { time: "09:20:00", text: "Encrypted staging and archive creation on SRV-APP-04" },
    ],
  },
  {
    id: 4,
    code: "PHASE 04",
    name: "Command Tunnel-to-Encrypted Artifact",
    mitre: "TA0011 // COMMAND & CONTROL",
    durationSeconds: 1200,
    logDelayMs: 10600,
    logPaceLabel: "1 event / 10.6s",
    summary:
      "Anomalous proxy User-Agent and DNS TXT ciphertext paired with dropped /evidence/sync_decoder.py keyed from Attack 3 output.",
    objectives: [
      "Locate /evidence/sync_decoder.py, DNS A/TXT records, and proxy heartbeat.",
      "Decode the RC4 blob to reveal the C2 ingest destination URI.",
    ],
    milestones: [
      { time: "09:25:00", text: "DNS TXT & SyncClient/2.1 C2 beacon from SRV-APP-04" },
    ],
  },
  {
    id: 5,
    code: "PHASE 05",
    name: "Data Exfiltration-to-Service Disruption",
    mitre: "TA0010 // EXFILTRATION",
    durationSeconds: 1200,
    logDelayMs: 10600,
    logPaceLabel: "1 event / 10.6s",
    summary:
      "Full-chain IOC synthesis, bulk egress byte spike to decoded destination, backup service disruption, and host isolation containment.",
    objectives: [
      "Confirm bulk exfiltration to 203.0.113.80 and backup disruption on DB-SRV-01.",
      "Identify the IdP containment action that revoked sess_98f2a.",
    ],
    milestones: [
      { time: "09:30:00", text: "Bulk egress, backup disruption, and RevokeSession containment" },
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
