import { useMemo, type ReactNode } from "react";
import { Crosshair, Flag, ShieldAlert, Target } from "lucide-react";

import { useArena } from "@/app/providers/arena-context";
import { AttackerProgressionBar } from "@/features/arena/components/AttackerProgressionBar";
import { useAttackerProgression } from "@/features/arena/hooks/useAttackerProgression";
import { cn } from "@/lib/cn";
import { formatDuration, formatNumber, formatTime } from "@/lib/format";
import { phaseNumberFromId } from "@/lib/phaseId";
import type { ActivePhaseView } from "@/features/arena/hooks/useActivePhaseView";

const INTEL_TOKEN_RE =
  /(\b(?:TA\d{4}|T\d{4}(?:\.\d{3})?|[A-Z]{2,5}-\d{2,4}|\d{1,3}(?:\.\d{1,3}){3}|[A-Za-z0-9_-]+\.(?:exe|ps1|dll|bat|sh|py)|PowerShell|TokenReplay|SigninLogs|AuditLogs|MailboxRuleCreated|ForwardAll|Kerberoasting|Mimikatz|Sysmon|LSASS|OAuth)\b)/g;

/** Highlight hostnames, MITRE IDs, IPs, and key telemetry terms in monospace. */
function highlightIntelText(text: string): ReactNode[] {
  return text.split(INTEL_TOKEN_RE).map((part, index) => {
    if (index % 2 === 1) {
      const isAlertTerm =
        /^(?:TokenReplay|MailboxRuleCreated|ForwardAll|Kerberoasting|Mimikatz|LSASS|PowerShell)$/i.test(
          part,
        );
      return (
        <span
          key={`${part}-${index}`}
          className={cn(
            "rounded px-1 py-px font-mono text-[11px] font-semibold",
            isAlertTerm
              ? "bg-soc-amber/12 text-soc-amber"
              : "bg-soc-cyan/10 text-soc-cyan",
          )}
        >
          {part}
        </span>
      );
    }
    return part;
  });
}

export function PhaseStorylinePanel({ phase }: { phase: ActivePhaseView }) {
  const { events } = useArena();
  const progression = useAttackerProgression(phase);

  const milestones = useMemo(() => {
    const phaseEvents = events.filter(
      (event) => phaseNumberFromId(event.phaseId) === phase.number,
    );
    if (phaseEvents.length === 0) return phase.milestones;
    return [...phaseEvents]
      .slice(-4)
      .reverse()
      .map((event) => ({
        time: formatTime(event.timestamp),
        text:
          event.message ??
          ([event.eventType, event.hostname, event.username]
            .filter(Boolean)
            .join(" · ") || "Scenario event"),
      }));
  }, [events, phase.number, phase.milestones]);

  const highlightedSummary = useMemo(
    () => highlightIntelText(phase.summary),
    [phase.summary],
  );

  return (
    <section
      className="soc-panel flex h-full min-h-0 flex-col overflow-hidden"
      aria-label="Phase storyline"
    >
      <header className="flex shrink-0 items-center justify-between gap-2 border-b border-soc-border bg-soc-bg/45 px-4 py-2.5">
        <div className="flex min-w-0 items-center gap-2">
          <Target className="h-4 w-4 shrink-0 text-soc-cyan" />
          <p className="font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-soc-cyan">
            Phase intelligence
          </p>
        </div>
        <span className="rounded-full border border-soc-border bg-soc-bg/80 px-2.5 py-0.5 font-mono text-[9px] font-bold uppercase tracking-[0.12em] text-soc-dim">
          Phase {String(phase.number).padStart(2, "0")} /{" "}
          {String(phase.totalPhases).padStart(2, "0")}
        </span>
      </header>

      <AttackerProgressionBar progression={progression} />

      <div className="min-h-0 flex-1 space-y-4 overflow-y-auto overflow-x-hidden overscroll-contain p-4 [contain:layout_paint]">
        <div className="min-w-0">
          {/* MITRE ATT&CK Tactic Pill */}
          {phase.mitre ? (
            <div className="mb-2 inline-flex max-w-full items-center gap-1.5 rounded-full border border-soc-cyan/35 bg-soc-cyan/10 px-2.5 py-0.5 shadow-[0_0_14px_-6px_rgba(34,211,238,0.65)]">
              <ShieldAlert className="h-3 w-3 shrink-0 text-soc-cyan" />
              <span className="truncate font-mono text-[9px] font-bold uppercase tracking-[0.14em] text-soc-cyan">
                {phase.mitre}
              </span>
            </div>
          ) : null}

          <h2 className="break-words text-base font-semibold leading-snug tracking-tight text-white">
            {phase.name}
          </h2>

          <p className="mt-2 break-words text-xs leading-6 text-soc-muted">
            {highlightedSummary}
          </p>

          {/* Phase Window Progress */}
          <div className="mt-3.5 rounded-xl border border-soc-border-soft bg-soc-bg/50 px-3 py-2">
            <div className="flex items-center justify-between font-mono text-[9px] uppercase tracking-[0.14em] text-soc-dim">
              <span>Phase window</span>
              <span className="tabular-nums text-soc-text">
                {formatDuration(phase.elapsedSeconds)} /{" "}
                {formatDuration(phase.durationSeconds)}
              </span>
            </div>
            <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-soc-border-soft">
              <div
                className="h-full rounded-full bg-gradient-to-r from-soc-cyan to-soc-emerald shadow-[0_0_10px_rgba(34,211,238,0.65)] transition-[width] duration-700"
                style={{ width: `${phase.progressPercentage}%` }}
              />
            </div>
          </div>
        </div>

        <div className="min-w-0">
          <p className="flex items-center gap-1.5 font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-soc-cyan">
            <Crosshair className="h-3.5 w-3.5" />
            Active objectives
          </p>
          <ul className="mt-2 space-y-1.5">
            {phase.objectives.map((objective, index) => (
              <li
                key={objective}
                className="soc-inset flex items-start gap-2.5 rounded-xl px-3 py-2 text-[11px] leading-5 text-soc-muted transition-colors hover:border-soc-cyan/30 hover:text-soc-text"
              >
                <span className="mt-0.5 grid h-4 w-4 shrink-0 place-items-center rounded-full border border-soc-cyan/35 bg-soc-cyan/10 font-mono text-[8px] font-bold text-soc-cyan">
                  {String(index + 1).padStart(2, "0")}
                </span>
                <span className="min-w-0 break-words">
                  {highlightIntelText(objective)}
                </span>
              </li>
            ))}
          </ul>
        </div>

        <div className="min-w-0">
          <p className="flex items-center gap-1.5 font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-soc-cyan">
            <Flag className="h-3.5 w-3.5" />
            Attacker milestones
          </p>
          <ol className="mt-2 space-y-2.5 border-l border-soc-border pl-3.5">
            {milestones.map((milestone) => (
              <li key={`${milestone.time}-${milestone.text}`} className="relative">
                <span className="absolute -left-[18px] top-1.5 h-2 w-2 rounded-full border border-soc-bg bg-soc-emerald shadow-[0_0_8px_rgba(16,185,129,0.85)]" />
                <p className="font-mono text-[10px] font-semibold tabular-nums text-soc-emerald">
                  {milestone.time}
                </p>
                <p className="mt-0.5 break-words text-[11px] leading-5 text-soc-muted">
                  {highlightIntelText(milestone.text)}
                </p>
              </li>
            ))}
          </ol>
        </div>

        {phase.backendPhase && phase.backendPhase.questionIds.length > 0 ? (
          <p className="flex items-center justify-between rounded-xl border border-soc-border-soft bg-soc-bg/60 px-3 py-2 font-mono text-[10px] text-soc-dim">
            <span>Scored objectives in this phase</span>
            <span className="rounded-full border border-soc-cyan/30 bg-soc-cyan/10 px-2 py-0.5 font-bold tabular-nums text-soc-cyan">
              {formatNumber(phase.backendPhase.questionIds.length)}
            </span>
          </p>
        ) : null}
      </div>
    </section>
  );
}
