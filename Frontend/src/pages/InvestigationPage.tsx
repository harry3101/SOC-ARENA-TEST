import {
  CheckCircle2,
  Circle,
  Coins,
  FileQuestion,
  RefreshCw,
  Trophy,
} from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader } from "@/components/ui/Card";
import { EmptyState, ErrorState, SkeletonRows } from "@/components/ui/Feedback";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { QuestionPanel } from "@/features/investigation/components/QuestionPanel";
import { useQuestionSelection } from "@/features/investigation/hooks/useQuestionSelection";
import { PhaseBrief } from "@/features/simulation/components/PhaseBrief";
import { useArena } from "@/app/providers/arena-context";
import { cn } from "@/lib/cn";
import { formatNumber, formatPercent, pluralize, truncate } from "@/lib/format";

export function InvestigationPage() {
  const {
    questions,
    questionsStatus,
    questionsError,
    progress,
    progressError,
    refreshQuestions,
    refreshProgress,
  } = useArena();
  const { activeQuestion, activeIndex, selectQuestion } =
    useQuestionSelection(questions);

  const completed = progress?.completedQuestions ?? 0;
  const total = progress?.totalQuestions ?? questions.length;
  const percentage = progress?.completionPercentage ?? 0;

  return (
    <div className="space-y-5">
      <section className="panel px-5 py-4 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-[10px] font-semibold uppercase tracking-[0.22em] text-arena-accent">
              Investigation queue
            </p>
            <h2 className="mt-1 text-xl font-semibold tracking-tight text-arena-text">
              Evidence-backed questions
            </h2>
            <p className="mt-1 max-w-xl text-xs leading-5 text-arena-muted">
              Questions and hints are fetched from the backend. Submit answers here and
              the backend will verify correctness, award points, and update progress.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div className="rounded-lg border border-arena-border bg-arena-panel-2 px-3 py-2">
              <p className="text-[10px] uppercase tracking-[0.14em] text-arena-dim">
                Score
              </p>
              <p className="flex items-center gap-1.5 text-sm font-semibold text-arena-text">
                <Trophy className="h-3.5 w-3.5 text-arena-amber" />
                {progress ? `${formatNumber(progress.totalScore)} pts` : "—"}
              </p>
            </div>
            <div className="rounded-lg border border-arena-border bg-arena-panel-2 px-3 py-2">
              <p className="text-[10px] uppercase tracking-[0.14em] text-arena-dim">
                Completed
              </p>
              <p className="text-sm font-semibold text-arena-text">
                {progress ? `${completed}/${total}` : `${questions.length} loaded`}
              </p>
            </div>
            <div className="rounded-lg border border-arena-border bg-arena-panel-2 px-3 py-2">
              <p className="text-[10px] uppercase tracking-[0.14em] text-arena-dim">
                Progress
              </p>
              <p className="text-sm font-semibold text-arena-text">
                {progress ? formatPercent(percentage) : "—"}
              </p>
            </div>
          </div>
        </div>
        <ProgressBar
          value={percentage}
          className="mt-4"
          tone={percentage >= 100 ? "success" : "accent"}
          label="Investigation progress"
        />
        {progressError ? (
          <p className="mt-2 text-[11px] text-arena-amber">
            Progress refresh failed: {progressError}
          </p>
        ) : null}
      </section>

      <PhaseBrief />

      <div className="grid gap-5 xl:grid-cols-12">
        <div className="xl:col-span-4">
          <Card>
            <CardHeader
              title="Questions"
              description={
                questions.length > 0
                  ? `${questions.length} ${pluralize(questions.length, "question")} in this scenario`
                  : "Loaded from the scenario API"
              }
              icon={<FileQuestion className="h-4 w-4" />}
              action={
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    void refreshQuestions(true);
                    void refreshProgress(true);
                  }}
                  loading={questionsStatus === "loading"}
                  icon={
                    questionsStatus !== "loading" ? (
                      <RefreshCw className="h-3.5 w-3.5" />
                    ) : undefined
                  }
                >
                  Reload
                </Button>
              }
            />
            {questionsStatus === "loading" && questions.length === 0 ? (
              <SkeletonRows rows={5} />
            ) : questionsStatus === "error" && questions.length === 0 ? (
              <ErrorState
                title="Questions unavailable"
                message={
                  questionsError ??
                  "The backend question endpoint could not be loaded. No placeholder questions are shown."
                }
                onRetry={() => void refreshQuestions(true)}
              />
            ) : questions.length === 0 ? (
              <EmptyState
                title="No questions available"
                description="The backend has not returned any investigation questions for this scenario."
                icon={<FileQuestion className="h-5 w-5" />}
              />
            ) : (
              <ul className="divide-y divide-arena-border-soft">
                {questions.map((question, index) => {
                  const active = question.id === activeQuestion?.id;
                  return (
                    <li key={question.id}>
                      <button
                        type="button"
                        onClick={() => selectQuestion(question.id)}
                        className={cn(
                          "flex w-full items-start gap-3 px-4 py-3 text-left transition-colors",
                          active
                            ? "bg-arena-accent/[0.07] shadow-[inset_2px_0_0_0_var(--color-arena-accent)]"
                            : "hover:bg-white/[0.025]",
                        )}
                      >
                        <span
                          className={cn(
                            "mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-md text-[10px] font-semibold",
                            question.completed
                              ? "bg-arena-green/10 text-arena-green"
                              : active
                                ? "bg-arena-accent/15 text-arena-accent"
                                : "bg-arena-panel-3 text-arena-dim",
                          )}
                        >
                          {question.completed ? (
                            <CheckCircle2 className="h-3.5 w-3.5" />
                          ) : active ? (
                            <Circle className="h-3 w-3" />
                          ) : (
                            String(index + 1).padStart(2, "0")
                          )}
                        </span>
                        <span className="min-w-0 flex-1">
                          <span className="flex flex-wrap items-center gap-1.5">
                            <span className="font-mono text-[11px] text-arena-accent">
                              {question.id}
                            </span>
                            <Badge tone={question.completed ? "success" : "neutral"}>
                              {question.completed
                                ? "Completed"
                                : question.locked
                                  ? "Locked"
                                  : "Open"}
                            </Badge>
                          </span>
                          <span className="mt-1 block text-xs leading-5 text-arena-text">
                            {truncate(question.prompt, 110)}
                          </span>
                          <span className="mt-1 flex items-center gap-1 text-[10px] text-arena-dim">
                            <Coins className="h-3 w-3 text-arena-amber" />
                            {question.points > 0
                              ? `${question.points} pts`
                              : "Backend points"}
                          </span>
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
            {questionsStatus === "error" && questions.length > 0 ? (
              <p className="border-t border-arena-amber/20 bg-arena-amber/5 px-4 py-2 text-[11px] text-arena-amber">
                Showing the last successful question payload. Refresh failed:{" "}
                {questionsError}
              </p>
            ) : null}
          </Card>
        </div>

        <div className="xl:col-span-8">
          {activeQuestion ? (
            <QuestionPanel
              key={activeQuestion.id}
              question={activeQuestion}
              index={activeIndex}
            />
          ) : questionsStatus === "loading" ? (
            <Card>
              <SkeletonRows rows={10} />
            </Card>
          ) : (
            <Card>
              <EmptyState
                title={
                  questionsStatus === "error"
                    ? "Cannot load the investigation"
                    : "Select a question"
                }
                description={
                  questionsStatus === "error"
                    ? (questionsError ??
                      "The backend question endpoint could not be loaded.")
                    : "Choose a question from the queue to view its prompt, hints, and answer form."
                }
                icon={<FileQuestion className="h-5 w-5" />}
              />
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
