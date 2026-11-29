import type { Scenario } from "@/types/api";
import { pickNumber, pickString, unwrapObject } from "@/lib/normalize/common";

export function normalizeScenario(payload: unknown, fallbackId: string): Scenario {
  const raw = unwrapObject(payload, ["scenario", "data"]);
  return {
    id: pickString(raw, ["id", "scenario_id", "slug"]) ?? fallbackId,
    name: pickString(raw, ["name", "title", "scenario_name"]) ?? fallbackId,
    description:
      pickString(raw, ["description", "summary", "brief", "overview"]) ??
      "No scenario description provided by the backend.",
    status: pickString(raw, ["status", "state"]) ?? "unknown",
    difficulty: pickString(raw, ["difficulty", "level"]) ?? "unspecified",
    category: pickString(raw, ["category", "type", "domain"]) ?? "SOC",
    totalQuestions: pickNumber(raw, ["total_questions", "question_count"]),
    totalPoints: pickNumber(raw, [
      "total_points",
      "total_available_points",
      "max_score",
    ]),
    raw,
  };
}
