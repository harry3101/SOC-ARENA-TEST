import type { AnswerField, AnswerFieldType, Hint, Question } from "@/types/api";
import { humanizeKey } from "@/lib/format";
import { sanitizeRecord } from "@/lib/sanitize";
import {
  asRecord,
  isRecord,
  pickBoolean,
  pickNumber,
  pickString,
  unwrapList,
  unwrapObject,
  type UnknownRecord,
} from "@/lib/normalize/common";

function normalizeFieldType(value?: string): AnswerFieldType {
  const normalized = (value ?? "").toLowerCase();
  if (["number", "integer", "numeric", "int"].includes(normalized)) {
    return "number";
  }
  if (["textarea", "text_area", "long_text", "multiline"].includes(normalized)) {
    return "textarea";
  }
  return "text";
}

function fieldFromValue(value: unknown): AnswerField | null {
  if (typeof value === "string") {
    return {
      name: value,
      label: humanizeKey(value),
      type: "text",
      required: true,
    };
  }

  if (!isRecord(value)) return null;

  const name = pickString(value, ["name", "key", "id", "field"]);
  if (!name) return null;

  return {
    name,
    label:
      pickString(value, ["label", "title", "display_name"]) ?? humanizeKey(name),
    type: normalizeFieldType(pickString(value, ["type", "input_type", "value_type"])),
    placeholder: pickString(value, ["placeholder", "hint"]),
    required: pickBoolean(value, ["required", "is_required"]) ?? true,
    help: pickString(value, ["help", "description", "help_text"]),
  };
}

function collectRawFields(question: UnknownRecord): unknown {
  const direct =
    question.answer_fields ??
    question.answerFields ??
    question.fields ??
    question.inputs ??
    question.expected_inputs ??
    question.expectedInputs;

  if (direct !== undefined) return direct;

  const schema = question.answer_schema ?? question.answerSchema;
  if (isRecord(schema)) {
    return schema.fields ?? schema.properties ?? schema;
  }

  const metadata = asRecord(question.metadata);
  return metadata.answer_fields ?? metadata.fields ?? metadata.inputs;
}

const DOCUMENTED_MULTI_FIELD_FALLBACK: Record<string, AnswerField[]> = {
  // The documented Q002 contract exposes two expected inputs. Backends should
  // return `answer_fields`; this fallback keeps the form usable when they only
  // return `answer_type: "multi_field"`.
  Q002: [
    {
      name: "parent_process_name",
      label: "Parent process name",
      type: "text",
      placeholder: "e.g. cmd.exe",
      required: true,
    },
    {
      name: "parent_process_id",
      label: "Parent process ID",
      type: "number",
      placeholder: "e.g. 2200",
      required: true,
    },
  ],
};

function isMultiFieldAnswerType(answerType: string): boolean {
  return answerType.toLowerCase().replace(/[\s-]+/g, "_") === "multi_field";
}

function normalizeAnswerFields(
  raw: unknown,
  answerType: string,
  questionId: string,
): AnswerField[] {
  let fields: AnswerField[] = [];

  if (Array.isArray(raw)) {
    fields = raw
      .map((item) => fieldFromValue(item))
      .filter((field): field is AnswerField => Boolean(field));
  } else if (isRecord(raw)) {
    fields = Object.entries(raw)
      .map(([key, value]) => {
        if (typeof value === "string") {
          return fieldFromValue(value);
        }
        if (isRecord(value)) {
          return fieldFromValue({ name: key, ...value });
        }
        return null;
      })
      .filter((field): field is AnswerField => Boolean(field));
  }

  if (fields.length > 0) return fields;

  if (isMultiFieldAnswerType(answerType)) {
    return DOCUMENTED_MULTI_FIELD_FALLBACK[questionId.toUpperCase()] ?? [];
  }

  return [];
}

export function normalizeQuestion(
  payload: unknown,
  scenarioId: string,
  index: number,
): Question | null {
  const raw = unwrapObject(payload, ["question", "data"]);
  const id = pickString(raw, ["id", "question_id", "slug"]);
  const prompt = pickString(raw, ["prompt", "question", "text", "content", "title"]);
  if (!id || !prompt) return null;

  const answerType =
    pickString(raw, ["answer_type", "answerType", "input_type", "type"]) ??
    "string";

  return {
    id,
    scenarioId: pickString(raw, ["scenario_id", "scenarioId"]) ?? scenarioId,
    prompt,
    answerType,
    points: pickNumber(raw, ["points", "max_points", "point_value", "score"]),
    completed:
      pickBoolean(raw, ["completed", "is_completed", "answered", "solved"]) ??
      false,
    order:
      pickNumber(raw, ["order", "sequence", "position", "index"], index + 1) ||
      index + 1,
    answerFields: normalizeAnswerFields(
      collectRawFields(raw),
      answerType,
      id,
    ),
    phaseId: pickString(raw, ["phase_id", "phaseId", "phase"]) ?? undefined,
    optional: pickBoolean(raw, ["optional", "is_optional"]) ?? false,
    locked: pickBoolean(raw, ["locked", "is_locked"]) ?? false,
    negativeMarkPoints:
      pickNumber(raw, ["negative_mark_points", "negativeMarkPoints"], 2) ?? 2,
    freeAttempts: pickNumber(raw, ["free_attempts", "freeAttempts"], 2) || 2,
    raw: sanitizeRecord(raw),
  };
}

export function normalizeQuestions(
  payload: unknown,
  scenarioId: string,
): Question[] {
  const { items } = unwrapList(payload, ["questions", "items", "results"]);
  return items
    .map((item, index) => normalizeQuestion(item, scenarioId, index))
    .filter((question): question is Question => Boolean(question))
    .sort((a, b) => a.order - b.order);
}

export function normalizeHints(payload: unknown): Hint[] {
  const { items } = unwrapList(payload, ["hints", "items", "results"]);
  return items
    .map((item, index): Hint | null => {
      const raw = unwrapObject(item, ["hint", "data"]);
      const locked = pickBoolean(raw, ["locked", "is_locked", "hidden"]) ?? false;
      const text = pickString(raw, ["text", "content", "hint", "body", "message"]);
      if (!text && !locked) return null;

      return {
        id:
          pickString(raw, ["id", "hint_id"]) ??
          `hint-${pickNumber(raw, ["order", "sequence"], index + 1)}`,
        text: text ?? "",
        order: pickNumber(raw, ["order", "sequence", "index"], index + 1),
        penalty: pickNumber(raw, ["penalty", "cost", "points"], 0) || undefined,
        locked,
      };
    })
    .filter((hint): hint is Hint => Boolean(hint))
    .sort((a, b) => a.order - b.order);
}
