import { Link } from "react-router-dom";
import { ArrowRight, CheckCircle2, Circle, Coins } from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import type { Question } from "@/types/api";
import { cn } from "@/lib/cn";
import { humanizeKey, pluralize, truncate } from "@/lib/format";

export function ChallengeCard({ question, index }: { question: Question; index: number }) {
  const completed = question.completed;

  return (
    <article
      className={cn(
        "group flex flex-col gap-3 rounded-xl border bg-arena-panel-2/50 p-4 transition-colors",
        completed
          ? "border-arena-green/25 hover:border-arena-green/40"
          : "border-arena-border-soft hover:border-arena-accent/35",
      )}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2">
          <span
            className={cn(
              "grid h-7 w-7 place-items-center rounded-lg border text-[11px] font-semibold",
              completed
                ? "border-arena-green/30 bg-arena-green/10 text-arena-green"
                : "border-arena-border bg-arena-bg/60 text-arena-muted",
            )}
          >
            {String(index + 1).padStart(2, "0")}
          </span>
          <div>
            <p className="font-mono text-[11px] text-arena-dim">{question.id}</p>
            <p className="text-[10px] uppercase tracking-[0.14em] text-arena-dim">
              {humanizeKey(question.answerType)}
            </p>
          </div>
        </div>
        <Badge tone={completed ? "success" : "neutral"} className="gap-1">
          {completed ? (
            <CheckCircle2 className="h-3 w-3" />
          ) : (
            <Circle className="h-3 w-3" />
          )}
          {completed ? "Solved" : "Open"}
        </Badge>
      </div>

      <p className="text-sm leading-6 text-arena-text" title={question.prompt}>
        {truncate(question.prompt, 190)}
      </p>

      <div className="mt-auto flex items-center justify-between gap-2 border-t border-arena-border-soft pt-3">
        <span className="inline-flex items-center gap-1.5 text-[11px] text-arena-muted">
          <Coins className="h-3.5 w-3.5 text-arena-amber" />
          {question.points > 0
            ? `${question.points} ${pluralize(question.points, "point")}`
            : "Points from backend"}
        </span>
        <Link
          to={`/investigation?question=${encodeURIComponent(question.id)}`}
          className="inline-flex items-center gap-1.5 rounded-md px-2 py-1 text-xs font-medium text-arena-accent transition-colors hover:bg-arena-accent/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-arena-accent/40"
        >
          Investigate
          <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
        </Link>
      </div>
    </article>
  );
}
