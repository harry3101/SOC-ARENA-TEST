import { Clock3, Crosshair, Flag, Target } from "lucide-react";

import { useArena } from "@/app/providers/arena-context";
import { AttackerProgressionBar } from "@/features/arena/components/AttackerProgressionBar";
import { useAttackerProgression } from "@/features/arena/hooks/useAttackerProgression";
import { cn } from "@/lib/cn";
import { formatDuration, formatNumber, formatTime } from "@/lib/format";
import { phaseNumberFromId } from "@/lib/phaseId";
import type { ActivePhaseView } from "@/features/arena/hooks/useActivePhaseView";
import type { PhaseStatus } from "@/features/ops/types";

function statusTone(status: PhaseStatus): string {
  if (status === "RUNNING") {
    return "border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald";
  }
  if (status === "PAUSED") {
    return "border-soc-amber/35 bg-soc-amber/10 text-soc-amber";
  }
  if (status === "COMPLETED") {
    return "border-soc-cyan/35 bg-soc-cyan/10 text-soc-cyan";
  }
  return "border-soc-border bg-soc-bg text-soc-dim";
}

export function PhaseStorylinePanel({ phase }: { phase: ActivePhaseView }) {
  const { events } = useArena();
  const progression = useAttackerProgression(phase);
  // Prefer live Pratiksha logs for the active ops phase; fall back to
  // Nagasai/backend phase intelligence milestones.
  const phaseEvents = events.filter(
    (event) => phaseNumberFromId(event.phaseId) === phase.number,
  );
  const liveMilestones = [...phaseEvents]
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
  const milestones =
    liveMilestones.length > 0 ? liveMilestones : phase.milestones;

  return (
    <section
      className="soc-panel flex h-full min-h-0 flex-col overflow-hidden"
      aria-label="Phase storyline"
    >
      <header className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-soc-border bg-soc-bg/45 px-4 py-2.5">
        <div className="flex min-w-0 items-center gap-2">
          <Target className="h-4 w-4 shrink-0 text-soc-cyan" />
          <div className="min-w-0">
            <p className="font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-soc-cyan">
              Phase intelligence
            </p>
            <p className="truncate text-[10px] uppercase tracking-[0.1em] text-soc-dim">
              {phase.mitre}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-1.5">
          <span
            className={cn(
              "inline-flex items-center rounded border px-2 py-0.5 font-mono text-[9px] font-bold uppercase tracking-[0.14em]",
              statusTone(phase.status),
            )}
          >
            {phase.status}
          </span>
          <span className="inline-flex items-center gap-1 rounded border border-soc-border bg-soc-bg px-2 py-0.5 font-mono text-[9px] font-bold text-soc-amber">
            <Clock3 className="h-3 w-3" />
            {formatDuration(phase.remainingSeconds)}
          </span>
        </div>
      </header>

      <AttackerProgressionBar progression={progression} />

      <div className="min-h-0 flex-1 space-y-4 overflow-y-auto p-4">
        <div>
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="text-base font-semibold leading-tight text-white">
              {phase.name}
            </h2>
            <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-soc-dim">
              Phase {String(phase.number).padStart(2, "0")} /{" "}
              {String(phase.totalPhases).padStart(2, "0")}
            </span>
          </div>
          <p className="mt-2 text-xs leading-6 text-soc-muted">
            {phase.summary}
          </p>

          <div className="mt-3">
            <div className="flex items-center justify-between font-mono text-[9px] uppercase tracking-[0.14em] text-soc-dim">
              <span>Phase window</span>
              <span>
                {formatDuration(phase.elapsedSeconds)} /{" "}
                {formatDuration(phase.durationSeconds)}
              </span>
            </div>
            <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-soc-border-soft">
              <div
                className="h-full rounded-full bg-soc-cyan transition-[width] duration-700"
                style={{ width: `${phase.progressPercentage}%` }}
              />
            </div>
          </div>
        </div>

        <div>
          <p className="flex items-center gap-1.5 font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-soc-cyan">
            <Crosshair className="h-3.5 w-3.5" />
            Active objectives
          </p>
          <ul className="mt-2 space-y-1.5">
            {phase.objectives.map((objective, index) => (
              <li
                key={objective}
                className="soc-inset flex items-start gap-2 px-3 py-2 text-[11px] leading-5 text-soc-muted"
              >
                <span className="mt-0.5 grid h-4 w-4 shrink-0 place-items-center rounded border border-soc-cyan/30 bg-soc-cyan/10 font-mono text-[8px] font-bold text-soc-cyan">
                  {String(index + 1).padStart(2, "0")}
                </span>
                <span>{objective}</span>
              </li>
            ))}
          </ul>
        </div>

        <div>
          <p className="flex items-center gap-1.5 font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-soc-cyan">
            <Flag className="h-3.5 w-3.5" />
            Attacker milestones
          </p>
          <ol className="mt-2 space-y-2 border-l border-soc-border pl-3">
            {milestones.map((milestone) => (
              <li key={`${milestone.time}-${milestone.text}`} className="relative">
                <span className="absolute -left-[17px] top-1.5 h-1.5 w-1.5 rounded-full bg-soc-emerald shadow-[0_0_6px_rgba(16,185,129,0.8)]" />
                <p className="font-mono text-[10px] font-semibold text-soc-emerald">
                  {milestone.time}
                </p>
                <p className="mt-0.5 text-[11px] leading-5 text-soc-muted">
                  {milestone.text}
                </p>
              </li>
            ))}
          </ol>
        </div>

        {phase.backendPhase && phase.backendPhase.questionIds.length > 0 ? (
          <p className="flex items-center justify-between rounded-lg border border-soc-border-soft bg-soc-bg/60 px-3 py-2 font-mono text-[10px] text-soc-dim">
            <span>Scored objectives in this phase</span>
            <span className="font-bold text-soc-text">
              {formatNumber(phase.backendPhase.questionIds.length)}
            </span>
          </p>
        ) : null}
      </div>
    </section>
  );
}
