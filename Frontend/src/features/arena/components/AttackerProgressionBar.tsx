import { cn } from "@/lib/cn";
import {
  ATTACKER_STAGES,
  type AttackerProgression,
} from "@/features/arena/hooks/useAttackerProgression";

function getThreatTone(position: number) {
  if (position >= 75) {
    return {
      label: "CRITICAL",
      ring: "border-soc-red/90 shadow-[0_0_18px_rgba(239,68,68,0.75)]",
      ping: "bg-soc-red",
      badge: "border-soc-red/40 bg-soc-red/15 text-soc-red",
      stageText: "text-soc-red",
      glow: "shadow-[0_0_16px_rgba(239,68,68,0.65)]",
    };
  }
  if (position >= 45) {
    return {
      label: "ELEVATED",
      ring: "border-soc-amber/90 shadow-[0_0_16px_rgba(245,158,11,0.65)]",
      ping: "bg-soc-amber",
      badge: "border-soc-amber/40 bg-soc-amber/15 text-soc-amber",
      stageText: "text-soc-amber",
      glow: "shadow-[0_0_14px_rgba(245,158,11,0.55)]",
    };
  }
  return {
    label: "ACTIVE",
    ring: "border-soc-cyan/90 shadow-[0_0_16px_rgba(34,211,238,0.65)]",
    ping: "bg-soc-cyan",
    badge: "border-soc-cyan/35 bg-soc-cyan/10 text-soc-cyan",
    stageText: "text-soc-cyan",
    glow: "shadow-[0_0_14px_rgba(34,211,238,0.55)]",
  };
}

/** Compact attacker progression strip with an animated threat track and moving marker. */
export function AttackerProgressionBar({
  progression,
}: {
  progression: AttackerProgression;
}) {
  const position = Math.max(
    0,
    Math.min(100, progression.avatarPosition ?? progression.percentage),
  );
  const isRunning =
    progression.status === "running" || progression.percentage > 0;
  const tone = getThreatTone(position);

  return (
    <div
      className="relative shrink-0 border-b border-soc-border-soft bg-soc-bg/45 px-4 py-2.5"
      aria-label={`Attacker progression: ${progression.percentage}% — ${progression.stageLabel}`}
    >
      {/* Top Row: Stage + Live Threat Pill + Percentage */}
      <div className="flex items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2">
          <span className="font-mono text-[9px] font-bold uppercase tracking-[0.16em] text-soc-dim">
            Attacker progression
          </span>
          <span
            className={cn(
              "truncate font-mono text-[9px] font-bold uppercase tracking-[0.14em]",
              tone.stageText,
            )}
          >
            {progression.stageLabel}
          </span>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          {isRunning ? (
            <span
              className={cn(
                "inline-flex items-center gap-1 rounded border px-1.5 py-0.5 font-mono text-[8px] font-bold uppercase tracking-[0.14em]",
                tone.badge,
              )}
            >
              <span
                className={cn("h-1.5 w-1.5 animate-pulse rounded-full", tone.ping)}
              />
              {tone.label}
            </span>
          ) : null}
          <span className="font-mono text-[10px] font-bold tabular-nums text-white">
            {progression.percentage}%
          </span>
        </div>
      </div>

      {/* Laser Threat Track */}
      <div className="relative mt-3 h-7">
        {/* Track Base */}
        <div className="absolute inset-x-1 top-1/2 h-2.5 -translate-y-1/2 overflow-hidden rounded-full border border-white/10 bg-[#050b16] shadow-inner">
          {/* Flowing Energy Beam */}
          <div
            className={cn(
              "threat-beam relative h-full rounded-full bg-[linear-gradient(90deg,#10b981_0%,#22d3ee_30%,#f59e0b_65%,#ef4444_100%)] transition-[width] duration-700 ease-out",
              tone.glow,
            )}
            style={{ width: `${position}%` }}
          >
            {/* Bright leading spark */}
            {position > 2 ? (
              <span className="absolute right-0 top-0 h-full w-3 bg-gradient-to-r from-transparent to-white/80 blur-[1px]" />
            ) : null}
          </div>
        </div>

        {/* Stage Checkpoint Nodes */}
        {[25, 50, 75].map((mark) => {
          const passed = position >= mark;
          return (
            <span
              key={mark}
              aria-hidden="true"
              className={cn(
                "pointer-events-none absolute top-1/2 z-[5] h-2.5 w-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full border transition-all duration-300",
                passed
                  ? "border-white/80 bg-soc-cyan shadow-[0_0_8px_rgba(34,211,238,0.85)]"
                  : "border-white/20 bg-[#0a1324]",
              )}
              style={{ left: `${mark}%` }}
            />
          );
        })}

        {/* Moving Attacker Marker with Radar Ping */}
        <div
          className="pointer-events-none absolute top-1/2 z-10 -translate-x-1/2 -translate-y-1/2 transition-[left] duration-700 ease-out"
          style={{ left: `${position}%` }}
        >
          <div className="relative flex h-8 w-8 items-center justify-center">
            {isRunning ? (
              <span
                className={cn(
                  "absolute inset-0 animate-ping rounded-full opacity-35",
                  tone.ping,
                )}
              />
            ) : null}
            <div
              className={cn(
                "relative grid h-7 w-7 place-items-center rounded-full border bg-[#08101e] ring-2 ring-[#050a14] transition-all duration-300",
                tone.ring,
              )}
              title={`Attacker bot — ${progression.stageLabel}`}
            >
              <span className="attacker-emoji-active select-none text-[14px] leading-none">
                🤖
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Stage Labels */}
      <div className="mt-2 grid grid-cols-4 gap-1">
        {ATTACKER_STAGES.map((stage, index) => {
          const isCurrent = index === progression.stageIndex;
          const isPassed = index < progression.stageIndex;
          return (
            <span
              key={stage}
              className={cn(
                "truncate text-center font-mono text-[8px] uppercase tracking-[0.06em] transition-colors",
                isCurrent
                  ? cn("font-bold", tone.stageText)
                  : isPassed
                    ? "text-soc-text/80"
                    : "text-soc-dim",
              )}
            >
              {stage}
            </span>
          );
        })}
      </div>
    </div>
  );
}
