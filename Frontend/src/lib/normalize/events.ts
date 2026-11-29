import type { EventRecord } from "@/types/api";
import { sanitizeForDisplay } from "@/lib/sanitize";
import {
  isRecord,
  pickNumber,
  pickString,
  unwrapList,
  type UnknownRecord,
} from "@/lib/normalize/common";

function normalizeEventData(item: UnknownRecord): UnknownRecord {
  const nested = item.event;
  const base = isRecord(nested) ? { ...item, ...nested } : item;
  const sanitized = sanitizeForDisplay(base);
  return isRecord(sanitized) ? sanitized : {};
}

export function normalizeEvent(item: unknown): EventRecord | null {
  if (!isRecord(item)) return null;
  const raw = normalizeEventData(item);
  const id = pickString(raw, ["id", "event_id", "uuid", "eventId"]);
  if (!id) return null;

  return {
    id,
    timestamp: pickString(raw, [
      "timestamp",
      "time",
      "@timestamp",
      "created_at",
      "datetime",
      "event_time",
    ]),
    eventType: pickString(raw, [
      "event_type",
      "eventType",
      "type",
      "category",
      "action",
    ]),
    eventId: pickString(raw, ["event_id", "eventId", "log_id", "record_id"]),
    severity: pickString(raw, ["severity", "level", "priority"]),
    phaseId: pickString(raw, ["phase_id", "phaseId"]),
    subphaseId: pickString(raw, ["subphase_id", "subphaseId", "attacker_stage"]) ??
      (isRecord(raw.data)
        ? pickString(raw.data as UnknownRecord, [
            "subphase_id",
            "subphaseId",
            "attacker_stage",
          ])
        : undefined),
    subphaseTitle: pickString(raw, [
      "subphase_title",
      "subphaseTitle",
      "attacker_stage_label",
    ]) ??
      (isRecord(raw.data)
        ? pickString(raw.data as UnknownRecord, [
            "subphase_title",
            "subphaseTitle",
          ])
        : undefined),
    hostname: pickString(raw, [
      "hostname",
      "host",
      "host_name",
      "computer",
      "computer_name",
      "endpoint",
    ]) ??
      (isRecord(raw.data)
        ? pickString(raw.data as UnknownRecord, ["host", "hostname"])
        : undefined),
    username: pickString(raw, [
      "username",
      "user",
      "user_name",
      "account",
      "account_name",
      "subject_user",
      "subject_user_name",
    ]) ??
      (isRecord(raw.data)
        ? pickString(raw.data as UnknownRecord, [
            "username",
            "subject_user_name",
            "user",
          ])
        : undefined),
    sourceIp: pickString(raw, [
      "source_ip",
      "sourceIp",
      "src_ip",
      "source_address",
      "remote_ip",
    ]),
    destinationIp: pickString(raw, [
      "destination_ip",
      "destinationIp",
      "dst_ip",
      "destination_address",
      "local_ip",
    ]),
    processName: pickString(raw, [
      "process_name",
      "processName",
      "process",
      "image",
      "exe",
    ]),
    parentProcessName: pickString(raw, [
      "parent_process_name",
      "parentProcessName",
      "parent_process",
      "parent_image",
    ]),
    parentProcessId: pickString(raw, [
      "parent_process_id",
      "parentProcessId",
      "parent_pid",
    ]),
    sequence: pickNumber(raw, ["sequence", "seq", "order"], 0) || undefined,
    message: pickString(raw, [
      "message",
      "description",
      "summary",
      "details",
      "command_line",
    ]),
    data: raw,
  };
}

export function normalizeEvents(payload: unknown): {
  events: EventRecord[];
  total: number;
} {
  const { items, total } = unwrapList(payload, ["events", "items", "results"]);
  const events = items
    .map((item) => normalizeEvent(item))
    .filter((event): event is EventRecord => Boolean(event));
  return { events, total: total ?? events.length };
}
