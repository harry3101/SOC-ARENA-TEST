import { useEffect, type MouseEvent } from "react";
import { Trophy, X } from "lucide-react";

import { cn } from "@/lib/cn";
import { formatNumber } from "@/lib/format";
import type { LeaderboardEntry } from "@/types/api";

function rankLabel(rank: number): string {
  if (rank === 1) return "🥇 #01";
  if (rank === 2) return "🥈 #02";
  if (rank === 3) return "🥉 #03";
  return `#${String(rank).padStart(2, "0")}`;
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
      className="fixed inset-0 z-[70] grid place-items-center bg-black/75 p-4 backdrop-blur-sm"
      onClick={handleBackdrop}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Arena top 10 standings"
        className="w-full max-w-lg overflow-hidden rounded-xl border border-soc-border bg-soc-panel shadow-2xl"
      >
        <div className="flex items-center justify-between border-b border-soc-border bg-soc-bg/70 px-5 py-3.5">
          <div className="flex items-center gap-2">
            <Trophy className="h-4 w-4 text-soc-amber" />
            <h2 className="font-mono text-sm font-bold uppercase tracking-[0.12em] text-white">
              Arena top 10 standings
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="grid h-8 w-8 place-items-center rounded-lg text-soc-muted transition-colors hover:bg-white/5 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40"
            aria-label="Close standings"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="max-h-[65vh] overflow-y-auto p-4">
          {top10.length === 0 ? (
            <p className="py-8 text-center font-mono text-xs text-soc-dim">
              No ranked participants yet.
            </p>
          ) : (
            <table className="w-full text-left font-mono text-xs">
              <thead className="border-b border-soc-border text-[10px] uppercase tracking-[0.14em] text-soc-dim">
                <tr>
                  <th className="pb-2 pl-2 font-medium">Rank</th>
                  <th className="pb-2 font-medium">Analyst / Team</th>
                  <th className="pb-2 pr-2 text-right font-medium">Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-soc-border/60">
                {top10.map((entry) => {
                  const isCurrent =
                    entry.participantId === participantId ||
                    entry.isCurrentParticipant;
                  return (
                    <tr
                      key={entry.participantId}
                      className={cn(
                        "text-soc-muted",
                        isCurrent && "bg-soc-cyan/10 font-semibold text-soc-cyan",
                      )}
                    >
                      <td className="whitespace-nowrap py-2.5 pl-2">
                        {rankLabel(entry.rank)}
                      </td>
                      <td className="max-w-[16rem] py-2.5">
                        <span className="block truncate text-soc-text">
                          {entry.displayName || entry.participantId}
                          {isCurrent ? (
                            <span className="ml-1.5 rounded border border-soc-cyan/40 bg-soc-cyan/15 px-1.5 py-0.5 text-[9px] text-soc-cyan">
                              YOU
                            </span>
                          ) : null}
                        </span>
                        <span className="block truncate text-[10px] text-soc-dim">
                          {entry.participantId}
                        </span>
                      </td>
                      <td className="whitespace-nowrap py-2.5 pr-2 text-right font-semibold text-soc-emerald">
                        {formatNumber(entry.score)} PTS
                      </td>
                    </tr>
                  );
                })}

                {current && currentOutsideTop10 ? (
                  <>
                    <tr>
                      <td
                        colSpan={3}
                        className="py-2 text-center text-[10px] uppercase tracking-[0.18em] text-soc-dim"
                      >
                        ••• outside top 10 •••
                      </td>
                    </tr>
                    <tr className="border-t border-soc-cyan/40 bg-soc-cyan/10 font-semibold text-soc-cyan">
                      <td className="whitespace-nowrap py-2.5 pl-2">
                        #{String(current.rank).padStart(2, "0")}
                      </td>
                      <td className="max-w-[16rem] py-2.5">
                        <span className="block truncate text-soc-text">
                          {current.displayName || current.participantId}
                          <span className="ml-1.5 rounded border border-soc-cyan/40 bg-soc-cyan/15 px-1.5 py-0.5 text-[9px] text-soc-cyan">
                            YOU
                          </span>
                        </span>
                        <span className="block truncate text-[10px] text-soc-dim">
                          {current.participantId}
                        </span>
                      </td>
                      <td className="whitespace-nowrap py-2.5 pr-2 text-right text-soc-emerald">
                        {formatNumber(current.score)} PTS
                      </td>
                    </tr>
                  </>
                ) : null}
              </tbody>
            </table>
          )}
        </div>

        <div className="flex items-center justify-between border-t border-soc-border bg-soc-bg/70 px-5 py-2.5 font-mono text-[10px] uppercase tracking-[0.14em] text-soc-dim">
          <span>Only top 10 ranks displayed</span>
          <span className="text-soc-cyan">
            {current
              ? `Your rank: #${String(current.rank).padStart(2, "0")} (${formatNumber(current.score)} PTS)`
              : "Your rank: unranked"}
          </span>
        </div>
      </div>
    </div>
  );
}
