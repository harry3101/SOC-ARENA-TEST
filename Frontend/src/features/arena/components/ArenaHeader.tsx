import type { CSSProperties } from "react";
import { Clock3, Menu, ShieldCheck, Trophy } from "lucide-react";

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
  onOpenMenu,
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
  onOpenMenu: () => void;
  onOpenTop10: () => void;
}) {
  const rankLabel = rank != null ? `#${String(rank).padStart(2, "0")}` : "—";
  const isRunning = phaseStatus === "RUNNING";

  const watchStyle = {
    "--watch-color": urgent
      ? "#ef4444"
      : isRunning
        ? "#22d3ee"
        : "#f59e0b",
    "--watch-speed": urgent ? "1.35s" : "3.2s",
  } as CSSProperties;

  return (
    <div className="shrink-0 px-3 pt-2.5">
      <header className="relative flex h-14 items-center justify-between gap-3 rounded-2xl border border-white/12 bg-soc-panel/80 px-4 shadow-[0_12px_36px_-12px_rgba(0,0,0,0.75)] backdrop-blur-xl">
        {/* Subtle top light reflection */}
        <span
          className="pointer-events-none absolute inset-x-10 top-0 h-px bg-gradient-to-r from-transparent via-soc-cyan/50 to-transparent"
          aria-hidden="true"
        />

        {/* Left: Hamburger + Brand + Phase Pill + Animated Watch */}
        <div className="flex min-w-0 items-center gap-3">
          <button
            type="button"
            onClick={onOpenMenu}
            aria-label="Open mission phases menu"
            className="grid h-9 w-9 shrink-0 place-items-center rounded-xl border border-white/10 bg-soc-bg/80 text-soc-muted transition-colors hover:border-soc-cyan/45 hover:bg-soc-cyan/10 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40"
          >
            <Menu className="h-4 w-4" />
          </button>

          <div className="flex shrink-0 items-center gap-2.5">
            <span className="grid h-8 w-8 place-items-center rounded-xl border border-soc-cyan/40 bg-soc-cyan/15 text-soc-cyan shadow-[0_0_16px_-4px_rgba(34,211,238,0.55)]">
              <ShieldCheck className="h-4 w-4" />
            </span>
            <div className="leading-tight">
              <div className="flex items-center gap-2">
                <p className="font-mono text-sm font-bold tracking-[0.16em] text-white">
                  SOC ARENA
                </p>
                <span className="hidden rounded-full border border-soc-cyan/35 bg-soc-cyan/10 px-2 py-0.5 font-mono text-[9px] font-bold uppercase tracking-[0.12em] text-soc-cyan sm:inline-flex">
                  PHASE {String(phaseNumber).padStart(2, "0")}/
                  {String(totalPhases).padStart(2, "0")}
                </span>
              </div>
              <p className="mt-0.5 hidden truncate font-mono text-[9px] uppercase tracking-[0.16em] text-soc-dim sm:block">
                {phaseName}
              </p>
            </div>
          </div>

          <span className="hidden h-6 w-px bg-white/10 md:block" />

          {/* Animated Tactical Watch + Status Pill */}
          <div className="flex shrink-0 items-center gap-2">
            <div
              style={watchStyle}
              className={cn(
                "watch-ring shrink-0 shadow-[0_0_20px_-6px_rgba(34,211,238,0.45)] transition-shadow",
                !isRunning && !urgent && "watch-ring--paused shadow-none",
                urgent && "shadow-[0_0_24px_-4px_rgba(239,68,68,0.65)]",
              )}
              aria-label={urgent ? "Urgent: phase ending soon" : "Phase countdown"}
            >
              <div
                className={cn(
                  "relative flex items-center gap-2 rounded-[7px] px-3 py-1.5 backdrop-blur-md",
                  urgent ? "bg-[#1a0a10]/95" : "bg-[#060d19]/95",
                )}
              >
                <span className="relative flex h-4 w-4 items-center justify-center">
                  {isRunning || urgent ? (
                    <span
                      className={cn(
                        "absolute inline-flex h-full w-full animate-ping rounded-full opacity-35",
                        urgent ? "bg-soc-red" : "bg-soc-cyan",
                      )}
                    />
                  ) : null}
                  <Clock3
                    className={cn(
                      "relative h-3.5 w-3.5",
                      urgent
                        ? "text-soc-red"
                        : isRunning
                          ? "text-soc-cyan"
                          : "text-soc-amber",
                    )}
                  />
                </span>

                <span
                  className={cn(
                    "font-mono text-sm font-bold tabular-nums tracking-[0.12em]",
                    urgent
                      ? "urgent-countdown text-soc-red"
                      : isRunning
                        ? "text-white drop-shadow-[0_0_8px_rgba(34,211,238,0.45)]"
                        : "text-soc-text",
                  )}
                >
                  {formatDuration(remainingSeconds)}
                </span>
              </div>
            </div>

            <span className="hidden items-center gap-1.5 rounded-full border border-white/10 bg-soc-bg/70 px-2.5 py-1 font-mono text-[9px] font-bold uppercase tracking-[0.14em] text-soc-muted lg:inline-flex">
              <span
                className={cn(
                  "h-1.5 w-1.5 rounded-full",
                  phaseDotClass(phaseStatus),
                )}
              />
              {phaseStatus}
              <span className="text-white/20">•</span>
              {phaseCode}
            </span>
          </div>
        </div>

        {/* Center-Right: Organizer & Partner Logos */}
        <div className="relative hidden shrink-0 items-center gap-3 overflow-hidden rounded-xl border border-white/10 bg-soc-bg/70 px-3 py-1.5 shadow-[0_4px_20px_-6px_rgba(0,0,0,0.7)] backdrop-blur-md xl:flex">
          <span
            className="pointer-events-none absolute inset-x-4 top-0 h-px bg-gradient-to-r from-transparent via-soc-cyan/50 to-transparent"
            aria-hidden="true"
          />

          <div className="flex items-center gap-2">
            <span className="font-mono text-[9px] font-semibold uppercase tracking-[0.16em] text-soc-dim">
              Hosted by
            </span>
            <div className="flex h-7 items-center justify-center rounded-md bg-white/95 px-2 py-1 shadow-[0_0_14px_-4px_rgba(34,211,238,0.4)] ring-1 ring-white/25 transition-all duration-200 hover:scale-[1.04] hover:shadow-[0_0_18px_-2px_rgba(34,211,238,0.65)]">
              <img
                src="/organizer-logo.png"
                alt="Organizer logo"
                className="h-5 w-auto max-w-[84px] object-contain"
              />
            </div>
          </div>

          <span className="h-4 w-px bg-white/15" />

          <div className="flex items-center gap-2">
            <span className="font-mono text-[9px] font-semibold uppercase tracking-[0.16em] text-soc-dim">
              Partner
            </span>
            <div className="flex h-7 items-center justify-center rounded-md bg-white/95 px-2 py-1 shadow-[0_0_14px_-4px_rgba(34,211,238,0.4)] ring-1 ring-white/25 transition-all duration-200 hover:scale-[1.04] hover:shadow-[0_0_18px_-2px_rgba(34,211,238,0.65)]">
              <img
                src="/partner-logo.png"
                alt="Partner logo"
                className="h-5 w-auto max-w-[92px] object-contain"
              />
            </div>
          </div>
        </div>

        {/* Right: User Stats + Leaderboard + Live Status */}
        <div className="flex shrink-0 items-center gap-2">
          <div
            className="flex items-center gap-2 rounded-full border border-white/10 bg-soc-bg/80 px-3 py-1.5"
            title={teamName || handle}
          >
            <span className="max-w-[7rem] truncate font-mono text-[11px] font-semibold text-soc-text">
              {handle}
            </span>
            <span className="text-white/15">|</span>
            <span className="font-mono text-[11px] font-semibold text-soc-cyan">
              {rankLabel}
            </span>
            <span className="text-white/15">|</span>
            <span className="whitespace-nowrap font-mono text-[11px] font-semibold text-soc-emerald">
              {formatNumber(points)} PTS
            </span>
          </div>

          <button
            type="button"
            onClick={onOpenTop10}
            className="inline-flex h-8 items-center gap-1.5 rounded-full border border-white/12 bg-soc-panel-2/90 px-3 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-soc-muted transition-all hover:border-soc-amber/50 hover:bg-soc-amber/10 hover:text-soc-amber focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40"
            aria-label="Open leaderboard standings"
          >
            <Trophy className="h-3.5 w-3.5" />
            Leaderboard
          </button>

          <span
            role="status"
            aria-live="polite"
            aria-label={online ? "Live connection" : "Offline"}
            className={cn(
              "inline-flex h-8 items-center gap-2 rounded-full border px-3 font-mono text-[10px] font-bold uppercase tracking-[0.12em]",
              online
                ? "border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald shadow-[0_0_14px_-5px_rgba(16,185,129,0.6)]"
                : "border-soc-red/35 bg-soc-red/10 text-soc-red",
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
    </div>
  );
}
