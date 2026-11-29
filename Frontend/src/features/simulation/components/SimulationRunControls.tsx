import { useState } from "react";
import { CircleStop, Play } from "lucide-react";

import { Button } from "@/components/ui/Button";
import { useArena } from "@/app/providers/arena-context";
import { cn } from "@/lib/cn";

export function SimulationRunControls({
  size = "md",
  compact = false,
  className,
}: {
  size?: "sm" | "md";
  compact?: boolean;
  className?: string;
}) {
  const { simulation, simulationAction, startSimulation, stopSimulation } =
    useArena();
  const [actionError, setActionError] = useState<string | null>(null);

  const running = simulation?.status === "running";
  const busy = simulationAction !== "idle";

  async function handleStart(mode: "demo" | "normal") {
    setActionError(null);
    try {
      await startSimulation(mode);
    } catch (error) {
      setActionError(
        error instanceof Error
          ? error.message
          : "Could not start the simulation.",
      );
    }
  }

  async function handleStop() {
    setActionError(null);
    try {
      await stopSimulation();
    } catch (error) {
      setActionError(
        error instanceof Error ? error.message : "Could not stop the simulation.",
      );
    }
  }

  return (
    <div className={cn("flex flex-col gap-2", className)}>
      <div className="flex flex-wrap items-center gap-2">
        {running ? (
          <Button
            variant="danger"
            size={size}
            onClick={() => void handleStop()}
            loading={simulationAction === "stopping"}
            disabled={busy}
            icon={<CircleStop className="h-4 w-4" />}
          >
            Stop simulation
          </Button>
        ) : (
          <>
            <Button
              variant="primary"
              size={size}
              onClick={() => void handleStart("demo")}
              loading={simulationAction === "starting"}
              disabled={busy}
              icon={<Play className="h-3.5 w-3.5" />}
            >
              {compact ? "Demo 2m" : "Start demo (2 min)"}
            </Button>
            <Button
              variant="secondary"
              size={size}
              onClick={() => void handleStart("normal")}
              loading={simulationAction === "starting"}
              disabled={busy}
              icon={<Play className="h-3.5 w-3.5" />}
            >
              {compact ? "Normal 20m" : "Start normal (20 min)"}
            </Button>
          </>
        )}
      </div>

      {actionError ? (
        <p
          role="alert"
          className="rounded-lg border border-arena-red/25 bg-arena-red/5 px-3 py-2 text-[11px] leading-5 text-arena-red"
        >
          {actionError}
        </p>
      ) : null}
    </div>
  );
}
