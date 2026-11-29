import { Clock3, Radio, ShieldCheck, Zap } from "lucide-react";

import { Badge, statusTone } from "@/components/ui/Badge";
import { Card, CardHeader } from "@/components/ui/Card";
import { AttackerProgressBar } from "@/features/simulation/components/AttackerProgressBar";
import { SimulationRunControls } from "@/features/simulation/components/SimulationRunControls";
import { useSimulationClock } from "@/features/simulation/hooks/useSimulationClock";
import { useArena } from "@/app/providers/arena-context";
import { cn } from "@/lib/cn";
import { formatDuration, humanizeKey } from "@/lib/format";

const STREAM_COPY = {
  connecting: { label: "Connecting", tone: "warning" as const },
  open: { label: "Live stream", tone: "success" as const },
  reconnecting: { label: "Polling fallback", tone: "warning" as const },
  closed: { label: "Polling only", tone: "neutral" as const },
};

export function SimulationControlPanel() {
  const {
    simulation,
    simulationStatus,
    simulationError,
    simulationReceivedAt,
    streamStatus,
  } = useArena();
  const clock = useSimulationClock(simulation, simulationReceivedAt);

  const running = simulation?.status === "running";
  const phase = simulation?.currentPhase ?? null;
  const stream = STREAM_COPY[streamStatus];

  return (
    <Card>
      <CardHeader
        title="Simulation control"
        description="Server-authoritative timer, phase state, and synthetic attacker replay"
        icon={<Zap className="h-4 w-4" />}
        action={
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={stream.tone}>
              <Radio className="mr-1 h-3 w-3" />
              {stream.label}
            </Badge>
            <Badge tone={statusTone(simulation?.status ?? simulationStatus)}>
              {humanizeKey(simulation?.status ?? simulationStatus)}
            </Badge>
          </div>
        }
      />

      <div className="space-y-4 p-5">
        <div className="grid gap-3 sm:grid-cols-3">
          <div className="rounded-lg border border-arena-border-soft bg-arena-bg/40 px-3 py-2.5">
            <p className="text-[10px] uppercase tracking-[0.14em] text-arena-dim">
              Phase
            </p>
            <p className="mt-0.5 truncate text-sm font-semibold text-arena-text">
              {phase ? `${phase.index}/${phase.totalPhases} · ${phase.name}` : "Not started"}
            </p>
          </div>
          <div className="rounded-lg border border-arena-border-soft bg-arena-bg/40 px-3 py-2.5">
            <p className="text-[10px] uppercase tracking-[0.14em] text-arena-dim">
              Mode
            </p>
            <p className="mt-0.5 text-sm font-semibold capitalize text-arena-text">
              {simulation?.mode ?? "—"}
            </p>
          </div>
          <div className="rounded-lg border border-arena-border-soft bg-arena-bg/40 px-3 py-2.5">
            <p className="text-[10px] uppercase tracking-[0.14em] text-arena-dim">
              Time remaining
            </p>
            <p
              className={cn(
                "mt-0.5 flex items-center gap-1.5 font-mono text-sm font-semibold",
                clock.remainingSeconds <= 30 && running
                  ? "text-arena-red"
                  : "text-arena-text",
              )}
            >
              <Clock3 className="h-3.5 w-3.5 text-arena-accent" />
              {phase ? formatDuration(clock.remainingSeconds) : "--:--"}
            </p>
          </div>
        </div>

        <AttackerProgressBar value={clock.progressPercentage} />

        {phase ? (
          <p className="rounded-lg border border-arena-border-soft bg-arena-panel-2/50 px-3 py-2 text-[11px] leading-5 text-arena-muted">
            {phase.description}
          </p>
        ) : (
          <p className="rounded-lg border border-arena-border-soft bg-arena-panel-2/50 px-3 py-2 text-[11px] leading-5 text-arena-muted">
            Start a run to launch the synthetic SSH brute-force replay. The attacker
            process only posts events to the backend; the browser never contains the
            expected answer.
          </p>
        )}

        <SimulationRunControls />

        <p className="flex items-start gap-1.5 text-[10px] leading-4 text-arena-dim">
          <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          Phase transitions survive browser refreshes and backend restarts. If the
          live stream drops, the dashboard falls back to polling the API.
        </p>

        {simulationError ? (
          <p
            role="alert"
            className="rounded-lg border border-arena-red/25 bg-arena-red/5 px-3 py-2 text-[11px] leading-5 text-arena-red"
          >
            {simulationError}
          </p>
        ) : null}
      </div>
    </Card>
  );
}
