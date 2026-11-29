import {
  CircleStop,
  Clock3,
  Play,
  ShieldCheck,
  TimerReset,
  Zap,
} from "lucide-react";

import { Badge, statusTone } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader } from "@/components/ui/Card";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { cn } from "@/lib/cn";
import { formatDuration, humanizeKey } from "@/lib/format";
import type { SimulationMode, SupportOverview } from "@/types/api";

const ATTACKER_TONES: Record<string, "success" | "accent" | "warning" | "danger" | "neutral"> = {
  running: "success",
  exited: "accent",
  stopped: "neutral",
  failed: "danger",
  idle: "warning",
};

export function SupportRunPanel({
  overview,
  mode,
  onModeChange,
  onRun,
  onStop,
  action,
  error,
  notice,
}: {
  overview: SupportOverview | null;
  mode: SimulationMode;
  onModeChange: (mode: SimulationMode) => void;
  onRun: () => void;
  onStop: () => void;
  action: "run" | "stop" | null;
  error: string | null;
  notice: string | null;
}) {
  const simulation = overview?.simulation ?? null;
  const attacker = overview?.attacker ?? null;
  const running = simulation?.status === "running";
  const attackerRunning = Boolean(attacker?.running);
  const phase = simulation?.currentPhase ?? null;
  const busy = action !== null;
  const runBlocked = busy || (running && attackerRunning);
  const runLabel = running
    ? attackerRunning
      ? "Full run in progress"
      : "Attach attacker"
    : "Run full phase";

  return (
    <Card className="relative overflow-hidden">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(620px_200px_at_0%_0%,rgba(45,212,191,0.10),transparent_70%)]" />
      <CardHeader
        title="One-button runbook"
        description="Start the phase engine, AI attacker, log generator, and backend orchestration together"
        icon={<Zap className="h-4 w-4" />}
        action={
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={statusTone(simulation?.status)}>
              Phase {humanizeKey(simulation?.status ?? "idle")}
            </Badge>
            <Badge tone={ATTACKER_TONES[attacker?.status ?? "idle"] ?? "neutral"}>
              Attacker {humanizeKey(attacker?.status ?? "idle")}
            </Badge>
          </div>
        }
      />

      <div className="relative space-y-4 p-5">
        <div className="grid gap-3 sm:grid-cols-3">
          <div className="rounded-lg border border-arena-border-soft bg-arena-bg/40 px-3 py-2.5">
            <p className="text-[10px] uppercase tracking-[0.14em] text-arena-dim">
              Phase
            </p>
            <p className="mt-0.5 truncate text-sm font-semibold text-arena-text">
              {phase
                ? `${phase.index}/${phase.totalPhases} · ${phase.name}`
                : "Not started"}
            </p>
          </div>
          <div className="rounded-lg border border-arena-border-soft bg-arena-bg/40 px-3 py-2.5">
            <p className="text-[10px] uppercase tracking-[0.14em] text-arena-dim">
              Runner mode
            </p>
            <p className="mt-0.5 text-sm font-semibold capitalize text-arena-text">
              {simulation?.mode ?? mode}
            </p>
          </div>
          <div className="rounded-lg border border-arena-border-soft bg-arena-bg/40 px-3 py-2.5">
            <p className="text-[10px] uppercase tracking-[0.14em] text-arena-dim">
              Time remaining
            </p>
            <p
              className={cn(
                "mt-0.5 flex items-center gap-1.5 font-mono text-sm font-semibold",
                phase && phase.remainingSeconds <= 30 && running
                  ? "text-arena-red"
                  : "text-arena-text",
              )}
            >
              <Clock3 className="h-3.5 w-3.5 text-arena-accent" />
              {phase ? formatDuration(phase.remainingSeconds) : "--:--"}
            </p>
          </div>
        </div>

        <div>
          <div className="mb-1.5 flex items-center justify-between text-[11px] text-arena-dim">
            <span>Phase progress</span>
            <span className="font-mono text-arena-muted">
              {Math.round(phase?.progressPercentage ?? 0)}%
            </span>
          </div>
          <ProgressBar
            value={phase?.progressPercentage ?? 0}
            tone={
              simulation?.status === "completed"
                ? "success"
                : simulation?.status === "running"
                  ? "accent"
                  : "warning"
            }
            label="Support phase progress"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div
            className="flex items-center gap-1 rounded-lg border border-arena-border-soft bg-arena-bg/60 p-1"
            role="group"
            aria-label="Run mode"
          >
            <button
              type="button"
              className={cn(
                "rounded-md px-3 py-1.5 text-xs font-medium transition",
                mode === "demo"
                  ? "bg-arena-accent text-[#03110f]"
                  : "text-arena-muted hover:text-arena-text",
              )}
              onClick={() => onModeChange("demo")}
              disabled={busy || running}
            >
              Demo · 2 min
            </button>
            <button
              type="button"
              className={cn(
                "rounded-md px-3 py-1.5 text-xs font-medium transition",
                mode === "normal"
                  ? "bg-arena-accent text-[#03110f]"
                  : "text-arena-muted hover:text-arena-text",
              )}
              onClick={() => onModeChange("normal")}
              disabled={busy || running}
            >
              Normal · 20 min
            </button>
          </div>

          <Button
            variant="primary"
            onClick={onRun}
            loading={action === "run"}
            disabled={runBlocked}
            icon={<Play className="h-4 w-4" />}
          >
            {runLabel}
          </Button>

          <Button
            variant="danger"
            onClick={onStop}
            loading={action === "stop"}
            disabled={busy || (!running && !attackerRunning)}
            icon={<CircleStop className="h-4 w-4" />}
          >
            Stop everything
          </Button>
        </div>

        {notice ? (
          <p
            role="status"
            className="rounded-lg border border-arena-green/25 bg-arena-green/5 px-3 py-2 text-[11px] leading-5 text-arena-green"
          >
            {notice}
          </p>
        ) : null}

        {error ? (
          <p
            role="alert"
            className="rounded-lg border border-arena-red/25 bg-arena-red/5 px-3 py-2 text-[11px] leading-5 text-arena-red"
          >
            {error}
          </p>
        ) : null}

        <div className="grid gap-2 text-[11px] leading-5 text-arena-muted sm:grid-cols-2">
          <p className="flex items-start gap-2 rounded-lg border border-arena-border-soft bg-arena-panel-2/50 px-3 py-2">
            <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-arena-accent" />
            The backend remains authoritative for phase timers, event
            acceptance, correctness, and scoring. Expected answers never leave
            the server.
          </p>
          <p className="flex items-start gap-2 rounded-lg border border-arena-border-soft bg-arena-panel-2/50 px-3 py-2">
            <TimerReset className="mt-0.5 h-3.5 w-3.5 shrink-0 text-arena-blue" />
            One click starts the run if needed and attaches the synthetic
            attacker. If a run is already active, it attaches to the existing
            phase instead of resetting scores.
          </p>
        </div>
      </div>
    </Card>
  );
}
