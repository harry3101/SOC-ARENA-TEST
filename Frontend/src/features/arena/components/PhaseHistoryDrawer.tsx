import { useEffect, useMemo, useState } from "react";
import {
  CheckCircle2,
  Clock,
  Layers,
  Lock,
  Radio,
  X,
  XCircle,
} from "lucide-react";

import { useArena } from "@/app/providers/arena-context";
import { useActivePhaseView } from "@/features/arena/hooks/useActivePhaseView";
import { cn } from "@/lib/cn";
import { phaseNumberFromId } from "@/lib/phaseId";

export function PhaseHistoryDrawer({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const { questions } = useArena();
  const activePhase = useActivePhaseView();
  const [selectedPhaseNum, setSelectedPhaseNum] = useState<number>(
    activePhase.number,
  );

  useEffect(() => {
    if (open) setSelectedPhaseNum(activePhase.number);
  }, [open, activePhase.number]);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  // Show only completed phases (< active) and the currently running phase (=== active)
  const visiblePhaseNumbers = useMemo(() => {
    const nums: number[] = [];
    for (let n = 1; n <= activePhase.number; n += 1) {
      nums.push(n);
    }
    return nums;
  }, [activePhase.number]);

  const questionsForSelected = useMemo(
    () =>
      questions.filter(
        (q) => phaseNumberFromId(q.phaseId) === selectedPhaseNum,
      ),
    [questions, selectedPhaseNum],
  );

  if (!open) return null;

  const isSelectedCompleted =
    selectedPhaseNum < activePhase.number ||
    (selectedPhaseNum === activePhase.number &&
      activePhase.status === "COMPLETED");

  return (
    <div
      className="fixed inset-0 z-[75] flex bg-black/70 backdrop-blur-sm"
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <aside
        role="dialog"
        aria-modal="true"
        aria-label="Mission phases"
        className="flex h-full w-full max-w-md flex-col border-r border-white/15 bg-[#050b16]/95 shadow-[24px_0_80px_rgba(0,0,0,0.9)] backdrop-blur-xl"
      >
        {/* Header */}
        <div className="flex items-center justify-between border-b border-soc-border bg-soc-bg/60 px-5 py-3.5">
          <div className="flex items-center gap-2.5">
            <span className="grid h-8 w-8 place-items-center rounded-xl border border-soc-cyan/35 bg-soc-cyan/10 text-soc-cyan">
              <Layers className="h-4 w-4" />
            </span>
            <div>
              <h2 className="font-mono text-xs font-bold uppercase tracking-[0.16em] text-white">
                Mission Phases
              </h2>
              <p className="font-mono text-[9px] uppercase tracking-[0.12em] text-soc-dim">
                Completed &amp; active phase status
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close mission phases"
            className="grid h-8 w-8 place-items-center rounded-full border border-white/10 bg-soc-bg/70 text-soc-muted transition-colors hover:border-soc-cyan/40 hover:bg-soc-cyan/10 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Phase Tabs */}
        <div className="border-b border-soc-border bg-soc-bg/40 px-4 py-3">
          <div className="flex flex-wrap gap-2">
            {visiblePhaseNumbers.map((num) => {
              const isCurrent = num === activePhase.number;
              const isDone =
                num < activePhase.number ||
                (isCurrent && activePhase.status === "COMPLETED");
              const isRunning = isCurrent && activePhase.status === "RUNNING";
              const isSelected = num === selectedPhaseNum;
              const badgeText = isDone
                ? "DONE"
                : isRunning
                  ? "LIVE"
                  : activePhase.status === "PAUSED"
                    ? "PAUSED"
                    : "IDLE";
              return (
                <button
                  key={num}
                  type="button"
                  onClick={() => setSelectedPhaseNum(num)}
                  className={cn(
                    "inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 font-mono text-[10px] font-bold uppercase tracking-[0.12em] transition-all",
                    isSelected
                      ? "border-soc-cyan/65 bg-soc-cyan/15 text-soc-cyan shadow-[0_0_16px_-4px_rgba(34,211,238,0.65)]"
                      : "border-soc-border bg-soc-bg/70 text-soc-muted hover:border-white/25 hover:text-white",
                  )}
                >
                  {isDone ? (
                    <CheckCircle2 className="h-3 w-3 text-soc-emerald" />
                  ) : isRunning ? (
                    <Radio className="h-3 w-3 animate-pulse text-soc-emerald" />
                  ) : (
                    <Clock className="h-3 w-3 text-soc-amber" />
                  )}
                  Phase {String(num).padStart(2, "0")}
                  <span className="text-[8px] opacity-75">{badgeText}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Questions List */}
        <div className="min-h-0 flex-1 space-y-3 overflow-y-auto overscroll-contain p-4">
          <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-[0.14em] text-soc-dim">
            <span>
              Phase {String(selectedPhaseNum).padStart(2, "0")} Objectives
            </span>
            <span
              className={cn(
                "rounded-full border px-2 py-0.5 text-[9px] font-bold",
                isSelectedCompleted
                  ? "border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald"
                  : activePhase.status === "RUNNING"
                    ? "border-soc-cyan/35 bg-soc-cyan/10 text-soc-cyan"
                    : "border-soc-amber/35 bg-soc-amber/10 text-soc-amber",
              )}
            >
              {isSelectedCompleted
                ? "Phase Completed"
                : activePhase.status === "RUNNING"
                  ? "Currently Running"
                  : activePhase.status === "PAUSED"
                    ? "Paused"
                    : "Not Started"}
            </span>
          </div>

          {questionsForSelected.length === 0 ? (
            <p className="py-8 text-center font-mono text-xs text-soc-dim">
              No questions recorded for this phase.
            </p>
          ) : (
            questionsForSelected.map((question, index) => {
              const missed = isSelectedCompleted && !question.completed;

              return (
                <div
                  key={question.id}
                  className="rounded-xl border border-soc-border-soft bg-soc-bg/60 p-3.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-[10px] font-bold uppercase tracking-[0.12em] text-soc-dim">
                      Q{String(index + 1).padStart(2, "0")} · {question.points}{" "}
                      PTS
                    </span>

                    {question.completed ? (
                      <span className="inline-flex items-center gap-1 rounded-full border border-soc-emerald/35 bg-soc-emerald/10 px-2 py-0.5 font-mono text-[9px] font-bold uppercase text-soc-emerald">
                        <CheckCircle2 className="h-3 w-3" />
                        Answered
                      </span>
                    ) : missed ? (
                      <span className="inline-flex items-center gap-1 rounded-full border border-soc-red/35 bg-soc-red/10 px-2 py-0.5 font-mono text-[9px] font-bold uppercase text-soc-red">
                        <XCircle className="h-3 w-3" />
                        Not Answered
                      </span>
                    ) : question.locked ? (
                      <span className="inline-flex items-center gap-1 rounded-full border border-soc-border bg-soc-panel px-2 py-0.5 font-mono text-[9px] font-bold uppercase text-soc-dim">
                        <Lock className="h-3 w-3" />
                        Locked
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 rounded-full border border-soc-amber/35 bg-soc-amber/10 px-2 py-0.5 font-mono text-[9px] font-bold uppercase text-soc-amber">
                        <Clock className="h-3 w-3" />
                        In Progress
                      </span>
                    )}
                  </div>

                  <p className="mt-2 text-xs font-medium leading-5 text-white">
                    {question.prompt}
                  </p>
                </div>
              );
            })
          )}
        </div>
      </aside>
    </div>
  );
}
