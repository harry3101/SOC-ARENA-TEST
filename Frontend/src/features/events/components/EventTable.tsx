import { ChevronLeft, ChevronRight, Eye, Inbox } from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/Feedback";
import type { EventRecord } from "@/types/api";
import { cn } from "@/lib/cn";
import { formatTimestamp, truncate } from "@/lib/format";

function severityTone(severity?: string): "neutral" | "info" | "warning" | "danger" {
  const normalized = (severity ?? "").toLowerCase();
  if (["critical", "high"].includes(normalized)) return "danger";
  if (["medium", "moderate"].includes(normalized)) return "warning";
  if (["low", "info", "informational"].includes(normalized)) return "info";
  return "neutral";
}

export function EventTable({
  events,
  selectedId,
  onSelect,
}: {
  events: EventRecord[];
  selectedId?: string;
  onSelect: (event: EventRecord) => void;
}) {
  if (events.length === 0) {
    return (
      <EmptyState
        title="No matching events"
        description="No scenario events match the current search and filters. Adjust the filters or refresh the event feed."
        icon={<Inbox className="h-5 w-5" />}
      />
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[1120px] border-collapse text-left text-sm">
        <thead>
          <tr className="table-header">
            <th className="px-4 py-2.5 font-semibold">Timestamp</th>
            <th className="px-3 py-2.5 font-semibold">Severity</th>
            <th className="px-3 py-2.5 font-semibold">Event type</th>
            <th className="px-3 py-2.5 font-semibold">Source IP</th>
            <th className="px-3 py-2.5 font-semibold">Hostname</th>
            <th className="px-3 py-2.5 font-semibold">User</th>
            <th className="px-3 py-2.5 font-semibold">Process</th>
            <th className="px-3 py-2.5 font-semibold">Message</th>
            <th className="px-4 py-2.5 text-right font-semibold">Inspect</th>
          </tr>
        </thead>
        <tbody>
          {events.map((event) => (
            <tr
              key={event.id}
              className={cn(
                "table-row cursor-pointer align-top",
                selectedId === event.id && "bg-arena-accent/[0.06]",
              )}
              onClick={() => onSelect(event)}
              onKeyDown={(keyEvent) => {
                if (keyEvent.key === "Enter" || keyEvent.key === " ") {
                  keyEvent.preventDefault();
                  onSelect(event);
                }
              }}
              tabIndex={0}
              role="button"
              aria-label={`Inspect event ${event.id}`}
            >
              <td className="whitespace-nowrap px-4 py-3 font-mono text-[11px] text-arena-muted">
                {formatTimestamp(event.timestamp)}
              </td>
              <td className="px-3 py-3">
                <Badge tone={severityTone(event.severity)}>
                  {event.severity ?? "—"}
                </Badge>
              </td>
              <td className="px-3 py-3">
                <Badge tone="info">{event.eventType ?? "unknown"}</Badge>
              </td>
              <td className="whitespace-nowrap px-3 py-3 font-mono text-[11px] text-arena-muted">
                {event.sourceIp ?? "—"}
              </td>
              <td className="px-3 py-3 font-medium text-arena-text">
                {event.hostname ?? "—"}
              </td>
              <td className="px-3 py-3 text-arena-muted">{event.username ?? "—"}</td>
              <td className="px-3 py-3">
                <p className="font-mono text-[11px] text-arena-text">
                  {event.processName ?? "—"}
                </p>
                {event.parentProcessName ? (
                  <p className="mt-0.5 font-mono text-[10px] text-arena-dim">
                    parent: {event.parentProcessName}
                    {event.parentProcessId ? ` (${event.parentProcessId})` : ""}
                  </p>
                ) : null}
              </td>
              <td className="max-w-[280px] px-3 py-3 text-xs leading-5 text-arena-muted">
                {event.message ? truncate(event.message, 110) : "—"}
              </td>
              <td className="px-4 py-3 text-right">
                <span className="inline-flex items-center gap-1.5 rounded-md border border-arena-border bg-arena-panel-2 px-2 py-1 text-[11px] text-arena-muted">
                  <Eye className="h-3.5 w-3.5" />
                  Details
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function EventPagination({
  page,
  pageCount,
  pageSize,
  total,
  onPageChange,
}: {
  page: number;
  pageCount: number;
  pageSize: number;
  total: number;
  onPageChange: (page: number) => void;
}) {
  const start = total === 0 ? 0 : (page - 1) * pageSize + 1;
  const end = Math.min(page * pageSize, total);

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-t border-arena-border-soft px-4 py-3">
      <p className="text-[11px] text-arena-dim">
        Showing <span className="font-semibold text-arena-text">{start}</span>–
        <span className="font-semibold text-arena-text">{end}</span> of{" "}
        <span className="font-semibold text-arena-text">{total}</span> events
      </p>
      <div className="flex items-center gap-2">
        <Button
          variant="secondary"
          size="sm"
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
          icon={<ChevronLeft className="h-3.5 w-3.5" />}
        >
          Previous
        </Button>
        <span className="min-w-20 text-center text-[11px] text-arena-muted">
          Page {page} / {Math.max(1, pageCount)}
        </span>
        <Button
          variant="secondary"
          size="sm"
          disabled={page >= pageCount}
          onClick={() => onPageChange(page + 1)}
        >
          Next
          <ChevronRight className="h-3.5 w-3.5" />
        </Button>
      </div>
    </div>
  );
}
