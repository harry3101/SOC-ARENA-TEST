import { useState } from "react";
import {
  Activity,
  LockKeyhole,
  LogOut,
  Menu,
  Radio,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";

import { useOps } from "@/app/providers/ops-context";
import { ConsoleBackdrop } from "@/components/layout/ConsoleBackdrop";
import { OpsNavDrawer } from "@/features/ops/components/OpsNavDrawer";
import { OpsStatusBadge } from "@/features/ops/components/OpsStatusBadge";
import { OperationsView } from "@/features/ops/components/OperationsView";
import { ParticipantsView } from "@/features/ops/components/ParticipantsView";
import { ManageTeamPanel } from "@/features/ops/components/ManageTeamPanel";
import { plannedPhase } from "@/features/ops/data/plannedPhases";
import type { OpsView } from "@/features/ops/types";
import { useSupportConsole } from "@/features/support/hooks/useSupportConsole";
import { cn } from "@/lib/cn";
import { OPS_UNLOCK_STORAGE_KEY } from "@/lib/config";

const VIEW_TITLES: Record<OpsView, string> = {
  operations: "Operations & Phases",
  participants: "Participants",
  team: "Manage Team",
};

export function OpsCommandPage() {
  const { globalLocked, state, backendSync } = useOps();
  const support = useSupportConsole();
  const [navOpen, setNavOpen] = useState(false);
  const [view, setView] = useState<OpsView>("operations");

  const backendOnline =
    support.overviewStatus === "ready" || backendSync;
  const database = support.overview?.database;
  const dbOnline = Boolean(database?.reachable);
  const dbMode = database?.mode ?? "memory";
  const activePhase = plannedPhase(state.activePhase);

  return (
    <div className="soc-console min-h-screen bg-soc-bg text-soc-text">
      <ConsoleBackdrop />
      <header className="sticky top-0 z-30 border-b border-soc-border bg-soc-panel/95 backdrop-blur">
        <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-3 px-3 py-2.5 md:px-5">
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={() => setNavOpen(true)}
              aria-label="Open navigation menu"
              aria-expanded={navOpen}
              className="grid h-9 w-9 place-items-center rounded-lg border border-soc-border bg-soc-bg text-soc-muted transition-colors hover:border-soc-cyan/40 hover:text-soc-cyan focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40"
            >
              <Menu className="h-4.5 w-4.5" />
            </button>
            <span className="grid h-9 w-9 place-items-center rounded-lg border border-soc-cyan/30 bg-soc-cyan/10 text-soc-cyan">
              <ShieldAlert className="h-4.5 w-4.5" />
            </span>
            <div className="leading-tight">
              <p className="font-mono text-sm font-bold tracking-[0.16em] text-white">
                SOC ARENA
                <span className="ml-2 text-soc-dim">// OPS COMMAND</span>
              </p>
              <p className="font-mono text-[9px] uppercase tracking-[0.2em] text-soc-dim">
                {VIEW_TITLES[view]} · admin only
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            <OpsStatusBadge
              className={cn(
                backendOnline
                  ? "border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald"
                  : "border-soc-red/35 bg-soc-red/10 text-soc-red",
              )}
              dot={backendOnline ? "bg-soc-emerald" : "bg-soc-red"}
            >
              <Radio className="h-3 w-3" />
              {backendOnline ? "BACKEND ONLINE" : "BACKEND OFFLINE"}
            </OpsStatusBadge>
            <OpsStatusBadge
              className={cn(
                dbOnline
                  ? "border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald"
                  : database?.enabled
                    ? "border-soc-amber/40 bg-soc-amber/10 text-soc-amber"
                    : "border-soc-border bg-soc-bg text-soc-dim",
              )}
              title={database?.detail}
            >
              <ShieldCheck className="h-3 w-3" />
              {dbOnline
                ? "DB CONNECTED"
                : database?.enabled
                  ? "DB DEGRADED"
                  : `DB ${String(dbMode).toUpperCase()}`}
            </OpsStatusBadge>
            <OpsStatusBadge
              className={cn(
                globalLocked
                  ? "border-soc-amber/40 bg-soc-amber/10 text-soc-amber"
                  : "border-soc-border bg-soc-bg text-soc-dim",
              )}
            >
              <LockKeyhole className="h-3 w-3" />
              {globalLocked ? "GLOBAL LOCK" : "UNLOCKED"}
            </OpsStatusBadge>
            <OpsStatusBadge className="border-soc-cyan/30 bg-soc-cyan/10 text-soc-cyan">
              <Activity className="h-3 w-3" />
              {activePhase.code} {state.phases[state.activePhase]?.status ?? "IDLE"}
            </OpsStatusBadge>
            <button
              type="button"
              onClick={() => {
                try {
                  window.sessionStorage.removeItem(OPS_UNLOCK_STORAGE_KEY);
                } catch {
                  // Ignore storage failures.
                }
                window.location.reload();
              }}
              className="inline-flex h-7 items-center gap-1.5 rounded-md border border-soc-border bg-soc-bg px-2.5 font-mono text-[9px] font-bold uppercase tracking-[0.1em] text-soc-muted transition-colors hover:border-soc-red/35 hover:text-soc-red"
            >
              <LogOut className="h-3 w-3" />
              Lock console
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-[1600px] space-y-3 p-3 md:p-5">
        {view === "operations" ? <OperationsView support={support} /> : null}
        {view === "participants" ? <ParticipantsView support={support} /> : null}
        {view === "team" ? <ManageTeamPanel /> : null}

        {view !== "team" && support.overviewError ? (
          <p className="rounded-lg border border-soc-red/30 bg-soc-red/10 px-3 py-2 font-mono text-[10px] leading-5 text-soc-red">
            Backend overview error: {support.overviewError}
          </p>
        ) : null}

        {view !== "team" ? (
          <p className="flex items-start gap-2 rounded-lg border border-soc-border-soft bg-soc-panel/60 px-3 py-2 font-mono text-[9px] leading-4 text-soc-dim">
            <ShieldCheck className="mt-0.5 h-3 w-3 shrink-0 text-soc-cyan" />
            Global lock, phase state, and local blocks are frontend orchestration
            stored in this browser and synced across tabs. Terminations, roster
            changes, scores, and simulation runs call the existing backend support
            API. No debug URLs or refresh controls are exposed to participants.
          </p>
        ) : null}
      </main>

      <OpsNavDrawer
        open={navOpen}
        activeView={view}
        onSelect={setView}
        onClose={() => setNavOpen(false)}
      />
    </div>
  );
}
