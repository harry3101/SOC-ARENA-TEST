/**
 * Extract the kill-chain phase number from ids like PHASE-03 or P03-Q001.
 * Prefer an explicit PHASE-XX token so ids such as SOC-IDS-001-PHASE-03-0001
 * do not collapse to 1 via the leading scenario digits.
 */
export function phaseNumberFromId(phaseId?: string | null): number | null {
  if (!phaseId) return null;
  const explicit = /PHASE[-_\s]?0*(\d+)/i.exec(phaseId);
  if (explicit) {
    const value = Number(explicit[1]);
    return Number.isFinite(value) && value > 0 ? value : null;
  }
  const prefixed = /^P0*(\d+)(?:-|$)/i.exec(phaseId.trim());
  if (prefixed) {
    const value = Number(prefixed[1]);
    return Number.isFinite(value) && value > 0 ? value : null;
  }
  return null;
}

export function phaseCodeFromNumber(phaseNumber: number): string {
  return `PHASE-${String(phaseNumber).padStart(2, "0")}`;
}
