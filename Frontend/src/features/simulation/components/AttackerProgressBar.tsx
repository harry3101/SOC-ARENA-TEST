import { cn } from "@/lib/cn";
import { formatPercent } from "@/lib/format";

interface AttackerStage {
  label: string;
  emoji: string;
  start: number;
  end: number;
  blurb: string;
}

const STAGES: AttackerStage[] = [
  {
    label: "Recon",
    emoji: "🕵️‍♂️",
    start: 0,
    end: 25,
    blurb: "Mapping the perimeter",
  },
  {
    label: "Exploit",
    emoji: "⚡",
    start: 25,
    end: 55,
    blurb: "Weaponizing access",
  },
  {
    label: "Breach",
    emoji: "💥",
    start: 55,
    end: 85,
    blurb: "Perimeter compromised",
  },
  {
    label: "Domination",
    emoji: "🏴‍☠️",
    start: 85,
    end: 100,
    blurb: "Full attacker control",
  },
];

export function AttackerProgressBar({
  value,
  label = "Attacker progress",
  className,
  minimal = false,
}: {
  value: number;
  label?: string;
  className?: string;
  minimal?: boolean;
}) {
  const bounded = Math.max(0, Math.min(100, value));
  const currentIndex = STAGES.reduce(
    (activeIndex, stage, index) =>
      bounded >= stage.start ? index : activeIndex,
    0,
  );
  const current = STAGES[currentIndex];

  if (minimal) {
    return (
      <div
        className={cn(
          "h-2.5 w-full overflow-hidden rounded-full bg-arena-border-soft",
          className,
        )}
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(bounded)}
        aria-valuetext={`${label}: ${formatPercent(bounded)} · ${current.label}`}
      >
        <div
          className="h-full rounded-full bg-gradient-to-r from-arena-accent via-arena-amber to-arena-red transition-[width] duration-700 ease-out"
          style={{ width: `${bounded}%` }}
        />
      </div>
    );
  }

  return (
    <div
      className={cn("space-y-3", className)}
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(bounded)}
      aria-valuetext={`${label}: ${formatPercent(bounded)} · ${current.label}`}
    >
      <div className="flex items-end justify-between gap-3">
        <div className="min-w-0">
          <p className="text-[10px] font-semibold uppercase tracking-[0.18em] text-arena-dim">
            {label}
          </p>
          <p className="mt-0.5 flex flex-wrap items-center gap-1.5 text-sm font-semibold text-arena-text">
            <span
              className="attacker-emoji-active text-base"
              aria-hidden="true"
            >
              {current.emoji}
            </span>
            {current.label}
            <span className="text-[11px] font-normal text-arena-dim">
              · {current.blurb}
            </span>
          </p>
        </div>
        <span className="shrink-0 rounded-lg border border-arena-accent/25 bg-arena-accent/10 px-2.5 py-1 font-mono text-xs font-semibold text-arena-accent">
          {formatPercent(bounded)}
        </span>
      </div>

      <div className="grid grid-cols-4 gap-1.5">
        {STAGES.map((stage, index) => {
          const segmentValue = Math.max(
            0,
            Math.min(
              100,
              ((bounded - stage.start) / (stage.end - stage.start)) * 100,
            ),
          );
          const isCurrent = index === currentIndex;
          const isComplete = bounded >= stage.end;

          return (
            <div key={stage.label} className="space-y-1.5">
              <div className="flex items-center justify-between gap-1">
                <span
                  className={cn(
                    "flex min-w-0 items-center gap-1 text-[10px] font-medium",
                    isCurrent
                      ? "text-arena-text"
                      : isComplete
                        ? "text-arena-green"
                        : "text-arena-dim",
                  )}
                >
                  <span
                    className={cn("text-xs", isCurrent && "attacker-emoji-active")}
                    aria-hidden="true"
                  >
                    {stage.emoji}
                  </span>
                  <span className="truncate">{stage.label}</span>
                </span>
                {isComplete ? (
                  <span className="text-[9px] text-arena-green" aria-hidden="true">
                    ✓
                  </span>
                ) : null}
              </div>
              <div className="h-1.5 overflow-hidden rounded-full bg-arena-border-soft">
                <div
                  className={cn(
                    "h-full rounded-full transition-[width] duration-700 ease-out",
                    index === STAGES.length - 1
                      ? "bg-arena-red"
                      : isCurrent || isComplete
                        ? "bg-arena-accent"
                        : "bg-arena-accent/45",
                  )}
                  style={{ width: `${segmentValue}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>

      <div className="flex items-center justify-between gap-2 text-[10px] text-arena-dim">
        <span>Initial access</span>
        <span className="flex items-center gap-1.5">
          <span className="h-1.5 w-1.5 rounded-full bg-arena-accent shadow-[0_0_8px_1px_rgba(45,212,191,0.55)]" />
          Backend phase clock
        </span>
        <span>Full control</span>
      </div>
    </div>
  );
}
