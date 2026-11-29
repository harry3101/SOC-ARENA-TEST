import { Award, CheckCircle2, ListChecks, Trophy } from "lucide-react";

import type { ReactNode } from "react";

import { Card, CardHeader } from "@/components/ui/Card";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { SkeletonRows } from "@/components/ui/Feedback";
import type { Progress } from "@/types/api";
import { formatNumber, formatPercent, pluralize } from "@/lib/format";

function Stat({
  label,
  value,
  hint,
  icon,
  tone = "accent",
}: {
  label: string;
  value: string;
  hint?: string;
  icon: ReactNode;
  tone?: "accent" | "blue" | "violet" | "green";
}) {
  const toneClasses = {
    accent: "text-arena-accent border-arena-accent/25 bg-arena-accent/10",
    blue: "text-arena-blue border-arena-blue/25 bg-arena-blue/10",
    violet: "text-arena-violet border-arena-violet/25 bg-arena-violet/10",
    green: "text-arena-green border-arena-green/25 bg-arena-green/10",
  }[tone];

  return (
    <div className="flex items-center gap-3">
      <span className={`grid h-9 w-9 shrink-0 place-items-center rounded-lg border ${toneClasses}`}>
        {icon}
      </span>
      <div className="min-w-0">
        <p className="text-[10px] font-semibold uppercase tracking-[0.16em] text-arena-dim">
          {label}
        </p>
        <p className="truncate text-lg font-semibold tracking-tight text-arena-text">
          {value}
        </p>
        {hint ? <p className="truncate text-[11px] text-arena-dim">{hint}</p> : null}
      </div>
    </div>
  );
}

export function ScoreCard({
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
          title="Score"
          description="Awarded by the SOC Arena backend"
          icon={<Trophy className="h-4 w-4" />}
        />
        <SkeletonRows rows={3} />
      </Card>
    );
  }

  const totalScore = progress?.totalScore;
  const totalAvailable = progress?.totalAvailablePoints;
  const scoreLabel =
    totalScore === undefined ? "—" : formatNumber(totalScore);
  const availableLabel =
    totalAvailable && totalAvailable > 0 ? formatNumber(totalAvailable) : "—";
  const completion =
    totalAvailable && totalAvailable > 0 && totalScore !== undefined
      ? (totalScore / totalAvailable) * 100
      : 0;

  return (
    <Card>
      <CardHeader
        title="Score"
        description="Awarded and verified by the SOC Arena backend"
        icon={<Trophy className="h-4 w-4" />}
      />
      <div className="space-y-4 p-5">
        <div className="flex items-end justify-between gap-3">
          <div>
            <p className="text-[10px] font-semibold uppercase tracking-[0.18em] text-arena-dim">
              Total score
            </p>
            <p className="mt-1 flex items-baseline gap-1.5">
              <span className="text-3xl font-semibold tracking-tight text-arena-text">
                {scoreLabel}
              </span>
              <span className="text-sm text-arena-dim">/ {availableLabel} pts</span>
            </p>
          </div>
          <span className="rounded-lg border border-arena-border bg-arena-panel-2 px-2.5 py-1 text-xs font-medium text-arena-muted">
            {totalAvailable && totalAvailable > 0 ? formatPercent(completion) : "—"}
          </span>
        </div>

        <ProgressBar value={completion} label="Score progress" />

        <div className="grid gap-3 sm:grid-cols-2">
          <Stat
            label="Completed"
            value={
              progress
                ? `${formatNumber(progress.completedQuestions)}/${formatNumber(
                    progress.totalQuestions,
                  )}`
                : "—"
            }
            hint={progress ? pluralize(progress.completedQuestions, "question") : undefined}
            icon={<CheckCircle2 className="h-4 w-4" />}
            tone="green"
          />
          <Stat
            label="Remaining"
            value={progress ? formatNumber(progress.remainingQuestions) : "—"}
            hint="Questions left to solve"
            icon={<ListChecks className="h-4 w-4" />}
            tone="blue"
          />
        </div>

        <div className="flex items-center gap-2 rounded-lg border border-arena-border-soft bg-arena-bg/40 px-3 py-2 text-[11px] text-arena-dim">
          <Award className="h-3.5 w-3.5 text-arena-amber" />
          <span>
            Points are only updated after a backend submission response. The frontend
            never awards score.
          </span>
        </div>
      </div>
    </Card>
  );
}

