import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import {
  CheckCircle2,
  CircleDollarSign,
  ListChecks,
  RotateCcw,
  Send,
  ShieldCheck,
  Sparkles,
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

const RETRY_QUOTES = [
  "Every missed hypothesis narrows the hunt. Re-check the logs and strike again.",
  "Great analysts aren't right on the first guess—they follow the evidence until it clicks.",
  "Close the noise, trace the parent process, and trust your instincts. Try again!",
  "False leads are part of real incident response. Pivot back to the telemetry and lock it in.",
  "Stay sharp, defender—the exact indicator is sitting in the stream waiting to be spotted.",
];

const RETRY_TOAST_MS = 5_600;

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
        <div className="flex flex-col gap-2 sm:flex-row sm:items-end">
          <div className="grid flex-1 gap-2 sm:grid-cols-2">
            {question.answerFields.map((field) => (
              <label key={field.name} className="block">
                <span className="mb-1.5 flex items-center justify-between gap-2 font-mono text-[10px] uppercase tracking-[0.1em] text-soc-muted">
                  <span>{field.label}</span>
                  {field.required ? <span className="text-soc-red">REQ</span> : null}
                </span>
                {field.type === "textarea" ? (
                  <textarea
                    className="soc-field h-20 resize-y rounded-xl py-2 font-mono text-xs"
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
                    className="soc-field h-10 rounded-xl px-3.5 font-mono text-xs"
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

          <button
            type="submit"
            disabled={submitting}
            className="btn-shimmer inline-flex h-10 shrink-0 items-center justify-center gap-1.5 rounded-xl border border-soc-cyan/55 bg-soc-cyan/15 px-4 font-mono text-[11px] font-bold uppercase tracking-[0.12em] text-soc-cyan shadow-[0_0_18px_-6px_rgba(34,211,238,0.65)] transition-all hover:border-soc-cyan/85 hover:bg-soc-cyan/25 hover:text-white hover:shadow-[0_0_24px_-4px_rgba(34,211,238,0.85)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Send className="h-3.5 w-3.5" />
            {submitting ? "Verifying…" : "Submit →"}
          </button>
        </div>
      ) : (

        <div>
          <div className="mb-1.5 flex items-center justify-between gap-2 font-mono text-[10px] uppercase tracking-[0.1em] text-soc-muted">
            <span>Answer</span>
            <span className="text-soc-dim">
              {humanizeKey(question.answerType)} input
            </span>
          </div>
          <div className="flex items-center gap-2">
            <input
              className="soc-field h-10 flex-1 rounded-xl px-3.5 font-mono text-xs"
              value={singleValue}
              onChange={(event) => setSingleValue(event.target.value)}
              placeholder="Enter your answer…"
              disabled={submitting}
              autoComplete="off"
              spellCheck={false}
            />
            <button
              type="submit"
              disabled={submitting}
              className="btn-shimmer inline-flex h-10 shrink-0 items-center justify-center gap-1.5 rounded-xl border border-soc-cyan/55 bg-soc-cyan/15 px-4 font-mono text-[11px] font-bold uppercase tracking-[0.12em] text-soc-cyan shadow-[0_0_18px_-6px_rgba(34,211,238,0.65)] transition-all hover:border-soc-cyan/85 hover:bg-soc-cyan/25 hover:text-white hover:shadow-[0_0_24px_-4px_rgba(34,211,238,0.85)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Send className="h-3.5 w-3.5" />
              {submitting ? "Verifying…" : "Submit →"}
            </button>
          </div>
        </div>
      )}

      {validationError ? (
        <p
          role="alert"
          className="flex items-start gap-1.5 rounded-lg border border-soc-amber/30 bg-soc-amber/10 px-2.5 py-1.5 text-[11px] leading-5 text-soc-amber"
        >
          <TriangleAlert className="mt-0.5 h-3 w-3 shrink-0" />
          {validationError}
        </p>
      ) : null}
    </form>
  );
}

function SubmissionFeedback({
  result,
  quote,
  nonce,
}: {
  result: SubmissionResultData;
  quote: string | null;
  nonce: number;
}) {
  const correct = result.correct;
  return (
    <div
      key={nonce}
      role="status"
      aria-live="polite"
      className={cn(
        "rounded-lg border px-3 py-2.5",
        correct
          ? "border-soc-emerald/40 bg-soc-emerald/10 shadow-[0_0_24px_-10px_rgba(16,185,129,0.5)]"
          : "feedback-shake border-soc-red/40 bg-soc-red/10",
      )}
    >
      <div className="flex items-start gap-2">
        {correct ? (
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-soc-emerald" />
        ) : (
          <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-soc-red" />
        )}
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p
              className={cn(
                "text-[11px] font-semibold",
                correct ? "text-soc-emerald" : "text-soc-red",
              )}
            >
              {correct ? "Answer verified — correct" : "Not quite — Try again"}
            </p>
            {!correct ? (
              <span className="inline-flex items-center gap-1 rounded border border-soc-amber/35 bg-soc-amber/10 px-1.5 py-0.5 font-mono text-[9px] font-bold uppercase tracking-[0.12em] text-soc-amber">
                <RotateCcw className="h-2.5 w-2.5" />
                Try again
              </span>
            ) : null}
          </div>
          <p className="mt-0.5 text-[10px] leading-5 text-soc-muted">
            {result.message ??
              (correct
                ? "The backend accepted this answer and updated your score."
                : "The backend rejected this answer. Re-check the telemetry and try again.")}
          </p>

          {!correct && quote ? (
            <p className="mt-2 flex items-start gap-1.5 rounded-md border border-soc-cyan/25 bg-soc-bg/70 px-2.5 py-2 text-[11px] italic leading-5 text-soc-text">
              <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 text-soc-cyan" />
              <span>“{quote}”</span>
            </p>
          ) : null}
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
  const [feedbackNonce, setFeedbackNonce] = useState(0);
  const [retryQuote, setRetryQuote] = useState<string | null>(null);
  const [retryToast, setRetryToast] = useState<{
    id: number;
    quote: string;
  } | null>(null);
  const retryTimerRef = useRef<number | null>(null);
  const quoteCursorRef = useRef(0);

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
    setRetryQuote(null);
  }, [selectedId]);

  useEffect(() => {
    return () => {
      if (retryTimerRef.current !== null) {
        window.clearTimeout(retryTimerRef.current);
      }
    };
  }, []);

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
      setFeedbackNonce((current) => current + 1);

      if (response.correct) {
        setRetryQuote(null);
        setRetryToast(null);
        celebrate({
          message: "Flag Verified — Target Neutralized",
          points: response.pointsAwarded,
        });
      } else {
        const nextQuote =
          RETRY_QUOTES[quoteCursorRef.current % RETRY_QUOTES.length];
        quoteCursorRef.current += 1;
        setRetryQuote(nextQuote);
        setRetryToast({ id: Date.now(), quote: nextQuote });

        if (retryTimerRef.current !== null) {
          window.clearTimeout(retryTimerRef.current);
        }
        retryTimerRef.current = window.setTimeout(() => {
          setRetryToast(null);
          retryTimerRef.current = null;
        }, RETRY_TOAST_MS);
      }
    } catch (error) {
      setSubmitError(errorMessage(error));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      {/* Floating "Try Again" + Motivational Quote Notification */}
      <div
        className="pointer-events-none fixed inset-x-0 top-20 z-[55] flex justify-center px-4"
        aria-live="polite"
        aria-atomic="true"
      >
        {retryToast ? (
          <div
            key={retryToast.id}
            role="status"
            className="retry-toast relative max-w-md overflow-hidden rounded-xl border border-soc-amber/45 bg-[#19110a]/95 px-4 py-3 text-sm text-white shadow-[0_0_45px_-12px_rgba(245,158,11,0.55)] backdrop-blur-xl"
          >
            <div
              className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-soc-amber to-transparent"
              aria-hidden="true"
            />
            <div className="flex items-start gap-3">
              <span className="mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-full border border-soc-amber/40 bg-soc-amber/15 text-soc-amber">
                <RotateCcw className="h-4 w-4" />
              </span>
              <div className="min-w-0">
                <p className="font-mono text-[10px] font-bold uppercase tracking-[0.18em] text-soc-amber">
                  Incorrect Flag — Try Again
                </p>
                <p className="mt-1 text-xs italic leading-5 text-white/90">
                  “{retryToast.quote}”
                </p>
              </div>
            </div>
          </div>
        ) : null}
      </div>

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
                Q1–Q3 2 · Q4–Q6 3 · Q7 4 · Q8 5 (24 pts/phase) · 2 free attempts, then −2
              </p>
            </div>
          </div>
          <div className="flex items-center gap-1.5 font-mono text-[9px] font-bold uppercase tracking-[0.1em]">
            <span className="rounded-full border border-soc-border bg-soc-bg px-2.5 py-0.5 text-soc-text">
              {solved}/{phaseQuestions.length || 0} SOLVED
            </span>
            <span className="inline-flex items-center gap-1 rounded-full border border-soc-emerald/30 bg-soc-emerald/10 px-2.5 py-0.5 text-soc-emerald">
              <CircleDollarSign className="h-3 w-3" />
              {earnedPoints}/{totalPoints} PTS
            </span>
          </div>
        </header>

        {/* Mission completion progress bar */}
        <div
          className="h-1 w-full shrink-0 overflow-hidden bg-soc-bg/80"
          aria-hidden="true"
        >
          <div
            className="h-full bg-gradient-to-r from-soc-cyan via-soc-emerald to-emerald-300 shadow-[0_0_12px_rgba(16,185,129,0.8)] transition-[width] duration-500 ease-out"
            style={{
              width: `${
                phaseQuestions.length > 0
                  ? Math.round((solved / phaseQuestions.length) * 100)
                  : 0
              }%`,
            }}
          />
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain p-3.5 [contain:layout_paint]">
          {questionsStatus === "loading" && phaseQuestions.length === 0 ? (
            <div className="space-y-2" aria-hidden="true">
              {[0, 1, 2].map((index) => (
                <div key={index} className="skeleton h-10 rounded-xl" />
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
            <div className="space-y-3">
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
                        "flex shrink-0 items-center gap-1.5 rounded-full border px-3 py-1.5 font-mono text-[10px] font-semibold transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40",
                        active
                          ? "border-soc-cyan/65 bg-soc-cyan/15 text-soc-cyan shadow-[0_0_16px_-4px_rgba(34,211,238,0.65)]"
                          : question.completed
                            ? "border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald/90 hover:border-soc-emerald/55"
                            : "border-soc-border bg-soc-bg/60 text-soc-dim hover:border-white/25 hover:text-soc-text",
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
                  className="space-y-3 rounded-xl border border-soc-border-soft bg-soc-bg/60 p-3.5"
                >
                  <div className="flex flex-wrap items-center justify-between gap-1.5">
                    <span className="font-mono text-[10px] font-bold uppercase tracking-[0.12em] text-soc-dim">
                      {activeQuestion.id}
                    </span>
                    <div className="flex items-center gap-1.5">
                      <span
                        className={cn(
                          "inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-[9px] font-bold uppercase tracking-[0.1em]",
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
                      <span className="rounded-full border border-soc-border bg-soc-panel px-2 py-0.5 font-mono text-[9px] font-bold tabular-nums text-soc-text">
                        {activeQuestion.points > 0
                          ? `${activeQuestion.points} ${pluralize(activeQuestion.points, "PT")}`
                          : "PTS FROM BACKEND"}
                      </span>
                    </div>
                  </div>

                  <p className="text-[15px] font-medium leading-snug tracking-tight text-white">
                    {activeQuestion.prompt}
                  </p>

                  {typeof activeQuestion.raw?.format_hint === "string" &&
                  activeQuestion.raw.format_hint.trim() ? (
                    <p className="inline-flex max-w-full items-center gap-1.5 rounded-lg border border-soc-cyan/25 bg-soc-cyan/[0.07] px-2.5 py-1 font-mono text-[10px] text-soc-cyan">
                      <span className="shrink-0 font-bold uppercase tracking-[0.12em] text-soc-cyan/80">
                        Format:
                      </span>
                      <span className="truncate">
                        {activeQuestion.raw.format_hint}
                      </span>
                    </p>
                  ) : null}

                  {submitError ? (
                    <p
                      role="alert"
                      className="flex items-start gap-1.5 rounded-lg border border-soc-red/30 bg-soc-red/10 px-2.5 py-1.5 text-[11px] leading-5 text-soc-red"
                    >
                      <TriangleAlert className="mt-0.5 h-3 w-3 shrink-0" />
                      {submitError}
                    </p>
                  ) : null}

                  {result ? (
                    <SubmissionFeedback
                      result={result}
                      quote={retryQuote}
                      nonce={feedbackNonce}
                    />
                  ) : null}

                  {activeQuestion.completed ? (
                    <p className="flex items-start gap-1.5 rounded-lg border border-soc-emerald/30 bg-soc-emerald/10 px-2.5 py-2 text-[11px] leading-5 text-soc-emerald">
                      <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                      This objective is already verified by the backend. No further
                      submission is required.
                    </p>
                  ) : activeQuestion.locked ? (
                    <p className="flex items-start gap-1.5 rounded-lg border border-soc-border bg-soc-bg/70 px-2.5 py-2 text-[11px] leading-5 text-soc-muted">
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
    </>
  );
}
