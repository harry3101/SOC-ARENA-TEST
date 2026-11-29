import { Target } from "lucide-react";

import { Card, CardHeader } from "@/components/ui/Card";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { SkeletonRows } from "@/components/ui/Feedback";
import type { Progress } from "@/types/api";
import { formatPercent, pluralize } from "@/lib/format";

export function ProgressCard({
  progress,
  loading,
}: {
  progress: Progress | null;
  loading: boolean;
}) {
  if (loading && !progress) {
    return (
      <Card>
        <CardHeader
          title="Progress"
          description="Scenario completion"
          icon={<Target className="h-4 w-4" />}
        />
        <SkeletonRows rows={3} />
      </Card>
    );
  }

  const percentage = progress?.completionPercentage ?? 0;
  const completed = progress?.completedQuestions ?? 0;
  const total = progress?.totalQuestions ?? 0;

  return (
    <Card>
      <CardHeader
        title="Progress"
        description="Scenario completion and question coverage"
        icon={<Target className="h-4 w-4" />}
      />
      <div className="space-y-4 p-5">
        <div className="flex items-end justify-between gap-3">
          <p className="text-3xl font-semibold tracking-tight text-arena-text">
            {progress ? formatPercent(percentage) : "—"}
          </p>
          <p className="text-xs text-arena-muted">
            {progress
              ? `${completed} of ${total} ${pluralize(total, "question")}`
              : "Awaiting progress"}
          </p>
        </div>
        <ProgressBar
          value={percentage}
          tone={percentage >= 100 ? "success" : "accent"}
          label="Scenario progress"
        />
        <div className="grid grid-cols-2 gap-2 text-center">
          <div className="rounded-lg border border-arena-border-soft bg-arena-panel-2/50 px-3 py-2">
            <p className="text-lg font-semibold text-arena-green">{completed}</p>
            <p className="text-[10px] uppercase tracking-[0.14em] text-arena-dim">
              Completed
            </p>
          </div>
          <div className="rounded-lg border border-arena-border-soft bg-arena-panel-2/50 px-3 py-2">
            <p className="text-lg font-semibold text-arena-amber">
              {progress?.remainingQuestions ?? "—"}
            </p>
            <p className="text-[10px] uppercase tracking-[0.14em] text-arena-dim">
              Remaining
            </p>
          </div>
        </div>
      </div>
    </Card>
  );
}
