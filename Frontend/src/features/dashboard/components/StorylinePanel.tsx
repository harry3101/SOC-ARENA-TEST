import {
  Activity,
  BookOpen,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock3,
  Radio,
} from "lucide-react";

import { Badge, statusTone } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader } from "@/components/ui/Card";
import { useSimulationClock } from "@/features/simulation/hooks/useSimulationClock";
import { useArena } from "@/app/providers/arena-context";
import {
  formatDuration,
  formatTime,
  humanizeKey,
  truncate,
} from "@/lib/format";

function severityTone(
  severity?: string,
): "neutral" | "info" | "warning" | "danger" {
  const normalized = (severity ?? "").toLowerCase();
  if (["critical", "high"].includes(normalized)) return "danger";
  if (["medium", "moderate"].includes(normalized)) return "warning";
  if (["low", "info", "informational"].includes(normalized)) return "info";
  return "neutral";
}

export function StorylinePanel({
  open = true,
  onToggle,
  collapsible = true,
}: {
  open?: boolean;
  onToggle?: () => void;
  collapsible?: boolean;
}) {
  const {
    simulation,
    simulationStatus,
    simulationReceivedAt,
    events,
    streamStatus,
  } = useArena();
  const clock = useSimulationClock(simulation, simulationReceivedAt);
  const phase = simulation?.currentPhase ?? null;
  const nextPhase = simulation?.nextPhase ?? null;
  const signals = events.slice(-4).reverse();
  const live = streamStatus === "open";
  const canCollapse = collapsible && Boolean(onToggle);

  if (!open && canCollapse && onToggle) {
    return (
      <Card className="flex items-center gap-3 px-3 py-2.5">
        <span className="text-lg" aria-hidden="true">
          🏴‍☠️
        </span>
        <div className="min-w-0 flex-1">
          <p className="text-[9px] font-semibold uppercase tracking-[0.2em] text-arena-dim">
            Threat storyline
          </p>
          <p className="truncate text-xs text-arena-muted">
            {phase ? phase.name : "Awaiting the attacker"}
          </p>
        </div>
        <Button
          variant="ghost"
          size="sm"
          onClick={onToggle}
          icon={<ChevronLeft className="h-4 w-4" />}
          aria-label="Expand threat storyline"
          title="Expand storyline"
        />
      </Card>
    );
  }

  return (
    <Card className="overflow-hidden">
      <CardHeader
        title="Threat storyline"
        description="Live narrative, attacker milestones, and phase objectives."
        icon={<BookOpen className="h-4 w-4" />}
        action={
          canCollapse ? (
            <Button
              variant="ghost"
              size="sm"
              onClick={onToggle}
              icon={<ChevronRight className="h-4 w-4" />}
              aria-label="Collapse threat storyline"
              title="Collapse storyline"
            />
          ) : undefined
        }
      />

      <div className="space-y-4 p-4">
        <div className="rounded-lg border border-arena-border-soft bg-arena-bg/40 p-3.5">
          <div className="flex flex-wrap items-center gap-1.5">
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

          <p className="mt-3 text-[10px] font-semibold uppercase tracking-[0.16em] text-arena-dim">
            {phase ? `Chapter ${phase.index}/${phase.totalPhases}` : "Signal blackout"}
          </p>
          <h3 className="mt-1 text-base font-semibold text-arena-text">
            {phase ? phase.name : "Awaiting the attacker"}
          </h3>
          <p className="mt-1.5 text-xs leading-6 text-arena-muted">
            {phase?.description ??
              "Start a simulation to open the threat narrative. The storyline will track the attacker from recon through domination."}
          </p>

          {phase ? (
            <div className="mt-3">
              <div className="flex items-center justify-between gap-2 text-[10px] text-arena-dim">
                <span>Chapter window</span>
                <span className="font-mono text-arena-muted">
                  {formatDuration(clock.elapsedSeconds)} /{" "}
                  {formatDuration(phase.durationSeconds)}
                </span>
              </div>
              <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-arena-border-soft">
                <div
                  className="h-full rounded-full bg-arena-accent transition-[width] duration-700"
                  style={{ width: `${Math.min(100, Math.max(0, clock.progressPercentage))}%` }}
                />
              </div>
            </div>
          ) : null}
        </div>

        {phase && phase.objectives.length > 0 ? (
          <div>
            <p className="mb-2 text-[10px] font-semibold uppercase tracking-[0.16em] text-arena-dim">
              Phase objectives
            </p>
            <ul className="space-y-2">
              {phase.objectives.slice(0, 4).map((objective) => (
                <li
                  key={objective}
                  className="flex items-start gap-2 text-xs leading-5 text-arena-muted"
                >
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-arena-accent" />
                  <span>{objective}</span>
                </li>
              ))}
            </ul>
          </div>
        ) : null}

        {nextPhase ? (
          <p className="rounded-lg border border-arena-border-soft bg-arena-panel-2/50 px-3 py-2.5 text-[11px] leading-5 text-arena-dim">
            Up next: <span className="text-arena-text">{nextPhase.name}</span>
            {nextPhase.startsInSeconds != null
              ? ` · starts in ${formatDuration(nextPhase.startsInSeconds)}`
              : ""}
          </p>
        ) : phase ? (
          <p className="rounded-lg border border-arena-border-soft bg-arena-panel-2/50 px-3 py-2.5 text-[11px] leading-5 text-arena-dim">
            Final phase. Hold the line and close the remaining objectives.
          </p>
        ) : null}

        <div>
          <p className="mb-2 flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-[0.16em] text-arena-dim">
            <Activity className="h-3.5 w-3.5" />
            Latest signals
          </p>
          {signals.length === 0 ? (
            <p className="rounded-lg border border-arena-border-soft bg-arena-panel-2/40 px-3 py-2.5 text-[11px] leading-5 text-arena-dim">
              Telemetry will surface here as the attacker moves.
            </p>
          ) : (
            <ul className="space-y-2">
              {signals.map((event) => (
                <li
                  key={event.id}
                  className="rounded-lg border border-arena-border-soft bg-arena-panel-2/40 px-3 py-2"
                >
                  <div className="flex items-center justify-between gap-2">
                    <Badge tone={severityTone(event.severity)}>
                      {event.severity ? humanizeKey(event.severity) : "Signal"}
                    </Badge>
                    <span className="font-mono text-[10px] text-arena-dim">
                      {formatTime(event.timestamp)}
                    </span>
                  </div>
                  <p className="mt-1 text-[11px] leading-5 text-arena-muted">
                    {truncate(
                      event.message ??
                        ([event.eventType, event.hostname, event.username]
                          .filter(Boolean)
                          .join(" · ") || "Scenario event"),
                      118,
                    )}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </Card>
  );
}
