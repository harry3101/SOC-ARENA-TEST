import { useEffect, type MouseEvent } from "react";
import { Award, Medal, Trophy, X } from "lucide-react";

import { cn } from "@/lib/cn";
import { formatNumber } from "@/lib/format";
import type { LeaderboardEntry } from "@/types/api";

function RankBadge({ rank }: { rank: number }) {
  const formatted = `#${String(rank).padStart(2, "0")}`;

  if (rank === 1) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-soc-amber/50 bg-soc-amber/15 px-2.5 py-0.5 font-mono text-[10px] font-bold tabular-nums text-soc-amber shadow-[0_0_12px_-4px_rgba(245,158,11,0.75)]">
        <Trophy className="h-3 w-3" />
        {formatted}
      </span>
    );
  }
  if (rank === 2) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-slate-300/40 bg-slate-300/10 px-2.5 py-0.5 font-mono text-[10px] font-bold tabular-nums text-slate-200">
        <Medal className="h-3 w-3" />
        {formatted}
      </span>
    );
  }
  if (rank === 3) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-orange-400/45 bg-orange-500/15 px-2.5 py-0.5 font-mono text-[10px] font-bold tabular-nums text-orange-300">
        <Award className="h-3 w-3" />
        {formatted}
      </span>
    );
  }

  return (
    <span className="inline-flex rounded-full border border-soc-border bg-soc-bg/70 px-2.5 py-0.5 font-mono text-[10px] font-semibold tabular-nums text-soc-dim">
      {formatted}
    </span>
  );
}

export function Top10Modal({
  open,
  onClose,
  entries,
  participantId,
}: {
  open: boolean;
  onClose: () => void;
  entries: LeaderboardEntry[];
  participantId: string;
}) {
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose, open]);

  if (!open) return null;

  const ranked = [...entries]
    .filter((entry) => (entry.status ?? "").toLowerCase() !== "terminated")
    .sort((left, right) => left.rank - right.rank);
  const top10 = ranked.slice(0, 10);
  const currentIndex = ranked.findIndex(
    (entry) =>
      entry.participantId === participantId || entry.isCurrentParticipant,
  );
  const current = currentIndex >= 0 ? ranked[currentIndex] : null;
  const currentOutsideTop10 = currentIndex >= 10;

  function handleBackdrop(event: MouseEvent<HTMLDivElement>) {
    if (event.target === event.currentTarget) onClose();
  }

  return (
    <div
      className="fixed inset-0 z-[70] grid place-items-center bg-black/75 p-4 backdrop-blur-md"
      onClick={handleBackdrop}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Arena top 10 standings"
        className="w-full max-w-lg overflow-hidden rounded-2xl border border-white/15 bg-[#050b16]/95 shadow-[0_24px_80px_rgba(0,0,0,0.9)] backdrop-blur-xl"
      >
        {/* Header */}
        <div className="flex items-center justify-between border-b border-soc-border bg-soc-bg/60 px-5 py-3.5">
          <div className="flex items-center gap-2.5">
            <span className="grid h-8 w-8 place-items-center rounded-xl border border-soc-amber/35 bg-soc-amber/10 text-soc-amber shadow-[0_0_16px_-6px_rgba(245,158,11,0.75)]">
              <Trophy className="h-4 w-4" />
            </span>
            <div>
              <h2 className="font-mono text-xs font-bold uppercase tracking-[0.16em] text-white">
                Arena top 10 standings
              </h2>
              <p className="font-mono text-[9px] uppercase tracking-[0.12em] text-soc-dim">
                Live tactical leaderboard
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="grid h-8 w-8 place-items-center rounded-full border border-white/10 bg-soc-bg/70 text-soc-muted transition-colors hover:border-soc-cyan/40 hover:bg-soc-cyan/10 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40"
            aria-label="Close standings"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Standings Table */}
        <div className="max-h-[65vh] overflow-y-auto p-4">
          {top10.length === 0 ? (
            <p className="py-10 text-center font-mono text-xs uppercase tracking-[0.12em] text-soc-dim">
              No ranked participants yet.
            </p>
          ) : (
            <table className="w-full border-separate border-spacing-y-1 text-left font-mono text-xs">
              <thead className="text-[9px] uppercase tracking-[0.14em] text-soc-dim">
                <tr>
                  <th className="pb-1.5 pl-3 font-semibold">Rank</th>
                  <th className="pb-1.5 font-semibold">Analyst / Team</th>
                  <th className="pb-1.5 pr-3 text-right font-semibold">Score</th>
                </tr>
              </thead>
              <tbody>
                {top10.map((entry) => {
                  const isCurrent =
                    entry.participantId === participantId ||
                    entry.isCurrentParticipant;
                  return (
                    <tr
                      key={entry.participantId}
                      className={cn(
                        "transition-colors",
                        isCurrent
                          ? "bg-soc-cyan/[0.12] text-soc-cyan"
                          : "bg-soc-bg/45 text-soc-muted hover:bg-white/[0.04]",
                      )}
                    >
                      <td className="whitespace-nowrap rounded-l-xl py-2.5 pl-3">
                        <RankBadge rank={entry.rank} />
                      </td>
                      <td className="max-w-[16rem] py-2.5">
                        <span className="flex items-center gap-1.5 truncate text-soc-text">
                          <span className="truncate font-semibold">
                            {entry.displayName || entry.participantId}
                          </span>
                          {isCurrent ? (
                            <span className="shrink-0 rounded-full border border-soc-cyan/45 bg-soc-cyan/15 px-2 py-0.5 text-[8px] font-bold uppercase tracking-[0.1em] text-soc-cyan">
                              YOU
                            </span>
                          ) : null}
                        </span>
                        <span className="block truncate text-[10px] text-soc-dim">
                          {entry.participantId}
                        </span>
                      </td>
                      <td className="whitespace-nowrap rounded-r-xl py-2.5 pr-3 text-right">
                        <span className="inline-flex rounded-full border border-soc-emerald/30 bg-soc-emerald/10 px-2.5 py-0.5 text-[10px] font-bold tabular-nums text-soc-emerald">
                          {formatNumber(entry.score)} PTS
                        </span>
                      </td>
                    </tr>
                  );
                })}

                {current && currentOutsideTop10 ? (
                  <>
                    <tr>
                      <td
                        colSpan={3}
                        className="py-2 text-center text-[9px] uppercase tracking-[0.18em] text-soc-dim"
                      >
                        ••• outside top 10 •••
                      </td>
                    </tr>
                    <tr className="bg-soc-cyan/[0.12] text-soc-cyan">
                      <td className="whitespace-nowrap rounded-l-xl border-y border-l border-soc-cyan/35 py-2.5 pl-3">
                        <RankBadge rank={current.rank} />
                      </td>
                      <td className="max-w-[16rem] border-y border-soc-cyan/35 py-2.5">
                        <span className="flex items-center gap-1.5 truncate text-soc-text">
                          <span className="truncate font-semibold">
                            {current.displayName || current.participantId}
                          </span>
                          <span className="shrink-0 rounded-full border border-soc-cyan/45 bg-soc-cyan/15 px-2 py-0.5 text-[8px] font-bold uppercase tracking-[0.1em] text-soc-cyan">
                            YOU
                          </span>
                        </span>
                        <span className="block truncate text-[10px] text-soc-dim">
                          {current.participantId}
                        </span>
                      </td>
                      <td className="whitespace-nowrap rounded-r-xl border-y border-r border-soc-cyan/35 py-2.5 pr-3 text-right">
                        <span className="inline-flex rounded-full border border-soc-emerald/35 bg-soc-emerald/15 px-2.5 py-0.5 text-[10px] font-bold tabular-nums text-soc-emerald">
                          {formatNumber(current.score)} PTS
                        </span>
                      </td>
                    </tr>
                  </>
                ) : null}
              </tbody>
            </table>
          )}
        </div>

        {/* Footer */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-soc-border bg-soc-bg/65 px-5 py-2.5 font-mono text-[10px] uppercase tracking-[0.12em] text-soc-dim">
          <span>Top 10 ranks displayed</span>
          <span className="rounded-full border border-soc-cyan/30 bg-soc-cyan/10 px-2.5 py-0.5 font-bold tabular-nums text-soc-cyan">
            {current
              ? `Your rank: #${String(current.rank).padStart(2, "0")} · ${formatNumber(current.score)} PTS`
              : "Your rank: unranked"}
          </span>
        </div>
      </div>
    </div>
  );
}
