import { useDeferredValue, useEffect, useMemo, useRef, useState } from "react";
import {
  Crosshair,
  Maximize2,
  Minimize2,
  Pause,
  Play,
  Radio,
  Search,
  TerminalSquare,
  X,
} from "lucide-react";

import { useArena } from "@/app/providers/arena-context";
import { useActivePhaseView } from "@/features/arena/hooks/useActivePhaseView";
import { cn } from "@/lib/cn";
import { formatTime } from "@/lib/format";
import { phaseNumberFromId } from "@/lib/phaseId";
import type { EventRecord } from "@/types/api";

type SeverityBucket = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW" | "INFO";

const SEVERITY_ORDER: SeverityBucket[] = [
  "CRITICAL",
  "HIGH",
  "MEDIUM",
  "LOW",
  "INFO",
];

function severityBucket(severity?: string): SeverityBucket {
  const normalized = (severity ?? "").toLowerCase();
  if (normalized === "critical") return "CRITICAL";
  if (normalized === "high") return "HIGH";
  if (normalized === "medium" || normalized === "moderate") return "MEDIUM";
  if (normalized === "low") return "LOW";
  return "INFO";
}

function severityClass(bucket: SeverityBucket): string {
  if (bucket === "CRITICAL") {
    return "border-soc-red/50 bg-soc-red/15 text-soc-red shadow-[0_0_10px_-3px_rgba(239,68,68,0.65)]";
  }
  if (bucket === "HIGH") {
    return "border-orange-500/45 bg-orange-500/15 text-orange-400 shadow-[0_0_10px_-3px_rgba(249,115,22,0.55)]";
  }
  if (bucket === "MEDIUM") {
    return "border-soc-amber/45 bg-soc-amber/15 text-soc-amber";
  }
  if (bucket === "LOW") {
    return "border-soc-cyan/40 bg-soc-cyan/10 text-soc-cyan";
  }
  return "border-soc-border bg-soc-bg text-soc-dim";
}

function rowAccent(bucket: SeverityBucket): string {
  if (bucket === "CRITICAL") {
    return "border-l-[3px] border-l-soc-red bg-soc-red/[0.04]";
  }
  if (bucket === "HIGH") {
    return "border-l-[3px] border-l-orange-500 bg-orange-500/[0.03]";
  }
  if (bucket === "MEDIUM") return "border-l-[3px] border-l-soc-amber/75";
  if (bucket === "LOW") return "border-l-[3px] border-l-soc-cyan/55";
  return "border-l-[3px] border-l-transparent";
}

function packetText(event: EventRecord): string {
  return (
    event.message ??
    ([
      event.eventType,
      event.processName,
      event.sourceIp,
      event.destinationIp,
    ]
      .filter(Boolean)
      .join(" · ") || "Scenario event")
  );
}

function searchableText(event: EventRecord): string {
  return [
    event.timestamp,
    event.severity,
    event.eventType,
    event.eventId,
    event.hostname,
    event.username,
    event.sourceIp,
    event.destinationIp,
    event.processName,
    packetText(event),
  ]
    .filter(Boolean)
    .join(" ")
    .toLowerCase();
}

export function SiemLogsPanel() {
  const {
    events,
    eventsTotal,
    eventsStatus,
    eventsError,
    streamStatus,
    ensureEvents,
  } = useArena();
  const phase = useActivePhaseView();
  const [query, setQuery] = useState("");
  const [severity, setSeverity] = useState<SeverityBucket | "ALL">("ALL");
  const [hostPivot, setHostPivot] = useState<string | null>(null);
  const [paused, setPaused] = useState(false);
  const [pausedSnapshot, setPausedSnapshot] = useState<EventRecord[] | null>(
    null,
  );
  const [expanded, setExpanded] = useState(false);
  const deferredQuery = useDeferredValue(query);
  const searchInputRef = useRef<HTMLInputElement | null>(null);

  // Track seen event IDs so newly streamed packets flash on arrival.
  const seenIdsRef = useRef<Set<string>>(new Set());
  const initializedRef = useRef(false);
  const [freshIds, setFreshIds] = useState<Set<string>>(() => new Set());

  useEffect(() => {
    void ensureEvents(true);
  }, [ensureEvents, phase.number, phase.status]);

  // Reset flash tracking, pause state, and host pivot when switching phases.
  useEffect(() => {
    seenIdsRef.current.clear();
    initializedRef.current = false;
    setFreshIds(new Set());
    setPaused(false);
    setPausedSnapshot(null);
    setHostPivot(null);
  }, [phase.number]);

  // Global Ctrl+K / Cmd+K shortcut to focus telemetry search.
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        searchInputRef.current?.focus();
        searchInputRef.current?.select();
      } else if (event.key === "Escape" && expanded) {
        setExpanded(false);
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [expanded]);

  const livePhaseScoped = useMemo(
    () =>
      events.filter(
        (event) => phaseNumberFromId(event.phaseId) === phase.number,
      ),
    [events, phase.number],
  );

  // Use frozen snapshot while paused so incoming logs don't jump the table.
  const phaseScoped = paused && pausedSnapshot ? pausedSnapshot : livePhaseScoped;
  const bufferedCount =
    paused && pausedSnapshot
      ? Math.max(0, livePhaseScoped.length - pausedSnapshot.length)
      : 0;

  function togglePause() {
    if (paused) {
      setPaused(false);
      setPausedSnapshot(null);
    } else {
      setPausedSnapshot(livePhaseScoped);
      setPaused(true);
    }
  }

  function handleRowPivot(hostname?: string) {
    if (!hostname) return;
    setHostPivot((current) => (current === hostname ? null : hostname));
  }

  useEffect(() => {
    if (phaseScoped.length === 0) return;

    if (!initializedRef.current) {
      for (const event of phaseScoped) seenIdsRef.current.add(event.id);
      initializedRef.current = true;
      return;
    }

    const newlyArrived: string[] = [];
    for (const event of phaseScoped) {
      if (!seenIdsRef.current.has(event.id)) {
        seenIdsRef.current.add(event.id);
        newlyArrived.push(event.id);
      }
    }

    if (newlyArrived.length === 0) return;

    setFreshIds((current) => {
      const next = new Set(current);
      for (const id of newlyArrived) next.add(id);
      return next;
    });

    const timer = window.setTimeout(() => {
      setFreshIds((current) => {
        const next = new Set(current);
        for (const id of newlyArrived) next.delete(id);
        return next;
      });
    }, 1250);

    return () => window.clearTimeout(timer);
  }, [phaseScoped]);

  const ordered = useMemo(
    () =>
      [...phaseScoped].sort((left, right) => {
        const seq = (left.sequence ?? 0) - (right.sequence ?? 0);
        if (seq !== 0) return seq;
        const leftTs = left.timestamp ? Date.parse(left.timestamp) : 0;
        const rightTs = right.timestamp ? Date.parse(right.timestamp) : 0;
        return leftTs - rightTs;
      }),
    [phaseScoped],
  );

  const counts = useMemo(() => {
    const next: Record<SeverityBucket, number> = {
      CRITICAL: 0,
      HIGH: 0,
      MEDIUM: 0,
      LOW: 0,
      INFO: 0,
    };
    for (const event of ordered) next[severityBucket(event.severity)] += 1;
    return next;
  }, [ordered]);

  const filtered = useMemo(() => {
    const needle = deferredQuery.trim().toLowerCase();
    return ordered.filter((event) => {
      const bucket = severityBucket(event.severity);
      if (severity !== "ALL" && bucket !== severity) return false;
      if (
        hostPivot &&
        (event.hostname ?? "").toLowerCase() !== hostPivot.toLowerCase()
      ) {
        return false;
      }
      if (!needle) return true;
      return searchableText(event).includes(needle);
    });
  }, [ordered, severity, hostPivot, deferredQuery]);

  const live = streamStatus === "open" || streamStatus === "connecting";

  return (
    <>
      {expanded ? (
        <div
          className="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm"
          onClick={() => setExpanded(false)}
          aria-hidden="true"
        />
      ) : null}

      <section
        data-expanded={expanded ? "true" : undefined}
        className={cn(
          "soc-panel flex min-h-0 flex-1 flex-col overflow-hidden transition-all duration-200",
          expanded &&
            "!fixed inset-4 z-50 bg-[#050b16]/95 shadow-[0_24px_80px_rgba(0,0,0,0.9)]",
        )}
        aria-label="Live SIEM telemetry"
      >
        <header className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-soc-border bg-soc-bg/45 px-4 py-2.5">
          <div className="flex items-center gap-2.5">
            <TerminalSquare className="h-4 w-4 text-soc-cyan" />
            <div>
              <p className="font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-soc-cyan">
                Live SIEM telemetry
              </p>
              <p className="text-[10px] uppercase tracking-[0.1em] text-soc-dim">
                {filtered.length} shown / {eventsTotal || events.length} catalog
              </p>
            </div>
            <span
              className={cn(
                "ml-0.5 inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-mono text-[9px] font-bold uppercase tracking-[0.12em]",
                paused
                  ? "border-soc-amber/45 bg-soc-amber/15 text-soc-amber"
                  : live
                    ? "border-soc-emerald/40 bg-soc-emerald/10 text-soc-emerald shadow-[0_0_12px_-4px_rgba(16,185,129,0.6)]"
                    : "border-soc-amber/35 bg-soc-amber/10 text-soc-amber",
              )}
            >
              {paused ? (
                <Pause className="h-2.5 w-2.5" />
              ) : live ? (
                <span
                  className="flex h-2.5 items-end gap-[2px]"
                  aria-hidden="true"
                >
                  <span
                    className="eq-bar h-full w-[2px] rounded-full bg-soc-emerald"
                    style={{ animationDelay: "0ms" }}
                  />
                  <span
                    className="eq-bar h-full w-[2px] rounded-full bg-soc-emerald"
                    style={{ animationDelay: "180ms" }}
                  />
                  <span
                    className="eq-bar h-full w-[2px] rounded-full bg-soc-emerald"
                    style={{ animationDelay: "360ms" }}
                  />
                </span>
              ) : (
                <Radio className="h-3 w-3" />
              )}
              {paused
                ? bufferedCount > 0
                  ? `PAUSED (+${bufferedCount})`
                  : "PAUSED"
                : live
                  ? "STREAMING"
                  : "POLLING"}
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            <button
              type="button"
              onClick={() => setSeverity("ALL")}
              className={cn(
                "rounded-full border px-2.5 py-1 font-mono text-[9px] font-bold uppercase tracking-[0.1em] transition-all",
                severity === "ALL"
                  ? "border-soc-cyan/60 bg-soc-cyan/15 text-soc-cyan shadow-[0_0_12px_-4px_rgba(34,211,238,0.6)]"
                  : "border-soc-border bg-soc-bg/60 text-soc-dim hover:border-white/25 hover:text-soc-text",
              )}
            >
              ALL {ordered.length}
            </button>
            {SEVERITY_ORDER.map((bucket) => (
              <button
                key={bucket}
                type="button"
                onClick={() => setSeverity(bucket)}
                className={cn(
                  "rounded-full border px-2.5 py-1 font-mono text-[9px] font-bold uppercase tracking-[0.1em] transition-all",
                  severity === bucket
                    ? severityClass(bucket)
                    : "border-soc-border bg-soc-bg/60 text-soc-dim hover:border-white/25 hover:text-soc-text",
                )}
              >
                {bucket} {counts[bucket]}
              </button>
            ))}

            <div className="relative ml-1">
              <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-soc-dim" />
              <input
                ref={searchInputRef}
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search IP, host, hash… (Ctrl+K)"
                aria-label="Search telemetry"
                spellCheck={false}
                className="h-7 w-56 rounded-full border border-soc-border bg-soc-bg/80 pl-8 pr-7 font-mono text-[10px] text-soc-text outline-none transition placeholder:text-soc-dim focus:border-soc-cyan/60 focus:ring-2 focus:ring-soc-cyan/15"
              />
              {query ? (
                <button
                  type="button"
                  onClick={() => setQuery("")}
                  aria-label="Clear telemetry search"
                  className="absolute right-1.5 top-1/2 grid h-5 w-5 -translate-y-1/2 place-items-center rounded-full text-soc-dim hover:text-soc-text"
                >
                  <X className="h-3 w-3" />
                </button>
              ) : null}
            </div>

            <span className="mx-0.5 hidden h-4 w-px bg-white/10 sm:block" />

            {/* Pause / Resume Stream */}
            <button
              type="button"
              onClick={togglePause}
              className={cn(
                "inline-flex h-7 items-center gap-1.5 rounded-full border px-2.5 font-mono text-[9px] font-bold uppercase tracking-[0.1em] transition-all",
                paused
                  ? "border-soc-emerald/50 bg-soc-emerald/15 text-soc-emerald hover:bg-soc-emerald/25"
                  : "border-soc-border bg-soc-bg/70 text-soc-muted hover:border-soc-amber/50 hover:text-soc-amber",
              )}
              title={paused ? "Resume live stream" : "Pause live stream"}
            >
              {paused ? (
                <>
                  <Play className="h-3 w-3" />
                  Resume
                </>
              ) : (
                <>
                  <Pause className="h-3 w-3" />
                  Pause
                </>
              )}
            </button>

            {/* Expand / Collapse Fullscreen */}
            <button
              type="button"
              onClick={() => setExpanded((current) => !current)}
              className={cn(
                "inline-flex h-7 items-center gap-1.5 rounded-full border px-2.5 font-mono text-[9px] font-bold uppercase tracking-[0.1em] transition-all",
                expanded
                  ? "border-soc-cyan/60 bg-soc-cyan/15 text-soc-cyan hover:bg-soc-cyan/25"
                  : "border-soc-border bg-soc-bg/70 text-soc-muted hover:border-soc-cyan/50 hover:text-soc-cyan",
              )}
              title={expanded ? "Collapse telemetry (Esc)" : "Expand telemetry fullscreen"}
            >
              {expanded ? (
                <>
                  <Minimize2 className="h-3 w-3" />
                  Collapse
                </>
              ) : (
                <>
                  <Maximize2 className="h-3 w-3" />
                  Expand
                </>
              )}
            </button>
          </div>
        </header>

        <div className="min-h-0 flex-1 overflow-y-auto">
          {eventsStatus === "loading" && events.length === 0 ? (
            <div className="space-y-1.5 p-3" aria-hidden="true">
              {Array.from({ length: 8 }, (_, index) => (
                <div key={index} className="skeleton h-6 rounded" />
              ))}
            </div>
          ) : events.length === 0 ? (
            <div className="grid h-full min-h-24 place-items-center px-4 text-center">
              <div>
                <p className="font-mono text-[11px] font-bold uppercase tracking-[0.12em] text-soc-muted">
                  Telemetry waiting
                </p>
                <p className="mt-1 text-[11px] leading-5 text-soc-dim">
                  {eventsError ??
                    "Waiting for Ops Command. Packets appear here after an operator starts the run."}
                </p>
              </div>
            </div>
          ) : filtered.length === 0 ? (
            <div className="grid h-full min-h-24 place-items-center px-4 text-center">
              <div className="space-y-2">
                <p className="font-mono text-[11px] uppercase tracking-[0.12em] text-soc-dim">
                  No packets match this filter.
                </p>
                {hostPivot ? (
                  <button
                    type="button"
                    onClick={() => setHostPivot(null)}
                    className="rounded-full border border-soc-cyan/40 bg-soc-cyan/10 px-3 py-1 font-mono text-[10px] font-semibold text-soc-cyan hover:bg-soc-cyan/20"
                  >
                    Clear host pivot ({hostPivot})
                  </button>
                ) : null}
              </div>
            </div>
          ) : (
            <table className="w-full table-fixed border-collapse font-mono text-[10px]">
              <thead className="sticky top-0 z-10 bg-soc-panel-2 text-[9px] uppercase tracking-[0.12em] text-soc-dim">
                <tr className="border-b border-soc-border">
                  <th className="w-[5.5rem] px-3 py-1.5 text-left font-semibold">Time</th>
                  <th className="w-[5.5rem] px-2 py-1.5 text-left font-semibold">Severity</th>
                  <th className="w-[9rem] px-2 py-1.5 text-left font-semibold">Event</th>
                  <th className="w-[8.5rem] px-2 py-1.5 text-left font-semibold">Host</th>
                  <th className="w-[7rem] px-2 py-1.5 text-left font-semibold">Actor</th>
                  <th className="px-3 py-1.5 text-left font-semibold">Packets</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((event) => {
                  const bucket = severityBucket(event.severity);
                  const packets = packetText(event);
                  const isFresh = freshIds.has(event.id);
                  const isPivoted =
                    Boolean(hostPivot) &&
                    (event.hostname ?? "").toLowerCase() ===
                      hostPivot!.toLowerCase();
                  return (
                    <tr
                      key={event.id}
                      onClick={() => handleRowPivot(event.hostname)}
                      title={
                        event.hostname
                          ? isPivoted
                            ? `Click to clear pivot on ${event.hostname}`
                            : `Click to pivot on host ${event.hostname}`
                          : undefined
                      }
                      className={cn(
                        "border-b border-soc-border-soft/70 align-top transition-colors",
                        event.hostname && "cursor-pointer",
                        isPivoted
                          ? "bg-soc-cyan/[0.09] hover:bg-soc-cyan/[0.13]"
                          : "hover:bg-white/[0.04]",
                        rowAccent(bucket),
                        isFresh && "packet-flash",
                      )}
                    >
                      <td className="whitespace-nowrap px-3 py-1.5 text-soc-dim">
                        {formatTime(event.timestamp)}
                      </td>
                      <td className="px-2 py-1.5">
                        <span
                          className={cn(
                            "inline-flex rounded-full border px-2 py-0.5 text-[8px] font-bold uppercase tracking-[0.08em]",
                            severityClass(bucket),
                          )}
                        >
                          {bucket}
                        </span>
                      </td>
                      <td className="truncate px-2 py-1.5 text-soc-muted" title={event.eventType}>
                        {event.eventType ?? "event"}
                      </td>
                      <td
                        className={cn(
                          "truncate px-2 py-1.5 font-semibold",
                          isPivoted ? "text-soc-cyan" : "text-soc-text",
                        )}
                        title={event.hostname}
                      >
                        {event.hostname ?? "—"}
                      </td>
                      <td
                        className="truncate px-2 py-1.5 text-soc-muted"
                        title={[event.username, event.sourceIp]
                          .filter(Boolean)
                          .join(" @ ")}
                      >
                        {event.username ?? event.sourceIp ?? "—"}
                      </td>
                      <td className="px-3 py-1.5 text-soc-text/90">
                        <span
                          className="line-clamp-2 break-words"
                          title={packets}
                        >
                          {packets}
                        </span>
                        {event.sourceIp || event.destinationIp ? (
                          <span className="mt-0.5 block truncate text-[9px] text-soc-dim">
                            {event.sourceIp ?? "?"} → {event.destinationIp ?? "?"}
                            {event.processName ? ` · ${event.processName}` : ""}
                          </span>
                        ) : null}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>

        {/* Bottom Command Bar */}
        <footer className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-t border-soc-border bg-soc-bg/65 px-4 py-1.5 font-mono text-[10px]">
          <div className="flex items-center gap-2.5 text-soc-dim">
            <span className="tabular-nums text-soc-muted">
              {filtered.length} {filtered.length === 1 ? "event" : "events"}
            </span>
            <span className="text-white/15">|</span>
            {hostPivot ? (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-soc-cyan/45 bg-soc-cyan/15 px-2.5 py-0.5 text-[9px] font-bold uppercase tracking-[0.1em] text-soc-cyan">
                <Crosshair className="h-3 w-3" />
                Host pivot: {hostPivot}
                <button
                  type="button"
                  onClick={() => setHostPivot(null)}
                  aria-label={`Clear host pivot ${hostPivot}`}
                  className="ml-0.5 rounded-full p-0.5 hover:bg-soc-cyan/25 hover:text-white"
                >
                  <X className="h-2.5 w-2.5" />
                </button>
              </span>
            ) : (
              <span className="text-soc-dim">
                No active host pivot · Click any log row to pivot
              </span>
            )}
          </div>

          <button
            type="button"
            onClick={() => {
              searchInputRef.current?.focus();
              searchInputRef.current?.select();
            }}
            className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-soc-panel/80 px-2.5 py-0.5 text-[9px] text-soc-muted transition-colors hover:border-soc-cyan/45 hover:text-soc-cyan"
          >
            <Search className="h-3 w-3" />
            <span>Quick filter</span>
            <kbd className="rounded border border-white/15 bg-soc-bg px-1 py-px text-[8px] font-bold text-soc-text">
              Ctrl+K
            </kbd>
          </button>
        </footer>
      </section>
    </>
  );
}
