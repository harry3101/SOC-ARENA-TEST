import { CheckCircle2, History, XCircle } from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Card, CardHeader } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/Feedback";
import type { SubmissionHistoryItem } from "@/types/api";
import { formatTimestamp } from "@/lib/format";

export function SubmissionHistory({
  submissions,
}: {
  submissions: SubmissionHistoryItem[];
}) {
  return (
    <Card>
      <CardHeader
        title="Submission history"
        description="Reported by GET /api/progress when available"
        icon={<History className="h-4 w-4" />}
      />
      {submissions.length === 0 ? (
        <EmptyState
          title="No submissions reported"
          description="The backend has not returned submission history for this scenario. Progress remains available above."
          icon={<History className="h-5 w-5" />}
          className="min-h-40"
        />
      ) : (
        <ul className="divide-y divide-arena-border-soft">
          {submissions.slice(0, 8).map((item) => (
            <li
              key={item.id}
              className="flex flex-wrap items-center justify-between gap-2 px-5 py-2.5"
            >
              <div className="flex min-w-0 items-center gap-2">
                <span
                  className={
                    item.correct
                      ? "grid h-6 w-6 place-items-center rounded-full bg-arena-green/10 text-arena-green"
                      : "grid h-6 w-6 place-items-center rounded-full bg-arena-red/10 text-arena-red"
                  }
                >
                  {item.correct ? (
                    <CheckCircle2 className="h-3.5 w-3.5" />
                  ) : (
                    <XCircle className="h-3.5 w-3.5" />
                  )}
                </span>
                <div className="min-w-0">
                  <p className="truncate font-mono text-xs text-arena-text">
                    {item.questionId ?? item.id}
                  </p>
                  <p className="text-[10px] text-arena-dim">
                    {formatTimestamp(item.submittedAt)}
                  </p>
                </div>
              </div>
              <Badge
                tone={
                  item.pointsAwarded && item.pointsAwarded > 0
                    ? "success"
                    : item.pointsAwarded && item.pointsAwarded < 0
                      ? "danger"
                      : "neutral"
                }
              >
                {item.pointsAwarded !== undefined
                  ? `${item.pointsAwarded} pts`
                  : "No points"}
              </Badge>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
