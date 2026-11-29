import {
  CheckCircle2,
  Circle,
  FileQuestion,
  ListChecks,
  Radar,
  RefreshCw,
} from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader } from "@/components/ui/Card";
import { EmptyState, ErrorState, SkeletonRows } from "@/components/ui/Feedback";
import { QuestionPanel } from "@/features/investigation/components/QuestionPanel";
import { useQuestionSelection } from "@/features/investigation/hooks/useQuestionSelection";
import { useArena } from "@/app/providers/arena-context";
import { cn } from "@/lib/cn";
import { pluralize, truncate } from "@/lib/format";

export function ChallengeArena({ compact = false }: { compact?: boolean }) {
  const {
    questions,
    questionsStatus,
    questionsError,
    refreshQuestions,
  } = useArena();
  const { activeQuestion, activeIndex, selectQuestion } =
    useQuestionSelection(questions);

  const loading = questionsStatus === "loading" && questions.length === 0;
  const hardError = questionsStatus === "error" && questions.length === 0;
  const completed = questions.filter((question) => question.completed).length;

  return (
    <section
      className={compact ? "space-y-2" : "space-y-4"}
      aria-label="Challenge arena"
    >
      <Card>
        <CardHeader
          dense={compact}
          title={compact ? "Questions" : "Challenge arena"}
          description={
            compact
              ? undefined
              : "Select an active objective, review hints, and submit a backend-verified flag."
          }
          icon={
            compact ? (
              <ListChecks className="h-3.5 w-3.5" />
            ) : (
              <Radar className="h-4 w-4" />
            )
          }
          action={
            <div className="flex flex-wrap items-center gap-1.5">
              <Badge tone={completed === questions.length && questions.length > 0 ? "success" : "neutral"}>
                {questions.length > 0
                  ? `${completed}/${questions.length} solved`
                  : "Awaiting questions"}
              </Badge>
              {compact ? (
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-7 w-7 px-0"
                  onClick={() => void refreshQuestions(true)}
                  loading={questionsStatus === "loading"}
                  icon={
                    questionsStatus !== "loading" ? (
                      <RefreshCw className="h-3.5 w-3.5" />
                    ) : undefined
                  }
                  aria-label="Reload questions"
                  title="Reload questions"
                />
              ) : (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => void refreshQuestions(true)}
                  loading={questionsStatus === "loading"}
                  icon={
                    questionsStatus !== "loading" ? (
                      <RefreshCw className="h-3.5 w-3.5" />
                    ) : undefined
                  }
                >
                  Reload
                </Button>
              )}
            </div>
          }
        />

        {loading ? (
          <SkeletonRows rows={3} />
        ) : hardError ? (
          <ErrorState
            title="Questions unavailable"
            message={
              questionsError ??
              "The backend question endpoint did not return scenario questions."
            }
            onRetry={() => void refreshQuestions(true)}
          />
        ) : questions.length === 0 ? (
          <EmptyState
            title="No questions returned"
            description="The backend did not expose any investigation questions for this scenario yet."
            icon={<FileQuestion className="h-5 w-5" />}
          />
        ) : (
          <>
            <div
              className={
                compact
                  ? "flex gap-1.5 overflow-x-auto p-1.5"
                  : "flex gap-2 overflow-x-auto p-4 pb-3"
              }
            >
              {questions.map((question, index) => {
                const active = question.id === activeQuestion?.id;
                return (
                  <button
                    key={question.id}
                    type="button"
                    onClick={() => selectQuestion(question.id)}
                    aria-pressed={active}
                    title={question.prompt}
                    className={cn(
                      "rounded-lg border text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-arena-accent/40",
                      compact
                        ? "flex max-w-[16rem] items-center gap-1.5 px-2 py-1"
                        : "flex min-w-[8.5rem] max-w-[11rem] flex-col gap-1.5 px-3 py-2.5",
                      active
                        ? "border-arena-accent/45 bg-arena-accent/[0.08]"
                        : "border-arena-border-soft bg-arena-panel-2/50 hover:border-arena-accent/30 hover:bg-white/[0.025]",
                    )}
                  >
                    <span
                      className={cn(
                        "flex items-center gap-1.5 font-mono text-[10px] font-semibold",
                        compact ? "shrink-0" : "",
                        question.completed
                          ? "text-arena-green"
                          : active
                            ? "text-arena-accent"
                            : "text-arena-dim",
                      )}
                    >
                      {question.completed ? (
                        <CheckCircle2 className="h-3 w-3" />
                      ) : (
                        <Circle className="h-2.5 w-2.5" />
                      )}
                      {String(index + 1).padStart(2, "0")}
                      {compact && question.points > 0 ? (
                        <span className="font-sans text-[9px] font-normal text-arena-dim">
                          {question.points} pts
                        </span>
                      ) : null}
                    </span>
                    <span
                      className={cn(
                        "text-[11px] leading-4 text-arena-text",
                        compact
                          ? "truncate text-[10px]"
                          : "line-clamp-2",
                      )}
                    >
                      {truncate(question.prompt, 64)}
                    </span>
                    {compact ? null : (
                      <span className="mt-auto text-[10px] text-arena-dim">
                        {question.points > 0
                          ? `${question.points} ${pluralize(question.points, "point")}`
                          : "Backend points"}
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
            {questionsError ? (
              <p className="border-t border-arena-amber/20 bg-arena-amber/5 px-4 py-2 text-[11px] text-arena-amber">
                Showing the last successful question payload. Refresh failed:{" "}
                {questionsError}
              </p>
            ) : null}
          </>
        )}
      </Card>

      {activeQuestion ? (
        <QuestionPanel
          key={activeQuestion.id}
          question={activeQuestion}
          index={activeIndex}
          compact={compact}
        />
      ) : loading ? (
        <Card>
          <SkeletonRows rows={10} />
        </Card>
      ) : (
        <Card>
          <EmptyState
            title={hardError ? "Cannot load the challenge" : "No active question"}
            description={
              hardError
                ? (questionsError ??
                  "The backend question endpoint could not be loaded.")
                : "Choose a question above to open the prompt, hints, and answer form."
            }
            icon={<FileQuestion className="h-5 w-5" />}
          />
        </Card>
      )}
    </section>
  );
}
