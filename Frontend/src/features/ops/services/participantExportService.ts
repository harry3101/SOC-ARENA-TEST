/**
 * Participant roster export.
 *
 * SheetJS/xlsx is not installed, so this uses the permitted CSV fallback. The
 * file opens directly in Excel and keeps stable column names for future XLSX
 * generation if the dependency is added later.
 */

export interface ParticipantExportRow {
  rank: number;
  displayName: string;
  participantId: string;
  email?: string;
  score: number;
  completedQuestions: number;
  accountStatus: "ACTIVE" | "BLOCKED" | "TERMINATED";
  connection: "LIVE" | "STANDBY" | "OFFLINE";
  lastSubmissionAt?: string;
}

const HEADERS = [
  "Rank",
  "Handle / Team Name",
  "Email / ID",
  "Total Points",
  "Solved Questions Count",
  "Account Status",
  "Connection Status",
  "Last Active Timestamp",
] as const;

function escapeCsv(value: unknown): string {
  const text = value == null ? "" : String(value);
  if (/[",\r\n]/.test(text)) {
    return `"${text.replace(/"/g, '""')}"`;
  }
  return text;
}

function toRow(participant: ParticipantExportRow): string[] {
  return [
    participant.rank,
    participant.displayName,
    participant.email?.trim() || participant.participantId,
    participant.score,
    participant.completedQuestions,
    participant.accountStatus,
    participant.connection,
    participant.lastSubmissionAt || "—",
  ].map(escapeCsv);
}

export function exportParticipantsToCsv(rows: ParticipantExportRow[]): string {
  const sorted = [...rows].sort((left, right) => left.rank - right.rank);
  const lines = [HEADERS.map(escapeCsv).join(",")];
  for (const participant of sorted) {
    lines.push(toRow(participant).join(","));
  }
  // BOM keeps Excel from mangling non-ASCII team names.
  return `\uFEFF${lines.join("\r\n")}\r\n`;
}

export function downloadParticipantsCsv(rows: ParticipantExportRow[]): string {
  const date = new Date().toISOString().slice(0, 10);
  const filename = `soc-arena-participants-${date}.csv`;
  const blob = new Blob([exportParticipantsToCsv(rows)], {
    type: "text/csv;charset=utf-8;",
  });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.style.display = "none";
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
  return filename;
}
