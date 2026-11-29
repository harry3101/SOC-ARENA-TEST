import {
  CheckCircle2,
  CircleDollarSign,
  Info,
  Trophy,
  XCircle,
} from "lucide-react";

import type { ReactNode } from "react";

import { Badge } from "@/components/ui/Badge";
import type { SubmissionResult as SubmissionResultData } from "@/types/api";

function Metric({
  label,
  value,
  icon,
}: {
  label: string;
  value: string;
  icon: ReactNode;
}) {
  return (
    <div className="flex items-center gap-2 rounded-lg border border-arena-border-soft bg-arena-bg/40 px-3 py-2">
      <span className="text-arena-dim">{icon}</span>
      <div>
        <p className="text-[10px] uppercase tracking-[0.14em] text-arena-dim">
          {label}
        </p>
        <p className="text-sm font-semibold text-arena-text">{value}</p>
      </div>
    </div>
  );
}

export function SubmissionResult({ result }: { result: SubmissionResultData }) {
  const correct = result.correct;

  return (
    <div
      role="status"
      aria-live="polite"
      className={
        correct
          ? "rounded-xl border border-arena-green/30 bg-arena-green/[0.07] p-4"
          : "rounded-xl border border-arena-red/30 bg-arena-red/[0.07] p-4"
      }
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-start gap-2.5">
          <span
            className={
              correct
                ? "mt-0.5 grid h-8 w-8 place-items-center rounded-full bg-arena-green/15 text-arena-green"
                : "mt-0.5 grid h-8 w-8 place-items-center rounded-full bg-arena-red/15 text-arena-red"
            }
          >
            {correct ? (
              <CheckCircle2 className="h-4 w-4" />
            ) : (
              <XCircle className="h-4 w-4" />
            )}
          </span>
          <div>
            <h3 className="text-sm font-semibold text-arena-text">
              {correct ? "Answer verified — correct" : "Answer verified — not correct"}
            </h3>
            <p className="mt-0.5 text-xs leading-5 text-arena-muted">
              {result.message ??
                (correct
                  ? "The backend accepted this answer and updated your score."
                  : "The backend rejected this answer. Review the evidence and try again.")}
            </p>
          </div>
        </div>
        <Badge tone={correct ? "success" : "danger"}>
          {correct ? "Correct" : "Incorrect"}
        </Badge>
      </div>

      <div className="mt-3 grid gap-2 sm:grid-cols-3">
        <Metric
          label="Points awarded"
          value={`${result.pointsAwarded} pts`}
          icon={<CircleDollarSign className="h-4 w-4" />}
        />
        <Metric
          label="Updated total"
          value={
            result.totalScore !== undefined ? `${result.totalScore} pts` : "See score card"
          }
          icon={<Trophy className="h-4 w-4" />}
        />
        <Metric
          label="Question status"
          value={result.questionCompleted ? "Completed" : "Still open"}
          icon={<CheckCircle2 className="h-4 w-4" />}
        />
      </div>

      <p className="mt-3 flex items-start gap-1.5 text-[11px] leading-5 text-arena-dim">
        <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
        Values above come directly from the submission response. Progress is re-fetched
        from the backend.
      </p>
    </div>
  );
}
