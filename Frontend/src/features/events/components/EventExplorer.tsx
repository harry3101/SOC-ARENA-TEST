import { useEffect, useMemo, useRef, useState } from "react";
import {
  Database,
  Globe2,
  RefreshCw,
  TerminalSquare,
  Users,
} from "lucide-react";

import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Card, CardHeader } from "@/components/ui/Card";
import { ErrorState, SkeletonRows } from "@/components/ui/Feedback";
import { EventDetails } from "@/features/events/components/EventDetails";
import {
  DEFAULT_EVENT_FILTERS,
  EventFilters,
  type EventFilterState,
} from "@/features/events/components/EventFilters";
import { EventPagination, EventTable } from "@/features/events/components/EventTable";
import { useArena } from "@/app/providers/arena-context";
import { EVENT_PAGE_SIZE } from "@/lib/config";
import { getEvent } from "@/features/events/services/eventService";
import type { EventRecord } from "@/types/api";

function collectSearchText(event: EventRecord): string {
  const parts = new Set<string>();
  const push = (value: unknown) => {
    if (typeof value === "string") {
      if (value.trim()) parts.add(value.toLowerCase());
    } else if (typeof value === "number" || typeof value === "boolean") {
      parts.add(String(value).toLowerCase());
    } else if (Array.isArray(value)) {
      value.forEach(push);
    } else if (value && typeof value === "object") {
      Object.values(value as Record<string, unknown>).forEach(push);
    }
  };

  push(event.id);
  push(event.timestamp);
  push(event.eventType);
  push(event.eventId);
  push(event.severity);
  push(event.phaseId);
  push(event.hostname);
  push(event.username);
  push(event.sourceIp);
  push(event.destinationIp);
  push(event.processName);
  push(event.parentProcessName);
  push(event.parentProcessId);
  push(event.message);
  push(event.data);

  return [...parts].join(" \u0000 ");
}

function uniqueSorted(values: Array<string | undefined>): string[] {
  return [...new Set(values.filter((value): value is string => Boolean(value)))].sort(
    (left, right) => left.localeCompare(right),
  );
}

export function EventExplorer({
  compact = false,
}: {
  compact?: boolean;
} = {}) {
  const {
    events,
    eventsTotal,
    eventsStatus,
    eventsError,
    streamStatus,
    ensureEvents,
    refreshScenario,
    refreshQuestions,
    refreshProgress,
  } = useArena();

  const [filters, setFilters] = useState<EventFilterState>(DEFAULT_EVENT_FILTERS);
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<EventRecord | null>(null);
  const selectedIdRef = useRef<string | null>(null);

  useEffect(() => {
    void ensureEvents();
  }, [ensureEvents]);

  useEffect(() => {
    setPage(1);
  }, [filters]);

  const searchIndex = useMemo(
    () => new Map(events.map((event) => [event.id, collectSearchText(event)])),
    [events],
  );

  const eventTypes = useMemo(
    () => uniqueSorted(events.map((event) => event.eventType)),
    [events],
  );
  const hostnames = useMemo(
    () => uniqueSorted(events.map((event) => event.hostname)),
    [events],
  );
  const usernames = useMemo(
    () => uniqueSorted(events.map((event) => event.username)),
    [events],
  );
  const severities = useMemo(
    () => uniqueSorted(events.map((event) => event.severity)),
    [events],
  );
  const sourceIps = useMemo(
    () => uniqueSorted(events.map((event) => event.sourceIp)),
    [events],
  );

  const filtered = useMemo(() => {
    const needle = filters.search.trim().toLowerCase();
    const fromTime = filters.from ? Date.parse(filters.from) : null;
    const toTime = filters.to ? Date.parse(filters.to) : null;

    return events.filter((event) => {
      if (filters.eventType && event.eventType !== filters.eventType) return false;
      if (filters.severity && event.severity !== filters.severity) return false;
      if (filters.sourceIp && event.sourceIp !== filters.sourceIp) return false;
      if (filters.hostname && event.hostname !== filters.hostname) return false;
      if (filters.username && event.username !== filters.username) return false;

      if (needle) {
        const haystack = searchIndex.get(event.id) ?? "";
        const tokens = needle.split(/\s+/).filter(Boolean);
        if (!tokens.every((token) => haystack.includes(token))) return false;
      }

      const timestamp = event.timestamp ? Date.parse(event.timestamp) : Number.NaN;
      if (fromTime !== null && (!Number.isFinite(timestamp) || timestamp < fromTime)) {
        return false;
      }
      if (toTime !== null && (!Number.isFinite(timestamp) || timestamp > toTime)) {
        return false;
      }

      return true;
    });
  }, [events, filters, searchIndex]);

  const sorted = useMemo(() => {
    const direction = filters.sort === "asc" ? 1 : -1;
    return [...filtered].sort((left, right) => {
      const leftTime = left.timestamp ? Date.parse(left.timestamp) : Number.NaN;
      const rightTime = right.timestamp ? Date.parse(right.timestamp) : Number.NaN;
      const leftValid = Number.isFinite(leftTime);
      const rightValid = Number.isFinite(rightTime);

      if (leftValid && rightValid) return (leftTime - rightTime) * direction;
      if (leftValid) return -1;
      if (rightValid) return 1;
      return left.id.localeCompare(right.id);
    });
  }, [filtered, filters.sort]);

  const pageCount = Math.max(1, Math.ceil(sorted.length / EVENT_PAGE_SIZE));
  const safePage = Math.min(page, pageCount);
  const pageEvents = sorted.slice(
    (safePage - 1) * EVENT_PAGE_SIZE,
    safePage * EVENT_PAGE_SIZE,
  );

  useEffect(() => {
    if (page !== safePage) setPage(safePage);
  }, [page, safePage]);

  function openEvent(event: EventRecord) {
    selectedIdRef.current = event.id;
    setSelected(event);
    void getEvent(event.id)
      .then((detailed) => {
        if (selectedIdRef.current === event.id) setSelected(detailed);
      })
      .catch(() => {
        // The list payload already contains the event; keep it when the detail
        // endpoint is unavailable or not implemented yet.
      });
  }

  async function refreshEverything() {
    await Promise.allSettled([
      ensureEvents(true),
      refreshScenario(true),
      refreshQuestions(true),
      refreshProgress(true),
    ]);
  }

  const loading = eventsStatus === "loading" && events.length === 0;
  const hardError = eventsStatus === "error" && events.length === 0;

  return (
    <div id="event-explorer" className="scroll-mt-24 space-y-5">
      {compact ? null : (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {[
            {
              label: "Scenario events",
              value: eventsTotal || events.length,
              icon: <Database className="h-4 w-4" />,
            },
            {
              label: "Event types",
              value: eventTypes.length,
              icon: <TerminalSquare className="h-4 w-4" />,
            },
            {
              label: "Hostnames",
              value: hostnames.length,
              icon: <Globe2 className="h-4 w-4" />,
            },
            {
              label: "Accounts",
              value: usernames.length,
              icon: <Users className="h-4 w-4" />,
            },
          ].map((stat) => (
            <div
              key={stat.label}
              className="panel flex items-center gap-3 px-4 py-3"
            >
              <span className="grid h-9 w-9 place-items-center rounded-lg border border-arena-border bg-arena-panel-2 text-arena-accent">
                {stat.icon}
              </span>
              <div>
                <p className="text-lg font-semibold leading-none text-arena-text">
                  {stat.value}
                </p>
                <p className="mt-1 text-[10px] font-semibold uppercase tracking-[0.16em] text-arena-dim">
                  {stat.label}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}

      <Card>
        <CardHeader
          title="Scenario telemetry"
          description={
            compact
              ? "Live server-side events for the active scenario. Select a row to inspect its payload."
              : "Server-side scenario events, sanitized before display. Search and filters run on the loaded event set."
          }
          icon={<TerminalSquare className="h-4 w-4" />}
          action={
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={streamStatus === "open" ? "success" : "warning"}>
                {streamStatus === "open" ? "Live stream" : "Polling"}
              </Badge>
              <Button
                variant="secondary"
                size="sm"
                onClick={() => void refreshEverything()}
                loading={eventsStatus === "loading"}
                icon={
                  eventsStatus !== "loading" ? (
                    <RefreshCw className="h-3.5 w-3.5" />
                  ) : undefined
                }
              >
                Refresh feed
              </Button>
            </div>
          }
        />

        {loading ? (
          <SkeletonRows rows={9} />
        ) : hardError ? (
          <ErrorState
            title="Events unavailable"
            message={
              eventsError ??
              "The backend event endpoint could not be loaded. No substitute events are displayed."
            }
            onRetry={() => void ensureEvents(true)}
          />
        ) : (
          <>
            <EventFilters
              value={filters}
              onChange={setFilters}
              eventTypes={eventTypes}
              hostnames={hostnames}
              usernames={usernames}
              severities={severities}
              sourceIps={sourceIps}
              resultCount={sorted.length}
              totalCount={events.length}
            />
            {eventsError ? (
              <p className="border-b border-arena-amber/20 bg-arena-amber/5 px-4 py-2 text-[11px] text-arena-amber">
                Showing the last successful event payload. Refresh failed:{" "}
                {eventsError}
              </p>
            ) : null}
            <EventTable
              events={pageEvents}
              selectedId={selected?.id}
              onSelect={openEvent}
            />
            <EventPagination
              page={safePage}
              pageCount={pageCount}
              pageSize={EVENT_PAGE_SIZE}
              total={sorted.length}
              onPageChange={setPage}
            />
          </>
        )}
      </Card>

      <EventDetails event={selected} onClose={() => setSelected(null)} />
    </div>
  );
}
