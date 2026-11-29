import { cn } from "@/lib/cn";
import {
  ATTACKER_STAGES,
  type AttackerProgression,
} from "@/features/arena/hooks/useAttackerProgression";

/** Compact attacker progression strip with a moving robotic marker. */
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

  return (
    <div
      className="shrink-0 border-b border-soc-border-soft bg-soc-bg/40 px-4 py-2"
      aria-label={`Attacker progression: ${progression.percentage}% — ${progression.stageLabel}`}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="font-mono text-[9px] font-bold uppercase tracking-[0.16em] text-soc-dim">
          Attacker progression
          <span className="ml-1.5 text-soc-cyan">{progression.stageLabel}</span>
        </span>
        <span className="font-mono text-[10px] font-bold tabular-nums text-soc-text">
          {progression.percentage}%
        </span>
      </div>

      <div className="relative mt-2.5 h-6">
        <div className="absolute inset-x-1 top-1/2 h-2 -translate-y-1/2 overflow-hidden rounded-full bg-soc-border-soft">
          <div
            className="h-full rounded-full bg-[linear-gradient(90deg,#10b981_0%,#f59e0b_55%,#ef4444_100%)] transition-[width] duration-700 ease-out"
            style={{ width: `${position}%` }}
          />
          {[25, 50, 75].map((mark) => (
            <span
              key={mark}
              className="pointer-events-none absolute top-0 h-full w-px bg-soc-bg/70"
              style={{ left: `${mark}%` }}
            />
          ))}
        </div>

        <div
          className="pointer-events-none absolute top-1/2 z-10 -translate-x-1/2 -translate-y-1/2 transition-[left] duration-700 ease-out"
          style={{ left: `${position}%` }}
        >
          <div
            className={cn(
              "relative grid h-7 w-7 place-items-center rounded-full border border-soc-cyan/80 bg-[#0b1220] shadow-[0_0_12px_rgba(34,211,238,0.5)] ring-1 ring-soc-bg",
              isRunning && "animate-[pulse_2.4s_ease-in-out_infinite]",
            )}
            title="Attacker bot"
          >
            <span className="select-none text-[14px] leading-none drop-shadow-[0_0_6px_rgba(34,211,238,0.85)]">
              🤖
            </span>
          </div>
        </div>
      </div>

      <div className="mt-2 grid grid-cols-4 gap-1">
        {ATTACKER_STAGES.map((stage, index) => (
          <span
            key={stage}
            className={cn(
              "truncate text-center font-mono text-[8px] uppercase tracking-[0.05em]",
              index === progression.stageIndex
                ? "font-bold text-soc-cyan"
                : index < progression.stageIndex
                  ? "text-soc-muted"
                  : "text-soc-dim",
            )}
          >
            {stage}
          </span>
        ))}
      </div>
    </div>
  );
}
