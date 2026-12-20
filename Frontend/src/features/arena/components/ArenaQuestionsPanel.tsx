import { useEffect, useMemo, useState, type FormEvent } from "react";
import {
  CheckCircle2,
  CircleDollarSign,
  ListChecks,
  Send,
  ShieldCheck,
  TriangleAlert,
  XCircle,
} from "lucide-react";

import { useArena } from "@/app/providers/arena-context";
import { useCelebration } from "@/app/providers/celebration-context";
import { useActivePhaseView } from "@/features/arena/hooks/useActivePhaseView";
import { cn } from "@/lib/cn";
import { humanizeKey, pluralize } from "@/lib/format";
import { phaseNumberFromId } from "@/lib/phaseId";
import { errorMessage } from "@/services/apiClient";
import type {
  AnswerValue,
  Question,
  SubmissionResult as SubmissionResultData,
} from "@/types/api";

function initialValues(question: Question): Record<string, string> {
  const values: Record<string, string> = {};
  for (const field of question.answerFields) values[field.name] = "";
  return values;
}

function ArenaAnswerForm({
  question,
  submitting,
  onSubmit,
}: {
  question: Question;
  submitting: boolean;
  onSubmit: (answer: AnswerValue) => Promise<void>;
}) {
  const isMultiField =
    question.answerType.toLowerCase().replace(/[\s-]+/g, "_") === "multi_field";
  const [singleValue, setSingleValue] = useState("");
  const [fieldValues, setFieldValues] = useState<Record<string, string>>(() =>
    initialValues(question),
  );
  const [validationError, setValidationError] = useState<string | null>(null);

  useEffect(() => {
    setValidationError(null);
  }, [question.id]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setValidationError(null);

    if (isMultiField) {
      if (question.answerFields.length === 0) {
        setValidationError(
          "This question expects multiple fields but the backend returned none.",
        );
        return;
      }
      const missing = question.answerFields.filter(
        (field) => field.required && !fieldValues[field.name]?.trim(),
      );
      if (missing.length > 0) {
        setValidationError(
          `Provide ${missing.map((field) => field.label).join(", ")} before submitting.`,
        );
        return;
      }
      const answer: Record<string, string | number> = {};
      for (const field of question.answerFields) {
        const raw = fieldValues[field.name]?.trim() ?? "";
        if (!raw) continue;
        if (field.type === "number") {
          const parsed = Number(raw);
          answer[field.name] = Number.isFinite(parsed) ? parsed : raw;
        } else {
          answer[field.name] = raw;
        }
      }
      await onSubmit(answer);
      return;
    }

    if (!singleValue.trim()) {
      setValidationError("Enter an answer before submitting.");
      return;
    }
    await onSubmit(singleValue.trim());
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-2.5" noValidate>
      {isMultiField ? (
        <div className="grid gap-2 sm:grid-cols-2">
          {question.answerFields.map((field) => (
            <label key={field.name} className="block">
              <span className="mb-1 flex items-center justify-between gap-2 font-mono text-[10px] uppercase tracking-[0.1em] text-soc-muted">
                <span>{field.label}</span>
                {field.required ? <span className="text-soc-red">REQ</span> : null}
              </span>
              {field.type === "textarea" ? (
                <textarea
                  className="soc-field h-20 resize-y py-2 font-mono text-xs"
                  value={fieldValues[field.name] ?? ""}
                  placeholder={field.placeholder}
                  onChange={(event) =>
                    setFieldValues((current) => ({
                      ...current,
                      [field.name]: event.target.value,
                    }))
                  }
                  disabled={submitting}
                />
              ) : (
                <input
                  className="soc-field font-mono text-xs"
                  type={field.type === "number" ? "number" : "text"}
                  value={fieldValues[field.name] ?? ""}
                  placeholder={field.placeholder}
                  onChange={(event) =>
                    setFieldValues((current) => ({
                      ...current,
                      [field.name]: event.target.value,
                    }))
                  }
                  disabled={submitting}
                  autoComplete="off"
                  spellCheck={false}
                />
              )}
            </label>
          ))}
        </div>
      ) : (
        <label className="block">
          <span className="mb-1 flex items-center justify-between gap-2 font-mono text-[10px] uppercase tracking-[0.1em] text-soc-muted">
            <span>Answer</span>
            <span className="text-soc-dim">
              {humanizeKey(question.answerType)} input
            </span>
          </span>
          <input
            className="soc-field font-mono text-xs"
            value={singleValue}
            onChange={(event) => setSingleValue(event.target.value)}
            placeholder="Enter the verified flag or value"
            disabled={submitting}
            autoComplete="off"
            spellCheck={false}
          />
        </label>
      )}

      {validationError ? (
        <p
          role="alert"
          className="flex items-start gap-1.5 rounded border border-soc-amber/30 bg-soc-amber/10 px-2.5 py-1.5 text-[11px] leading-5 text-soc-amber"
        >
          <TriangleAlert className="mt-0.5 h-3 w-3 shrink-0" />
          {validationError}
        </p>
      ) : null}

      <button
        type="submit"
        disabled={submitting}
        className="inline-flex h-8 w-full items-center justify-center gap-1.5 rounded-md border border-soc-emerald/40 bg-soc-emerald/15 px-3 font-mono text-[11px] font-bold uppercase tracking-[0.1em] text-soc-emerald transition-colors hover:bg-soc-emerald/25 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40 disabled:cursor-not-allowed disabled:opacity-50"
      >
        <Send className="h-3.5 w-3.5" />
        {submitting ? "Verifying…" : "Submit answer"}
      </button>
    </form>
  );
}

function SubmissionFeedback({ result }: { result: SubmissionResultData }) {
  const correct = result.correct;
  return (
    <div
      role="status"
      aria-live="polite"
      className={cn(
        "rounded-lg border px-3 py-2.5",
        correct
          ? "border-soc-emerald/35 bg-soc-emerald/10"
          : "border-soc-red/35 bg-soc-red/10",
      )}
    >
      <div className="flex items-start gap-2">
        {correct ? (
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-soc-emerald" />
        ) : (
          <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-soc-red" />
        )}
        <div className="min-w-0">
          <p
            className={cn(
              "text-[11px] font-semibold",
              correct ? "text-soc-emerald" : "text-soc-red",
            )}
          >
            {correct ? "Answer verified — correct" : "Answer verified — incorrect"}
          </p>
          <p className="mt-0.5 text-[10px] leading-5 text-soc-muted">
            {result.message ??
              (correct
                ? "The backend accepted this answer and updated your score."
                : "The backend rejected this answer. Re-check the telemetry and try again.")}
          </p>
        </div>
      </div>
      <div className="mt-2 flex flex-wrap gap-1.5 font-mono text-[9px] uppercase tracking-[0.1em]">
        <span
          className={cn(
            "rounded border border-soc-border bg-soc-bg/60 px-1.5 py-0.5",
            result.pointsAwarded < 0 ? "text-soc-red" : "text-soc-emerald",
          )}
        >
          {result.pointsAwarded > 0 ? "+" : ""}
          {result.pointsAwarded} pts
        </span>
        {result.totalScore !== undefined ? (
          <span className="rounded border border-soc-border bg-soc-bg/60 px-1.5 py-0.5 text-soc-text">
            Total {result.totalScore}
          </span>
        ) : null}
        <span className="rounded border border-soc-border bg-soc-bg/60 px-1.5 py-0.5 text-soc-dim">
          {result.questionCompleted ? "Completed" : "Still open"}
        </span>
      </div>
    </div>
  );
}

export function ArenaQuestionsPanel() {
  const { questions, questionsStatus, questionsError, submitAnswer } = useArena();
  const phase = useActivePhaseView();
  const { celebrate } = useCelebration();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<SubmissionResultData | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const phaseQuestions = useMemo(() => {
    const tagged = questions.filter(
      (question) => phaseNumberFromId(question.phaseId) != null,
    );
    // Untagged packages (legacy scenarios) show all questions.
    if (tagged.length === 0) return questions;
    return tagged.filter(
      (question) => phaseNumberFromId(question.phaseId) === phase.number,
    );
  }, [questions, phase.number]);

  useEffect(() => {
    if (phaseQuestions.length === 0) return;
    if (
      selectedId &&
      phaseQuestions.some((question) => question.id === selectedId)
    ) {
      return;
    }
    const firstOpen = phaseQuestions.find((question) => !question.completed);
    setSelectedId((firstOpen ?? phaseQuestions[0]).id);
  }, [phaseQuestions, selectedId]);

  useEffect(() => {
    setResult(null);
    setSubmitError(null);
  }, [selectedId]);

  const activeQuestion = useMemo(
    () => phaseQuestions.find((question) => question.id === selectedId) ?? null,
    [phaseQuestions, selectedId],
  );

  const solved = phaseQuestions.filter((question) => question.completed).length;
  const totalPoints = phaseQuestions.reduce(
    (sum, question) => sum + Math.max(0, question.points),
    0,
  );
  const earnedPoints = phaseQuestions.reduce(
    (sum, question) =>
      sum + (question.completed ? Math.max(0, question.points) : 0),
    0,
  );

  async function handleSubmit(answer: AnswerValue) {
    if (!activeQuestion) return;
    setSubmitting(true);
    setSubmitError(null);
    try {
      const response = await submitAnswer(activeQuestion.id, answer);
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

  return (
    <section
      className="soc-panel flex h-full min-h-0 flex-col overflow-hidden"
      aria-label="Investigation questions"
    >
      <header className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-soc-border bg-soc-bg/45 px-4 py-2.5">
        <div className="flex items-center gap-2">
          <ListChecks className="h-4 w-4 text-soc-cyan" />
          <div>
            <p className="font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-soc-cyan">
              Investigation questions
            </p>
            <p className="text-[10px] uppercase tracking-[0.1em] text-soc-dim">
              Q1 2 · Q2 3 · Q3 4 · Q4 5 · Q5 10 · 2 free attempts, then −2 · Q6 no negative
            </p>
          </div>
        </div>
        <div className="flex items-center gap-1.5 font-mono text-[9px] font-bold uppercase tracking-[0.1em]">
          <span className="rounded border border-soc-border bg-soc-bg px-2 py-0.5 text-soc-text">
            {solved}/{phaseQuestions.length || 0} SOLVED
          </span>
          <span className="inline-flex items-center gap-1 rounded border border-soc-emerald/30 bg-soc-emerald/10 px-2 py-0.5 text-soc-emerald">
            <CircleDollarSign className="h-3 w-3" />
            {earnedPoints}/{totalPoints} PTS
          </span>
        </div>
      </header>

      <div className="min-h-0 flex-1 overflow-y-auto p-3">
        {questionsStatus === "loading" && phaseQuestions.length === 0 ? (
          <div className="space-y-2" aria-hidden="true">
            {[0, 1, 2].map((index) => (
              <div key={index} className="skeleton h-10 rounded-md" />
            ))}
          </div>
        ) : phaseQuestions.length === 0 ? (
          <div className="grid h-full min-h-32 place-items-center px-4 text-center">
            <div>
              <p className="font-mono text-[11px] font-bold uppercase tracking-[0.12em] text-soc-muted">
                No objectives released
              </p>
              <p className="mt-1 text-[11px] leading-5 text-soc-dim">
                {questionsError ??
                  `No questions for ${phase.code} yet. Start this phase from Ops.`}
              </p>
            </div>
          </div>
        ) : (
          <div className="space-y-2.5">
            <div className="flex gap-1.5 overflow-x-auto pb-0.5">
              {phaseQuestions.map((question, index) => {
                const active = question.id === activeQuestion?.id;
                return (
                  <button
                    key={question.id}
                    type="button"
                    onClick={() => setSelectedId(question.id)}
                    aria-pressed={active}
                    title={question.prompt}
                    className={cn(
                      "flex shrink-0 items-center gap-1.5 rounded-md border px-2 py-1 font-mono text-[10px] font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40",
                      active
                        ? "border-soc-cyan/50 bg-soc-cyan/10 text-soc-cyan"
                        : "border-soc-border bg-soc-bg/60 text-soc-dim hover:text-soc-text",
                    )}
                  >
                    {question.completed ? (
                      <CheckCircle2 className="h-3 w-3 text-soc-emerald" />
                    ) : question.locked ? (
                      <span className="h-1.5 w-1.5 rounded-full bg-soc-dim" />
                    ) : (
                      <span className="h-1.5 w-1.5 rounded-full bg-soc-amber" />
                    )}
                    Q{String(index + 1).padStart(2, "0")}
                    {question.optional ? (
                      <span className="text-[9px] font-normal text-soc-cyan">
                        {question.locked ? "LOCKED" : "OPTIONAL"}
                      </span>
                    ) : null}
                    <span className="text-[9px] font-normal">
                      {question.points > 0
                        ? `${question.points} pts`
                        : "backend pts"}
                    </span>
                  </button>
                );
              })}
            </div>

            {activeQuestion ? (
              <div
                key={activeQuestion.id}
                className="space-y-2.5 rounded-lg border border-soc-border-soft bg-soc-bg/60 p-3"
              >
                <div className="flex flex-wrap items-center justify-between gap-1.5">
                  <span className="font-mono text-[10px] font-bold uppercase tracking-[0.12em] text-soc-dim">
                    {activeQuestion.id}
                  </span>
                  <div className="flex items-center gap-1.5">
                    <span
                      className={cn(
                        "inline-flex items-center gap-1 rounded border px-1.5 py-0.5 font-mono text-[9px] font-bold uppercase tracking-[0.1em]",
                        activeQuestion.completed
                          ? "border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald"
                          : "border-soc-amber/35 bg-soc-amber/10 text-soc-amber",
                      )}
                    >
                      {activeQuestion.completed
                        ? "SOLVED"
                        : activeQuestion.locked
                          ? "LOCKED"
                          : "UNSOLVED"}
                    </span>
                    <span className="rounded border border-soc-border bg-soc-panel px-1.5 py-0.5 font-mono text-[9px] font-bold tabular-nums text-soc-text">
                      {activeQuestion.points > 0
                        ? `${activeQuestion.points} ${pluralize(activeQuestion.points, "PT")}`
                        : "PTS FROM BACKEND"}
                    </span>
                  </div>
                </div>

                <p className="text-[13px] leading-6 text-soc-text">
                  {activeQuestion.prompt}
                </p>

                {submitError ? (
                  <p
                    role="alert"
                    className="flex items-start gap-1.5 rounded border border-soc-red/30 bg-soc-red/10 px-2.5 py-1.5 text-[11px] leading-5 text-soc-red"
                  >
                    <TriangleAlert className="mt-0.5 h-3 w-3 shrink-0" />
                    {submitError}
                  </p>
                ) : null}

                {result ? <SubmissionFeedback result={result} /> : null}

                {activeQuestion.completed ? (
                  <p className="flex items-start gap-1.5 rounded border border-soc-emerald/30 bg-soc-emerald/10 px-2.5 py-2 text-[11px] leading-5 text-soc-emerald">
                    <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                    This objective is already verified by the backend. No further
                    submission is required.
                  </p>
                ) : activeQuestion.locked ? (
                  <p className="flex items-start gap-1.5 rounded border border-soc-border bg-soc-bg/70 px-2.5 py-2 text-[11px] leading-5 text-soc-muted">
                    <TriangleAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                    Optional question unlocks when every other question in this
                    phase is solved with time remaining. Optional questions have
                    no negative marking.
                  </p>
                ) : (
                  <ArenaAnswerForm
                    key={activeQuestion.id}
                    question={activeQuestion}
                    submitting={submitting}
                    onSubmit={handleSubmit}
                  />
                )}
                {!activeQuestion.locked ? (
                  <p className="font-mono text-[9px] leading-4 text-soc-dim">
                    {activeQuestion.optional || activeQuestion.negativeMarkPoints <= 0
                      ? "No negative marking on this question."
                      : `${activeQuestion.freeAttempts} free attempts, then −${activeQuestion.negativeMarkPoints} pts.`}
                  </p>
                ) : null}

                <p className="font-mono text-[9px] leading-4 text-soc-dim">
                  Scoring, answer validation, and point awards are authoritative on
                  the SOC Arena backend.
                </p>
              </div>
            ) : null}

            {questionsError && questions.length > 0 ? (
              <p className="border-t border-soc-amber/25 pt-1.5 text-[10px] leading-4 text-soc-amber">
                Showing the last successful question payload. Last sync error:{" "}
                {questionsError}
              </p>
            ) : null}
          </div>
        )}
      </div>
    </section>
  );
}
