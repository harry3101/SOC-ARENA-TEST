import { CheckCircle2, Clock3, Flag, ListChecks, Radio } from "lucide-react";

import { Badge, statusTone } from "@/components/ui/Badge";
import { Card, CardHeader } from "@/components/ui/Card";
import { useSimulationClock } from "@/features/simulation/hooks/useSimulationClock";
import { useArena } from "@/app/providers/arena-context";
import { cn } from "@/lib/cn";
import { formatDuration, humanizeKey } from "@/lib/format";

export function PhaseBrief() {
  const { simulation, simulationReceivedAt, simulationStatus, streamStatus } =
    useArena();
  const clock = useSimulationClock(simulation, simulationReceivedAt);
  const phase = simulation?.currentPhase ?? null;
  const nextPhase = simulation?.nextPhase ?? null;
  const live = streamStatus === "open";

  return (
    <Card>
      <CardHeader
        title={phase ? `Phase ${phase.index}/${phase.totalPhases} · ${phase.name}` : "Phase brief"}
        description={
          phase
            ? phase.description
            : "The backend has not started a simulation phase yet. Phase objectives appear here once a run is active."
        }
        icon={<Flag className="h-4 w-4" />}
        action={
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={live ? "success" : "warning"}>
              <Radio className="mr-1 h-3 w-3" />
              {live ? "Live" : "Polling"}
            </Badge>
            <Badge tone={statusTone(simulation?.status ?? simulationStatus)}>
              {humanizeKey(simulation?.status ?? simulationStatus)}
            </Badge>
            {phase ? (
              <Badge tone={clock.remainingSeconds <= 30 ? "danger" : "info"}>
                <Clock3 className="mr-1 h-3 w-3" />
                {formatDuration(clock.remainingSeconds)} left
              </Badge>
            ) : null}
          </div>
        }
      />

      <div className="grid gap-4 p-5 lg:grid-cols-2">
        <div>
          <p className="mb-2 flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-[0.16em] text-arena-dim">
            <ListChecks className="h-3.5 w-3.5" />
            Objectives
          </p>
          {phase && phase.objectives.length > 0 ? (
            <ul className="space-y-2">
              {phase.objectives.map((objective) => (
                <li
                  key={objective}
                  className="flex items-start gap-2 text-xs leading-5 text-arena-muted"
                >
                  <CheckCircle2
                    className={cn(
                      "mt-0.5 h-3.5 w-3.5 shrink-0",
                      live ? "text-arena-accent" : "text-arena-dim",
                    )}
                  />
                  <span>{objective}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs leading-5 text-arena-dim">
              No objectives returned by the backend yet.
            </p>
          )}
        </div>

        <div className="rounded-lg border border-arena-border-soft bg-arena-bg/40 px-3 py-3">
          <p className="text-[10px] font-semibold uppercase tracking-[0.16em] text-arena-dim">
            Timer authority
          </p>
          <p className="mt-1 text-xs leading-5 text-arena-muted">
            The backend owns phase timing and progression. Refreshing the browser or
            restarting the API does not reset the clock.
          </p>
          {nextPhase ? (
            <p className="mt-3 border-t border-arena-border-soft pt-3 text-[11px] leading-5 text-arena-dim">
              Next: <span className="text-arena-text">{nextPhase.name}</span>
              {nextPhase.startsInSeconds != null
                ? ` · starts in ${formatDuration(nextPhase.startsInSeconds)}`
                : ""}
            </p>
          ) : (
            <p className="mt-3 border-t border-arena-border-soft pt-3 text-[11px] leading-5 text-arena-dim">
              This is the final phase in the scenario.
            </p>
          )}
        </div>
      </div>
    </Card>
  );
}
