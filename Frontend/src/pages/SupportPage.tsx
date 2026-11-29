import { LifeBuoy, RefreshCw, ShieldCheck } from "lucide-react";

import { Badge, statusTone } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ErrorState, LoadingBlock } from "@/components/ui/Feedback";
import { ParticipantAdminCard } from "@/features/support/components/ParticipantAdminCard";
import { SupportEventCard } from "@/features/support/components/SupportEventCard";
import { SupportLogCard } from "@/features/support/components/SupportLogCard";
import { SupportRunPanel } from "@/features/support/components/SupportRunPanel";
import { SupportStatusGrid } from "@/features/support/components/SupportStatusGrid";
import { useSupportConsole } from "@/features/support/hooks/useSupportConsole";
import { SCENARIO_ID } from "@/lib/config";
import { formatTimestamp, humanizeKey } from "@/lib/format";

export function SupportPage() {
  const {
    overview,
    overviewStatus,
    overviewError,
    logs,
    logsLoading,
    logsError,
    mode,
    setMode,
    action,
    actionError,
    runNotice,
    participantNotice,
    participantError,
    busyKey,
    registering,
    loadOverview,
    loadLogs,
    refresh,
    handleRun,
    handleStop,
    handleRegister,
    terminateParticipant,
    reinstateParticipant,
    resetParticipant,
  } = useSupportConsole();

  const simulation = overview?.simulation ?? null;
  const attacker = overview?.attacker ?? null;
  const scenarioName = overview?.scenarioName ?? SCENARIO_ID;

  return (
    <div className="space-y-5">
      <section className="panel relative overflow-hidden px-5 py-5 sm:px-6">
        <div className="absolute inset-0 bg-[radial-gradient(700px_240px_at_0%_0%,rgba(96,165,250,0.12),transparent_70%)]" />
        <div className="relative flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-2xl">
            <p className="flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.24em] text-arena-blue">
              <LifeBuoy className="h-3.5 w-3.5" />
              Tech support mission control
            </p>
            <h2 className="mt-1.5 text-2xl font-semibold tracking-tight text-arena-text">
              Support Console
            </h2>
            <p className="mt-1.5 max-w-xl text-sm leading-6 text-arena-muted">
              Operate the whole SOC Arena run from one place: launch the phase
              engine and synthetic attacker with one button, watch every
              subsystem, tail attacker output, and manage participant access,
              ranks, and points.
            </p>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <Badge tone="info">{scenarioName}</Badge>
              <Badge tone={statusTone(simulation?.status)}>
                Phase {humanizeKey(simulation?.status ?? "idle")}
              </Badge>
              <Badge tone={attacker?.running ? "success" : "neutral"}>
                Attacker {humanizeKey(attacker?.status ?? "idle")}
              </Badge>
              <Badge tone="neutral">
                {overview?.totals.participants ?? 0} participants
              </Badge>
            </div>
          </div>
          <div className="flex flex-col items-end gap-2">
            <Button
              variant="secondary"
              onClick={refresh}
              loading={overviewStatus === "loading" || logsLoading}
              icon={<RefreshCw className="h-4 w-4" />}
            >
              Refresh console
            </Button>
            <p className="text-right text-[10px] text-arena-dim">
              <ShieldCheck className="mr-1 inline h-3 w-3" />
              Backend-authoritative · {overview?.serverTime
                ? formatTimestamp(overview.serverTime)
                : "awaiting sync"}
            </p>
          </div>
        </div>
      </section>

      <SupportRunPanel
        overview={overview}
        mode={mode}
        onModeChange={setMode}
        onRun={() => void handleRun()}
        onStop={() => void handleStop()}
        action={action}
        error={actionError ?? overviewError}
        notice={runNotice}
      />

      {overview ? (
        <>
          <div className="grid gap-5 xl:grid-cols-12">
            <div className="space-y-5 xl:col-span-8">
              <SupportStatusGrid
                subsystems={overview.subsystems}
                attacker={overview.attacker}
              />
            </div>
            <div className="space-y-5 xl:col-span-4">
              <SupportEventCard
                summary={overview.eventSummary}
                totals={overview.totals}
              />
            </div>
          </div>

          <SupportLogCard
            logs={logs}
            loading={logsLoading}
            error={logsError}
            onRefresh={() => void loadLogs()}
          />

          <ParticipantAdminCard
            participants={overview.participants}
            totals={overview.totals}
            busyKey={busyKey}
            registering={registering}
            notice={participantNotice}
            error={participantError}
            onRegister={handleRegister}
            onTerminate={terminateParticipant}
            onReinstate={reinstateParticipant}
            onReset={resetParticipant}
          />
        </>
      ) : overviewStatus === "error" ? (
        <Card>
          <ErrorState
            title="Support telemetry unavailable"
            message={
              overviewError ??
              "The support overview endpoint could not be reached. Confirm the backend is running."
            }
            onRetry={() => void loadOverview(true)}
          />
        </Card>
      ) : (
        <Card>
          <LoadingBlock label="Loading support telemetry…" />
        </Card>
      )}
    </div>
  );
}
