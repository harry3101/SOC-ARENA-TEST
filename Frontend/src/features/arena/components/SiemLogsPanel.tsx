import { useDeferredValue, useEffect, useMemo, useState } from "react";
import { Radio, Search, TerminalSquare, X } from "lucide-react";

import { useArena } from "@/app/providers/arena-context";
import { useActivePhaseView } from "@/features/arena/hooks/useActivePhaseView";
import { ATTACKER_STAGES } from "@/features/arena/hooks/useAttackerProgression";
import { cn } from "@/lib/cn";
import { formatTime } from "@/lib/format";
import { phaseCodeFromNumber, phaseNumberFromId } from "@/lib/phaseId";
import type { EventRecord } from "@/types/api";

type SeverityBucket = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW" | "INFO";
type SubphaseFilter = "ALL" | "RECON" | "INITIAL_ACCESS" | "EXECUTION" | "EXFILTRATION";

const SEVERITY_ORDER: SeverityBucket[] = [
  "CRITICAL",
  "HIGH",
  "MEDIUM",
  "LOW",
  "INFO",
];

const SUBPHASE_FILTERS: { id: SubphaseFilter; label: string }[] = [
  { id: "ALL", label: "ALL STAGES" },
  { id: "INITIAL_ACCESS", label: "INITIAL ACCESS" },
  { id: "RECON", label: "RECON" },
  { id: "EXECUTION", label: "EXECUTION" },
  { id: "EXFILTRATION", label: "EXFIL" },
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
    return "border-soc-red/45 bg-soc-red/15 text-soc-red";
  }
  if (bucket === "HIGH") {
    return "border-orange-500/45 bg-orange-500/15 text-orange-400";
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
  if (bucket === "CRITICAL") return "border-l-soc-red/70";
  if (bucket === "HIGH") return "border-l-orange-500/60";
  if (bucket === "MEDIUM") return "border-l-soc-amber/50";
  if (bucket === "LOW") return "border-l-soc-cyan/35";
  return "border-l-transparent";
}

type KillChainStage = Exclude<SubphaseFilter, "ALL">;

function normalizeSubphase(event: EventRecord): KillChainStage | null {
  const raw = (event.subphaseId || event.subphaseTitle || "").trim().toUpperCase();
  if (!raw) return null;
  const compact = raw.replace(/[\s-]+/g, "_");
  if (compact.includes("EXFIL")) return "EXFILTRATION";
  if (compact.includes("EXECUTION")) return "EXECUTION";
  if (compact.includes("INITIAL")) return "INITIAL_ACCESS";
  if (compact.includes("RECON")) return "RECON";
  return null;
}

function subphaseLabel(event: EventRecord): string {
  const stage = normalizeSubphase(event);
  if (stage === "INITIAL_ACCESS") return ATTACKER_STAGES[0];
  if (stage === "RECON") return ATTACKER_STAGES[1];
  if (stage === "EXECUTION") return ATTACKER_STAGES[2];
  if (stage === "EXFILTRATION") return ATTACKER_STAGES[3];
  return event.subphaseTitle || event.subphaseId || "—";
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
    event.message,
    event.subphaseId,
    event.subphaseTitle,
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
  const [subphase, setSubphase] = useState<SubphaseFilter>("ALL");
  const deferredQuery = useDeferredValue(query);

  useEffect(() => {
    // Live feed only — empty until Ops starts; refresh on phase changes.
    void ensureEvents(true);
  }, [ensureEvents, phase.number, phase.status]);

  // Strict active-phase SIEM — never show another phase's logs.
  const phaseScoped = useMemo(
    () =>
      events.filter(
        (event) => phaseNumberFromId(event.phaseId) === phase.number,
      ),
    [events, phase.number],
  );

  // Oldest→newest so kill-chain stages read top-to-bottom as the bar advances.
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

  const subphaseCounts = useMemo(() => {
    const next: Record<KillChainStage, number> = {
      RECON: 0,
      INITIAL_ACCESS: 0,
      EXECUTION: 0,
      EXFILTRATION: 0,
    };
    for (const event of ordered) {
      const stage = normalizeSubphase(event);
      if (stage) next[stage] += 1;
    }
    return next;
  }, [ordered]);

  const filtered = useMemo(() => {
    const needle = deferredQuery.trim().toLowerCase();
    return ordered.filter((event) => {
      const bucket = severityBucket(event.severity);
      if (severity !== "ALL" && bucket !== severity) return false;
      if (subphase !== "ALL" && normalizeSubphase(event) !== subphase) {
        return false;
      }
      if (!needle) return true;
      return searchableText(event).includes(needle);
    });
  }, [ordered, severity, subphase, deferredQuery]);

  const live = streamStatus === "open" || streamStatus === "connecting";

  return (
    <section
      className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-lg border border-soc-border bg-soc-panel"
      aria-label="Live SIEM telemetry"
    >
      <header className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-soc-border bg-soc-bg/45 px-4 py-2">
        <div className="flex items-center gap-2">
          <TerminalSquare className="h-4 w-4 text-soc-cyan" />
          <div>
            <p className="font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-soc-cyan">
              Live SIEM telemetry
            </p>
            <p className="text-[10px] uppercase tracking-[0.1em] text-soc-dim">
              {phaseCodeFromNumber(phase.number)} · {filtered.length} shown /{" "}
              {eventsTotal || events.length} catalog
            </p>
          </div>
          <span
            className={cn(
              "ml-1 inline-flex items-center gap-1 rounded border px-1.5 py-0.5 font-mono text-[9px] font-bold uppercase tracking-[0.12em]",
              live
                ? "border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald"
                : "border-soc-amber/35 bg-soc-amber/10 text-soc-amber",
            )}
          >
            <Radio className="h-3 w-3" />
            {live ? "STREAMING" : "POLLING"}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => setSeverity("ALL")}
            className={cn(
              "rounded border px-1.5 py-0.5 font-mono text-[9px] font-bold uppercase tracking-[0.1em] transition-colors",
              severity === "ALL"
                ? "border-soc-cyan/50 bg-soc-cyan/10 text-soc-cyan"
                : "border-soc-border bg-soc-bg/60 text-soc-dim hover:text-soc-text",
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
                "rounded border px-1.5 py-0.5 font-mono text-[9px] font-bold uppercase tracking-[0.1em] transition-colors",
                severity === bucket
                  ? severityClass(bucket)
                  : "border-soc-border bg-soc-bg/60 text-soc-dim hover:text-soc-text",
              )}
            >
              {bucket} {counts[bucket]}
            </button>
          ))}

          <div className="relative">
            <Search className="pointer-events-none absolute left-2 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-soc-dim" />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search IP, host, hash, keyword…"
              aria-label="Search telemetry"
              spellCheck={false}
              className="h-7 w-56 rounded border border-soc-border bg-soc-bg pl-7 pr-7 font-mono text-[10px] text-soc-text outline-none transition placeholder:text-soc-dim focus:border-soc-cyan/60 focus:ring-2 focus:ring-soc-cyan/10"
            />
            {query ? (
              <button
                type="button"
                onClick={() => setQuery("")}
                aria-label="Clear telemetry search"
                className="absolute right-1 top-1/2 grid h-5 w-5 -translate-y-1/2 place-items-center rounded text-soc-dim hover:text-soc-text"
              >
                <X className="h-3 w-3" />
              </button>
            ) : null}
          </div>
        </div>
      </header>

      <div className="flex shrink-0 flex-wrap items-center gap-1.5 border-b border-soc-border-soft bg-soc-bg/30 px-4 py-1.5">
        <span className="mr-1 font-mono text-[9px] font-bold uppercase tracking-[0.14em] text-soc-dim">
          Kill chain
        </span>
        {SUBPHASE_FILTERS.map((filter) => {
          const count =
            filter.id === "ALL"
              ? ordered.length
              : subphaseCounts[filter.id];
          return (
            <button
              key={filter.id}
              type="button"
              onClick={() => setSubphase(filter.id)}
              className={cn(
                "rounded border px-1.5 py-0.5 font-mono text-[9px] font-bold uppercase tracking-[0.1em] transition-colors",
                subphase === filter.id
                  ? "border-soc-cyan/50 bg-soc-cyan/10 text-soc-cyan"
                  : "border-soc-border bg-soc-bg/60 text-soc-dim hover:text-soc-text",
              )}
            >
              {filter.label} {count}
            </button>
          );
        })}
      </div>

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
                  "Waiting for Ops Command — SIEM stays empty until an operator starts the phase. Logs then appear in order: Initial Access → Recon → Execution → Exfiltration."}
              </p>
            </div>
          </div>
        ) : filtered.length === 0 ? (
          <div className="grid h-full min-h-24 place-items-center px-4 text-center">
            <p className="font-mono text-[11px] uppercase tracking-[0.12em] text-soc-dim">
              No events match this filter.
            </p>
          </div>
        ) : (
          <table className="w-full table-fixed border-collapse font-mono text-[10px]">
            <thead className="sticky top-0 z-10 bg-soc-panel-2 text-[9px] uppercase tracking-[0.12em] text-soc-dim">
              <tr className="border-b border-soc-border">
                <th className="w-[5.5rem] px-3 py-1.5 text-left font-semibold">Time</th>
                <th className="w-[4.5rem] px-2 py-1.5 text-left font-semibold">Phase</th>
                <th className="w-[6.5rem] px-2 py-1.5 text-left font-semibold">Stage</th>
                <th className="w-[5.5rem] px-2 py-1.5 text-left font-semibold">Severity</th>
                <th className="w-[9rem] px-2 py-1.5 text-left font-semibold">Event</th>
                <th className="w-[8.5rem] px-2 py-1.5 text-left font-semibold">Host</th>
                <th className="w-[7rem] px-2 py-1.5 text-left font-semibold">Actor</th>
                <th className="px-3 py-1.5 text-left font-semibold">Message</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((event) => {
                const bucket = severityBucket(event.severity);
                const eventPhase =
                  phaseNumberFromId(event.phaseId) ?? phase.number;
                const stage = subphaseLabel(event);
                return (
                  <tr
                    key={event.id}
                    className={cn(
                      "border-b border-soc-border-soft/70 border-l-2 align-top transition-colors hover:bg-white/[0.025]",
                      rowAccent(bucket),
                    )}
                  >
                    <td className="whitespace-nowrap px-3 py-1.5 text-soc-dim">
                      {formatTime(event.timestamp)}
                    </td>
                    <td className="px-2 py-1.5 font-mono text-[9px] text-soc-cyan">
                      {phaseCodeFromNumber(eventPhase)}
                    </td>
                    <td
                      className="truncate px-2 py-1.5 font-mono text-[9px] text-soc-amber"
                      title={event.subphaseId || stage}
                    >
                      {stage}
                    </td>
                    <td className="px-2 py-1.5">
                      <span
                        className={cn(
                          "inline-flex rounded border px-1.5 py-0.5 text-[8px] font-bold uppercase tracking-[0.08em]",
                          severityClass(bucket),
                        )}
                      >
                        {bucket}
                      </span>
                    </td>
                    <td className="truncate px-2 py-1.5 text-soc-muted" title={event.eventType}>
                      {event.eventType ?? "event"}
                    </td>
                    <td className="truncate px-2 py-1.5 text-soc-text" title={event.hostname}>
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
                        title={event.message}
                      >
                        {event.message ??
                          ([
                            event.eventType,
                            event.processName,
                            event.sourceIp,
                            event.destinationIp,
                          ]
                            .filter(Boolean)
                            .join(" · ") || "Scenario event")}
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
    </section>
  );
}
