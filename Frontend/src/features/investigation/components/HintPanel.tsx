import { useState } from "react";
import {
  ChevronDown,
  ChevronUp,
  Eye,
  Lightbulb,
  Lock,
  RefreshCw,
  TriangleAlert,
} from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Spinner } from "@/components/ui/Feedback";
import type { HintResource } from "@/app/providers/arena-context";
import { cn } from "@/lib/cn";

export function HintPanel({
  resource,
  onLoad,
}: {
  resource?: HintResource;
  onLoad: (force?: boolean) => void;
}) {
  const [expanded, setExpanded] = useState(false);
  const [revealed, setRevealed] = useState<Set<string>>(new Set());

  const status = resource?.status ?? "idle";
  const hints = resource?.hints ?? [];
  const error = resource?.error ?? null;

  function toggle() {
    if (!expanded) {
      onLoad();
      setExpanded(true);
      return;
    }
    setExpanded(false);
  }

  function reveal(id: string) {
    setRevealed((current) => {
      const next = new Set(current);
      next.add(id);
      return next;
    });
  }

  return (
    <div className="rounded-xl border border-arena-border-soft bg-arena-panel-2/40">
      <button
        type="button"
        onClick={toggle}
        aria-expanded={expanded}
        className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left"
      >
        <span className="flex items-center gap-2.5">
          <span className="grid h-8 w-8 place-items-center rounded-lg border border-arena-amber/25 bg-arena-amber/10 text-arena-amber">
            <Lightbulb className="h-4 w-4" />
          </span>
          <span>
            <span className="block text-sm font-semibold text-arena-text">
              Hints
            </span>
            <span className="block text-[11px] text-arena-dim">
              {expanded
                ? `${hints.length} hint${hints.length === 1 ? "" : "s"} reported by the backend`
                : "Fetched on demand. Reveal only when you need a nudge."}
            </span>
          </span>
        </span>
        <span className="flex items-center gap-2 text-arena-muted">
          {expanded ? (
            <ChevronUp className="h-4 w-4" />
          ) : (
            <ChevronDown className="h-4 w-4" />
          )}
        </span>
      </button>

      {expanded ? (
        <div className="border-t border-arena-border-soft px-4 py-3">
          {status === "loading" || status === "idle" ? (
            <div className="flex items-center justify-center gap-2 py-6 text-xs text-arena-muted">
              <Spinner className="h-4 w-4" />
              Loading hints from the backend…
            </div>
          ) : status === "error" ? (
            <div className="space-y-3">
              <p className="flex items-start gap-2 rounded-lg border border-arena-red/25 bg-arena-red/10 px-3 py-2 text-xs leading-5 text-arena-red">
                <TriangleAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                {error ?? "Hints could not be loaded."}
              </p>
              <Button
                variant="secondary"
                size="sm"
                onClick={() => onLoad(true)}
                icon={<RefreshCw className="h-3.5 w-3.5" />}
              >
                Retry hints
              </Button>
            </div>
          ) : hints.length === 0 ? (
            <p className="py-4 text-center text-xs text-arena-muted">
              The backend did not return any hints for this question.
            </p>
          ) : (
            <ul className="space-y-2">
              {hints.map((hint, index) => {
                const isRevealed = revealed.has(hint.id);
                const locked = hint.locked;
                return (
                  <li
                    key={hint.id}
                    className={cn(
                      "rounded-lg border px-3 py-2.5",
                      isRevealed && !locked
                        ? "border-arena-amber/25 bg-arena-amber/5"
                        : "border-arena-border-soft bg-arena-bg/40",
                    )}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2 text-xs text-arena-muted">
                        <span className="font-mono text-[10px] text-arena-dim">
                          HINT {String(index + 1).padStart(2, "0")}
                        </span>
                        {hint.penalty ? (
                          <Badge tone="warning">
                            −{hint.penalty} pts
                          </Badge>
                        ) : null}
                        {locked ? (
                          <Badge tone="neutral" className="gap-1">
                            <Lock className="h-3 w-3" />
                            Locked
                          </Badge>
                        ) : null}
                      </div>
                      {locked ? (
                        <span className="text-[11px] text-arena-dim">
                          Not released by backend
                        </span>
                      ) : isRevealed ? null : (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => reveal(hint.id)}
                          icon={<Eye className="h-3.5 w-3.5" />}
                        >
                          Reveal hint
                        </Button>
                      )}
                    </div>
                    {locked ? (
                      <p className="mt-2 text-xs leading-5 text-arena-dim">
                        This hint is locked by the backend and will remain hidden.
                      </p>
                    ) : isRevealed ? (
                      <p className="mt-2 whitespace-pre-wrap text-xs leading-6 text-arena-text">
                        {hint.text}
                      </p>
                    ) : (
                      <p className="mt-2 select-none text-xs leading-5 text-arena-dim">
                        Hidden — reveal when you want this hint.
                      </p>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      ) : null}
    </div>
  );
}
