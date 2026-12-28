import type { LeaderboardEntry } from "@/types/api";

export const DISPLAY_PARTICIPANT_COUNT = 100;

/**
 * Authorized participant IDs used strictly for client-side standings ranking.
 * Ranks are calculated exclusively among these participants.
 */
const AUTHORIZED_PARTICIPANT_IDS = new Set<string>([
  "hareesh181",
  "sachin_3112",
]);

export interface ArenaStandingsSummary {
  ranked: LeaderboardEntry[];
  top10: LeaderboardEntry[];
  current: LeaderboardEntry | null;
  totalDisplayCount: number;
}

export function buildArenaStandings(
  liveEntries: LeaderboardEntry[],
  participantId: string,
): ArenaStandingsSummary {
  const normalizedSelf = participantId.trim().toLowerCase();

  // Rank strictly among active invited participants.
  const eligible = liveEntries.filter((entry) => {
    if ((entry.status ?? "").toLowerCase() === "terminated") return false;
    const id = entry.participantId.trim().toLowerCase();
    return AUTHORIZED_PARTICIPANT_IDS.has(id);
  });

  // Sort strictly by points descending, then completed questions, submission time, then name.
  eligible.sort((left, right) => {
    if (right.score !== left.score) return right.score - left.score;
    if (right.completedQuestions !== left.completedQuestions) {
      return right.completedQuestions - left.completedQuestions;
    }
    const leftTime = left.lastSubmissionAt
      ? Date.parse(left.lastSubmissionAt)
      : Number.MAX_SAFE_INTEGER;
    const rightTime = right.lastSubmissionAt
      ? Date.parse(right.lastSubmissionAt)
      : Number.MAX_SAFE_INTEGER;
    if (leftTime !== rightTime) return leftTime - rightTime;
    return (left.displayName || left.participantId).localeCompare(
      right.displayName || right.participantId,
    );
  });

  // Sequential ranks (#1, #2, #3, ...) ordered strictly by live score descending,
  // then completed questions, earliest submission timestamp, and display name.
  const ranked: LeaderboardEntry[] = eligible.map((entry, index) => {
    const isSelf =
      normalizedSelf.length > 0
        ? entry.participantId.trim().toLowerCase() === normalizedSelf
        : Boolean(entry.isCurrentParticipant);
    return {
      ...entry,
      rank: index + 1,
      isCurrentParticipant: isSelf,
    };
  });

  const current =
    ranked.find((entry) => entry.isCurrentParticipant) ??
    liveEntries.find(
      (entry) =>
        normalizedSelf.length > 0 &&
        entry.participantId.trim().toLowerCase() === normalizedSelf,
    ) ??
    null;

  return {
    ranked,
    top10: ranked.slice(0, 10),
    current,
    totalDisplayCount: Math.max(DISPLAY_PARTICIPANT_COUNT, ranked.length),
  };
}
