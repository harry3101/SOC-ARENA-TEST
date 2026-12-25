import { useEffect, useRef, useState } from "react";
import { Flame, Sparkles, TrendingDown, TrendingUp, X } from "lucide-react";

import { cn } from "@/lib/cn";

type RankDirection = "up" | "down";

interface RankToastState {
  id: number;
  direction: RankDirection;
  from: number;
  to: number;
  delta: number;
  quote: string;
}

const RANK_UP_QUOTES = [
  "Sharp instincts—you're climbing the SOC leaderboard!",
  "Clean containment. Keep that momentum locked in.",
  "Moving up! You're outpacing the rest of the arena.",
  "Elite triage—keep verifying flags and take #01.",
];

const RANK_DOWN_QUOTES = [
  "Another analyst just surged ahead—time to reclaim your spot.",
  "Stay locked in. One verified flag puts you right back on top.",
  "Temporary dip. Follow the telemetry and take the lead back.",
  "Pressure makes great analysts—pivot the logs and strike back.",
];

const TOAST_DURATION_MS = 5_500;

export function RankChangeToast({
  rank,
  resetKey,
}: {
  rank: number | null;
  resetKey?: string;
}) {
  const prevRankRef = useRef<number | null>(null);
  const upCursorRef = useRef(0);
  const downCursorRef = useRef(0);
  const timerRef = useRef<number | null>(null);
  const [toast, setToast] = useState<RankToastState | null>(null);

  useEffect(() => {
    prevRankRef.current = null;
    setToast(null);
    if (timerRef.current !== null) {
      window.clearTimeout(timerRef.current);
      timerRef.current = null;
    }
  }, [resetKey]);

  useEffect(() => {
    if (rank === null) return;

    const prev = prevRankRef.current;
    prevRankRef.current = rank;

    // Skip initial load or unchanged rank
    if (prev === null || prev === rank) return;

    const direction: RankDirection = rank < prev ? "up" : "down";
    const delta = Math.abs(prev - rank);
    const quote =
      direction === "up"
        ? RANK_UP_QUOTES[upCursorRef.current++ % RANK_UP_QUOTES.length]
        : RANK_DOWN_QUOTES[downCursorRef.current++ % RANK_DOWN_QUOTES.length];

    setToast({
      id: Date.now(),
      direction,
      from: prev,
      to: rank,
      delta,
      quote,
    });

    if (timerRef.current !== null) {
      window.clearTimeout(timerRef.current);
    }
    timerRef.current = window.setTimeout(() => {
      setToast(null);
      timerRef.current = null;
    }, TOAST_DURATION_MS);
  }, [rank]);

  useEffect(() => {
    return () => {
      if (timerRef.current !== null) {
        window.clearTimeout(timerRef.current);
      }
    };
  }, []);

  if (!toast) return null;

  const isUp = toast.direction === "up";
  const fromLabel = `#${String(toast.from).padStart(2, "0")}`;
  const toLabel = `#${String(toast.to).padStart(2, "0")}`;

  return (
    <div
      key={toast.id}
      role="status"
      aria-live="polite"
      className="rank-toast pointer-events-none fixed bottom-5 right-5 z-[65] max-w-sm"
    >
      <div
        className={cn(
          "pointer-events-auto relative overflow-hidden rounded-2xl border bg-[#050b16]/95 p-4 shadow-[0_20px_60px_rgba(0,0,0,0.85)] backdrop-blur-xl",
          isUp
            ? "border-soc-emerald/50 shadow-[0_0_32px_-10px_rgba(16,185,129,0.55)]"
            : "border-soc-amber/50 shadow-[0_0_32px_-10px_rgba(245,158,11,0.45)]",
        )}
      >
        <div className="flex items-start gap-3">
          {/* Animated Icon Badge */}
          <div
            className={cn(
              "grid h-10 w-10 shrink-0 place-items-center rounded-xl border",
              isUp
                ? "border-soc-emerald/45 bg-soc-emerald/15 text-soc-emerald"
                : "border-soc-amber/45 bg-soc-amber/15 text-soc-amber",
            )}
          >
            {isUp ? (
              <TrendingUp className="h-5 w-5 animate-bounce" />
            ) : (
              <TrendingDown className="h-5 w-5" />
            )}
          </div>

          <div className="min-w-0 flex-1">
            <div className="flex items-center justify-between gap-2">
              <span
                className={cn(
                  "inline-flex items-center gap-1 font-mono text-[10px] font-bold uppercase tracking-[0.14em]",
                  isUp ? "text-soc-emerald" : "text-soc-amber",
                )}
              >
                {isUp ? (
                  <Sparkles className="h-3 w-3" />
                ) : (
                  <Flame className="h-3 w-3" />
                )}
                {isUp
                  ? `Rank Up · +${toast.delta}`
                  : `Rank Shift · -${toast.delta}`}
              </span>

              <button
                type="button"
                onClick={() => setToast(null)}
                aria-label="Dismiss rank notification"
                className="rounded-full p-1 text-soc-dim transition-colors hover:bg-white/10 hover:text-white"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>

            {/* Rank Transition Pill */}
            <div className="mt-1 flex items-center gap-2 font-mono text-xs font-bold">
              <span className="text-soc-dim">{fromLabel}</span>
              <span className={isUp ? "text-soc-emerald" : "text-soc-amber"}>
                →
              </span>
              <span
                className={cn(
                  "rounded-full border px-2 py-0.5 text-[11px] tabular-nums",
                  isUp
                    ? "border-soc-emerald/40 bg-soc-emerald/15 text-soc-emerald"
                    : "border-soc-amber/40 bg-soc-amber/15 text-soc-amber",
                )}
              >
                {toLabel}
              </span>
            </div>

            <p className="mt-1.5 text-xs leading-5 text-soc-muted">
              “{toast.quote}”
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
