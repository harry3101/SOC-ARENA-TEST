import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowUpRight,
  CheckCircle2,
  Coins,
  FileQuestion,
  ShieldCheck,
  TriangleAlert,
} from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Card, CardHeader } from "@/components/ui/Card";
import { AnswerForm } from "@/features/investigation/components/AnswerForm";
import { HintPanel } from "@/features/investigation/components/HintPanel";
import { SubmissionResult } from "@/features/investigation/components/SubmissionResult";
import { useArena } from "@/app/providers/arena-context";
import { useCelebration } from "@/app/providers/celebration-context";
import { errorMessage } from "@/services/apiClient";
import type { AnswerValue, Question, SubmissionResult as SubmissionResultData } from "@/types/api";
import { humanizeKey, pluralize } from "@/lib/format";

export function QuestionPanel({
  question,
  index,
  compact = false,
}: {
  question: Question;
  index: number;
  compact?: boolean;
}) {
  const { submitAnswer, loadHints, hintsByQuestion } = useArena();
  const { celebrate } = useCelebration();
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<SubmissionResultData | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);

  useEffect(() => {
    setResult(null);
    setSubmitError(null);
  }, [question.id]);

  async function handleSubmit(answer: AnswerValue) {
    setSubmitting(true);
    setSubmitError(null);
    try {
      const response = await submitAnswer(question.id, answer);
      setResult(response);
      if (response.correct) {
        celebrate({
          message: "Flag captured",
          points: response.pointsAwarded,
        });
      }
    } catch (error) {
      setSubmitError(errorMessage(error));
    } finally {
      setSubmitting(false);
    }
  }

  const completed = question.completed;

  return (
    <Card>
      <CardHeader
        dense={compact}
        title={
          <span className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-xs text-arena-accent">{question.id}</span>
            <span className="text-arena-dim">/</span>
            <span>Question {String(index + 1).padStart(2, "0")}</span>
            <Badge tone={completed ? "success" : "neutral"} className="gap-1">
              {completed ? <CheckCircle2 className="h-3 w-3" /> : null}
              {completed ? "Completed" : "Open"}
            </Badge>
          </span>
        }
        description={
          compact ? undefined : `Answer type: ${humanizeKey(question.answerType)}`
        }
        icon={<FileQuestion className="h-4 w-4" />}
        action={
          <span
            className={
              compact
                ? "inline-flex items-center gap-1 rounded-md border border-arena-border bg-arena-panel-2 px-2 py-0.5 text-[10px] text-arena-muted"
                : "inline-flex items-center gap-1.5 rounded-lg border border-arena-border bg-arena-panel-2 px-2.5 py-1 text-xs text-arena-muted"
            }
          >
            <Coins className={compact ? "h-3 w-3 text-arena-amber" : "h-3.5 w-3.5 text-arena-amber"} />
            {question.points > 0
              ? `${question.points} ${pluralize(question.points, "point")}`
              : "Points from backend"}
          </span>
        }
      />

      <div className={compact ? "space-y-3 p-3" : "space-y-4 p-5"}>
        <div
          className={
            compact
              ? "rounded-lg border border-arena-border-soft bg-arena-bg/40 p-3"
              : "rounded-xl border border-arena-border-soft bg-arena-bg/40 p-4"
          }
        >
          <p className="text-[10px] font-semibold uppercase tracking-[0.18em] text-arena-dim">
            Investigation prompt
          </p>
          <p
            className={
              compact
                ? "mt-1 text-[13px] leading-6 text-arena-text"
                : "mt-1.5 text-sm leading-7 text-arena-text sm:text-[15px]"
            }
          >
            {question.prompt}
          </p>
          <Link
            to="/events"
            className={
              compact
                ? "mt-2 inline-flex items-center gap-1.5 text-[11px] font-medium text-arena-accent hover:underline"
                : "mt-3 inline-flex items-center gap-1.5 text-[11px] font-medium text-arena-accent hover:underline"
            }
          >
            Collect evidence in the event explorer
            <ArrowUpRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        {submitError ? (
          <div
            role="alert"
            className="flex items-start gap-2 rounded-lg border border-arena-red/30 bg-arena-red/10 px-3 py-2.5 text-xs leading-5 text-arena-red"
          >
            <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{submitError}</span>
          </div>
        ) : null}

        {result ? <SubmissionResult result={result} /> : null}

        {question.locked ? (
          <div className="flex items-start gap-2 rounded-lg border border-arena-border bg-arena-panel-2 px-3 py-2.5 text-xs leading-5 text-arena-muted">
            <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0" />
            <span>
              Optional question unlocks when every other question is solved with
              time remaining. Optional questions have no negative marking.
            </span>
          </div>
        ) : completed ? (
          <div className="flex items-start gap-2 rounded-lg border border-arena-green/25 bg-arena-green/[0.06] px-3 py-2.5 text-xs leading-5 text-arena-green">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" />
            <span>
              The backend reports this question as completed. No further submission is
              required.
            </span>
          </div>
        ) : (
          <AnswerForm
            question={question}
            submitting={submitting}
            disabled={submitting}
            onSubmit={handleSubmit}
          />
        )}

        <HintPanel
          key={question.id}
          resource={hintsByQuestion[question.id]}
          onLoad={(force) => void loadHints(question.id, force)}
        />
      </div>
    </Card>
  );
}
