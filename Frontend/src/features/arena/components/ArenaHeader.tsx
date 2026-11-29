import { Clock3, ShieldCheck, Trophy } from "lucide-react";

import { cn } from "@/lib/cn";
import { formatDuration, formatNumber } from "@/lib/format";
import type { PhaseStatus } from "@/features/ops/types";

function phaseDotClass(status: PhaseStatus): string {
  if (status === "RUNNING") {
    return "bg-soc-emerald shadow-[0_0_8px_2px_rgba(16,185,129,0.55)]";
  }
  if (status === "PAUSED") return "bg-soc-amber";
  if (status === "COMPLETED") return "bg-soc-cyan";
  return "bg-soc-dim";
}

export function ArenaHeader({
  phaseCode,
  phaseNumber,
  totalPhases,
  phaseName,
  phaseStatus,
  remainingSeconds,
  handle,
  teamName,
  rank,
  points,
  online,
  urgent,
  onOpenTop10,
}: {
  phaseCode: string;
  phaseNumber: number;
  totalPhases: number;
  phaseName: string;
  phaseStatus: PhaseStatus;
  remainingSeconds: number;
  handle: string;
  teamName: string;
  rank: number | null;
  points: number;
  online: boolean;
  urgent: boolean;
  onOpenTop10: () => void;
}) {
  const rankLabel = rank != null ? `#${String(rank).padStart(2, "0")}` : "—";

  return (
    <header className="flex h-14 shrink-0 items-center justify-between gap-3 border-b border-soc-border bg-soc-panel/95 px-4 backdrop-blur">
      <div className="flex min-w-0 items-center gap-3">
        <div className="flex shrink-0 items-center gap-2">
          <span className="grid h-8 w-8 place-items-center rounded-lg border border-soc-cyan/30 bg-soc-cyan/10 text-soc-cyan">
            <ShieldCheck className="h-4 w-4" />
          </span>
          <div className="leading-tight">
            <p className="font-mono text-sm font-bold tracking-[0.16em] text-white">
              SOC ARENA
            </p>
            <p className="hidden text-[9px] font-medium uppercase tracking-[0.2em] text-soc-dim sm:block">
              Analyst console
            </p>
          </div>
        </div>

        <span className="hidden h-6 w-px bg-soc-border md:block" />

        <div className="min-w-0">
          <p className="truncate font-mono text-[11px] font-semibold uppercase tracking-[0.1em] text-soc-cyan">
            PHASE {String(phaseNumber).padStart(2, "0")} /{" "}
            {String(totalPhases).padStart(2, "0")} — {phaseName}
          </p>
          <p className="mt-0.5 flex items-center gap-1.5 font-mono text-[9px] uppercase tracking-[0.16em] text-soc-dim">
            <span
              className={cn(
                "h-1.5 w-1.5 rounded-full",
                phaseDotClass(phaseStatus),
              )}
            />
            {phaseStatus}
            <span className="text-soc-border">•</span>
            {phaseCode}
          </p>
        </div>

        <div
          className={cn(
            "flex shrink-0 items-center gap-1.5 rounded-md border px-2.5 py-1.5 transition-colors",
            urgent
              ? "border-soc-red/50 bg-soc-red/10"
              : "border-soc-border bg-soc-bg",
          )}
          aria-label={urgent ? "Urgent: phase ending soon" : "Phase countdown"}
        >
          <Clock3
            className={cn(
              "h-3.5 w-3.5",
              urgent ? "text-soc-red" : "text-soc-amber",
            )}
          />
          <span
            className={cn(
              "font-mono text-sm font-bold tabular-nums tracking-wide",
              urgent ? "urgent-countdown text-soc-red" : "text-white",
            )}
          >
            {formatDuration(remainingSeconds)}
          </span>
        </div>
      </div>

      <div className="flex shrink-0 items-center gap-2">
        <div
          className="flex items-center gap-2 rounded-md border border-soc-border bg-soc-bg px-2.5 py-1.5"
          title={teamName || handle}
        >
          <span className="max-w-[8rem] truncate font-mono text-[11px] font-semibold text-soc-text">
            {handle}
          </span>
          <span className="text-soc-border">|</span>
          <span className="font-mono text-[11px] font-semibold text-soc-cyan">
            {rankLabel}
          </span>
          <span className="text-soc-border">|</span>
          <span className="whitespace-nowrap font-mono text-[11px] font-semibold text-soc-emerald">
            {formatNumber(points)} PTS
          </span>
        </div>

        <button
          type="button"
          onClick={onOpenTop10}
          className="inline-flex h-8 items-center gap-1.5 rounded-md border border-soc-border bg-soc-panel-2 px-2.5 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-soc-muted transition-colors hover:border-soc-amber/40 hover:text-soc-amber focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40"
          aria-label="Open top 10 standings"
        >
          <Trophy className="h-3.5 w-3.5" />
          Top 10
        </button>

        <span
          role="status"
          aria-live="polite"
          aria-label={online ? "Live connection" : "Offline"}
          className={cn(
            "inline-flex h-8 items-center gap-2 rounded-md border px-2.5 font-mono text-[10px] font-bold uppercase tracking-[0.12em]",
            online
              ? "border-soc-emerald/30 bg-soc-emerald/10 text-soc-emerald"
              : "border-soc-red/30 bg-soc-red/10 text-soc-red",
          )}
        >
          <span
            className={cn(
              "h-2 w-2 rounded-full",
              online
                ? "bg-soc-emerald shadow-[0_0_8px_2px_rgba(16,185,129,0.55)]"
                : "bg-soc-red shadow-[0_0_8px_2px_rgba(239,68,68,0.5)]",
            )}
          />
          {online ? "LIVE" : "OFFLINE"}
        </span>
      </div>
    </header>
  );
}
