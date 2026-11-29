import { useEffect } from "react";
import { Radio, TerminalSquare } from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Card, CardHeader } from "@/components/ui/Card";
import { EmptyState, ErrorState, SkeletonRows } from "@/components/ui/Feedback";
import { useArena } from "@/app/providers/arena-context";
import { cn } from "@/lib/cn";
import { formatTime, humanizeKey, truncate } from "@/lib/format";

function severityDot(severity?: string): string {
  const normalized = (severity ?? "").toLowerCase();
  if (["critical", "high"].includes(normalized)) return "bg-arena-red";
  if (["medium", "moderate"].includes(normalized)) return "bg-arena-amber";
  if (["low", "info", "informational"].includes(normalized)) return "bg-arena-blue";
  return "bg-arena-dim";
}

export function HomeLogsPanel() {
  const {
    events,
    eventsTotal,
    eventsStatus,
    eventsError,
    streamStatus,
    ensureEvents,
  } = useArena();

  useEffect(() => {
    void ensureEvents();
  }, [ensureEvents]);

  const loading = eventsStatus === "loading" && events.length === 0;
  const hardError = eventsStatus === "error" && events.length === 0;
  const logs = [...events].reverse();
  const live = streamStatus === "open";

  return (
    <Card className="flex h-full min-h-[22rem] flex-col overflow-hidden md:min-h-0">
      <CardHeader
        title="Logs"
        description="Newest server-side events"
        icon={<TerminalSquare className="h-4 w-4" />}
        action={
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={live ? "success" : "warning"}>
              <Radio className="mr-1 h-3 w-3" />
              {live ? "Live" : "Polling"}
            </Badge>
            <Badge tone="neutral">
              {eventsTotal || events.length} events
            </Badge>
          </div>
        }
      />

      <div className="min-h-0 flex-1 overflow-y-auto">
        {loading ? (
          <SkeletonRows rows={8} />
        ) : hardError ? (
          <div className="p-4">
            <ErrorState
              title="Logs unavailable"
              message={
                eventsError ??
                "The backend event endpoint did not return scenario logs."
              }
              onRetry={() => void ensureEvents(true)}
            />
          </div>
        ) : logs.length === 0 ? (
          <EmptyState
            title="No log lines yet"
            description="Server-side events will appear here as the scenario runs."
            icon={<TerminalSquare className="h-5 w-5" />}
            className="min-h-48"
          />
        ) : (
          <ul className="divide-y divide-arena-border-soft/60 font-mono text-[11px]">
            {logs.map((event) => (
              <li
                key={event.id}
                className="flex items-start gap-2 px-4 py-1.5 transition-colors hover:bg-white/[0.02]"
              >
                <span className="w-[4.5rem] shrink-0 text-arena-dim">
                  {formatTime(event.timestamp)}
                </span>
                <span
                  className={cn(
                    "mt-[5px] h-1.5 w-1.5 shrink-0 rounded-full",
                    severityDot(event.severity),
                  )}
                  aria-hidden="true"
                />
                <span className="w-[8.5rem] shrink-0 truncate text-arena-muted">
                  {event.eventType ? humanizeKey(event.eventType) : "Event"}
                </span>
                <span className="min-w-0 flex-1 truncate text-arena-text/90">
                  {truncate(
                    event.message ??
                      ([event.hostname, event.username, event.sourceIp]
                        .filter(Boolean)
                        .join(" · ") || "Scenario event"),
                    180,
                  )}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Card>
  );
}
