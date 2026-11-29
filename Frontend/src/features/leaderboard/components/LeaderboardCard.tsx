import { Medal, RefreshCw, Trophy } from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader } from "@/components/ui/Card";
import { ErrorState, SkeletonRows } from "@/components/ui/Feedback";
import { useArena } from "@/app/providers/arena-context";
import { cn } from "@/lib/cn";
import { formatNumber } from "@/lib/format";

const RANK_TONES = ["text-arena-amber", "text-arena-muted", "text-arena-violet"];

export function LeaderboardCard() {
  const {
    leaderboard,
    leaderboardStatus,
    leaderboardError,
    refreshLeaderboard,
  } = useArena();

  const entries = leaderboard?.entries ?? [];
  const loading = leaderboardStatus === "loading" && entries.length === 0;
  const error = leaderboardStatus === "error" && entries.length === 0;

  return (
    <Card>
      <CardHeader
        title="Leaderboard"
        description="Backend-scored standings for this scenario"
        icon={<Trophy className="h-4 w-4" />}
        action={
          <Button
            variant="ghost"
            size="sm"
            onClick={() => void refreshLeaderboard(true)}
            loading={leaderboardStatus === "loading"}
            icon={
              leaderboardStatus !== "loading" ? (
                <RefreshCw className="h-3.5 w-3.5" />
              ) : undefined
            }
          >
            Refresh
          </Button>
        }
      />

      {loading ? (
        <SkeletonRows rows={3} />
      ) : error ? (
        <ErrorState
          title="Leaderboard unavailable"
          message={
            leaderboardError ??
            "The backend leaderboard endpoint could not be loaded. No placeholder standings are shown."
          }
          onRetry={() => void refreshLeaderboard(true)}
        />
      ) : entries.length === 0 ? (
        <p className="px-5 py-6 text-center text-xs text-arena-dim">
          No scored participants yet.
        </p>
      ) : (
        <ul className="divide-y divide-arena-border-soft">
          {entries.map((entry) => (
            <li
              key={entry.participantId}
              className={cn(
                "flex items-center gap-3 px-5 py-3",
                entry.isCurrentParticipant && "bg-arena-accent/[0.05]",
              )}
            >
              <span
                className={cn(
                  "grid h-7 w-7 shrink-0 place-items-center rounded-md border border-arena-border bg-arena-panel-2 text-[11px] font-semibold",
                  RANK_TONES[entry.rank - 1] ?? "text-arena-dim",
                )}
              >
                {entry.rank <= 3 ? <Medal className="h-3.5 w-3.5" /> : entry.rank}
              </span>
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium text-arena-text">
                  {entry.displayName}
                </p>
                <p className="text-[10px] text-arena-dim">
                  {entry.completedQuestions}/{entry.totalQuestions} questions
                </p>
              </div>
              <Badge tone={entry.isCurrentParticipant ? "accent" : "neutral"}>
                {formatNumber(entry.score)} pts
              </Badge>
            </li>
          ))}
        </ul>
      )}

      {leaderboardError && entries.length > 0 ? (
        <p className="border-t border-arena-amber/20 bg-arena-amber/5 px-5 py-2 text-[11px] text-arena-amber">
          Showing the last successful standings. Refresh failed: {leaderboardError}
        </p>
      ) : null}
    </Card>
  );
}
