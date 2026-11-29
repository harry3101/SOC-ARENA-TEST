import { useEffect, useState, type FormEvent } from "react";
import { AlertCircle, Send } from "lucide-react";

import { Button } from "@/components/ui/Button";
import type { AnswerValue, Question } from "@/types/api";
import { humanizeKey } from "@/lib/format";

function initialValues(question: Question): Record<string, string> {
  const values: Record<string, string> = {};
  for (const field of question.answerFields) {
    values[field.name] = "";
  }
  return values;
}

export function AnswerForm({
  question,
  submitting,
  disabled,
  onSubmit,
}: {
  question: Question;
  submitting: boolean;
  disabled: boolean;
  onSubmit: (answer: AnswerValue) => Promise<void> | void;
}) {
  const isMultiField =
    question.answerType.toLowerCase().replace(/[\s-]+/g, "_") === "multi_field";
  const [singleValue, setSingleValue] = useState("");
  const [fieldValues, setFieldValues] = useState<Record<string, string>>(() =>
    initialValues(question),
  );
  const [validationError, setValidationError] = useState<string | null>(null);

  useEffect(() => {
    setSingleValue("");
    setFieldValues(initialValues(question));
    setValidationError(null);
    // Reset only when switching questions; submitting an incorrect answer
    // should preserve the participant's typed values.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [question.id]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setValidationError(null);

    if (isMultiField) {
      if (question.answerFields.length === 0) {
        setValidationError(
          "The backend marked this question as multi-field but did not return its answer fields. Coordinate `answer_fields` with the backend owner.",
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
    <form onSubmit={handleSubmit} className="space-y-4" noValidate>
      {isMultiField ? (
        <div className="grid gap-3 sm:grid-cols-2">
          {question.answerFields.map((field) => (
            <label key={field.name} className="block">
              <span className="mb-1.5 flex items-center justify-between gap-2 text-xs font-medium text-arena-text">
                <span>
                  {field.label}
                  {field.required ? (
                    <span className="ml-1 text-arena-red" aria-hidden="true">
                      *
                    </span>
                  ) : null}
                </span>
                <span className="font-mono text-[10px] font-normal text-arena-dim">
                  {field.name}
                </span>
              </span>
              {field.type === "textarea" ? (
                <textarea
                  className="field h-24 resize-y py-2"
                  value={fieldValues[field.name] ?? ""}
                  placeholder={field.placeholder}
                  onChange={(event) =>
                    setFieldValues((current) => ({
                      ...current,
                      [field.name]: event.target.value,
                    }))
                  }
                  disabled={disabled || submitting}
                />
              ) : (
                <input
                  className="field"
                  type={field.type === "number" ? "number" : "text"}
                  inputMode={field.type === "number" ? "numeric" : undefined}
                  value={fieldValues[field.name] ?? ""}
                  placeholder={field.placeholder}
                  onChange={(event) =>
                    setFieldValues((current) => ({
                      ...current,
                      [field.name]: event.target.value,
                    }))
                  }
                  disabled={disabled || submitting}
                  autoComplete="off"
                  spellCheck={false}
                />
              )}
              {field.help ? (
                <span className="mt-1 block text-[11px] leading-5 text-arena-dim">
                  {field.help}
                </span>
              ) : null}
            </label>
          ))}
        </div>
      ) : (
        <label className="block">
          <span className="mb-1.5 flex items-center justify-between gap-2 text-xs font-medium text-arena-text">
            <span>Your answer</span>
            <span className="font-mono text-[10px] font-normal text-arena-dim">
              {humanizeKey(question.answerType)} input
            </span>
          </span>
          <input
            className="field"
            value={singleValue}
            onChange={(event) => setSingleValue(event.target.value)}
            placeholder="Enter the value discovered during investigation"
            disabled={disabled || submitting}
            autoComplete="off"
            spellCheck={false}
          />
        </label>
      )}

      {validationError ? (
        <p
          role="alert"
          className="flex items-start gap-2 rounded-lg border border-arena-amber/25 bg-arena-amber/5 px-3 py-2 text-xs leading-5 text-arena-amber"
        >
          <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          {validationError}
        </p>
      ) : null}

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-arena-border-soft pt-3">
        <p className="text-[11px] leading-5 text-arena-dim">
          The backend verifies this answer and awards points. Nothing is scored
          locally.
        </p>
        <Button
          type="submit"
          variant="primary"
          loading={submitting}
          disabled={disabled}
          icon={!submitting ? <Send className="h-3.5 w-3.5" /> : undefined}
        >
          {submitting ? "Submitting…" : "Submit answer"}
        </Button>
      </div>
    </form>
  );
}
