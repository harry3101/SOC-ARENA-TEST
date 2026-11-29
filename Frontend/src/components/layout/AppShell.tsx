import { useEffect, useState, type ReactNode } from "react";
import { NavLink, useLocation } from "react-router-dom";
import {
  Activity,
  LayoutDashboard,
  LifeBuoy,
  LogOut,
  Menu,
  Radar,
  ShieldCheck,
  TerminalSquare,
  UserRound,
  X,
} from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { useArena } from "@/app/providers/arena-context";
import { useAuth } from "@/app/providers/auth-context";
import { cn } from "@/lib/cn";
import { humanizeKey } from "@/lib/format";

const NAV_ITEMS = [
  {
    to: "/",
    label: "Home",
    description: "Questions, story, logs",
    icon: LayoutDashboard,
    end: true,
  },
  {
    to: "/events",
    label: "Event Explorer",
    description: "Triage raw telemetry",
    icon: TerminalSquare,
  },
  {
    to: "/investigation",
    label: "Investigation",
    description: "Questions and hints",
    icon: Radar,
  },
  {
    to: "/support",
    label: "Support Console",
    description: "Runbook and participants",
    icon: LifeBuoy,
  },
];

function Brand() {
  return (
    <div className="flex items-center gap-3">
      <span className="relative grid h-10 w-10 place-items-center rounded-xl border border-arena-accent/30 bg-arena-accent/10 text-arena-accent">
        <ShieldCheck className="h-5 w-5" />
        <span className="absolute -right-0.5 -top-0.5 h-2 w-2 rounded-full bg-arena-accent shadow-[0_0_10px_2px_rgba(45,212,191,0.55)]" />
      </span>
      <div className="leading-tight">
        <p className="text-sm font-semibold tracking-[0.16em] text-arena-text">
          SOC ARENA
        </p>
        <p className="text-[10px] font-medium uppercase tracking-[0.22em] text-arena-dim">
          Analyst Console
        </p>
      </div>
    </div>
  );
}

function NavItems({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <nav className="space-y-1" aria-label="Primary">
      {NAV_ITEMS.map(({ to, label, description, icon: Icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          onClick={onNavigate}
          className={({ isActive }) =>
            cn(
              "group flex items-center gap-3 rounded-lg border border-transparent px-3 py-2.5 transition-colors",
              isActive
                ? "border-arena-border bg-arena-panel-2 text-arena-text shadow-[inset_2px_0_0_0_var(--color-arena-accent)]"
                : "text-arena-muted hover:border-arena-border-soft hover:bg-white/[0.03] hover:text-arena-text",
            )
          }
        >
          {({ isActive }) => (
            <>
              <Icon
                className={cn(
                  "h-4 w-4 shrink-0 transition-colors",
                  isActive ? "text-arena-accent" : "text-arena-dim group-hover:text-arena-muted",
                )}
              />
              <span className="min-w-0">
                <span className="block truncate text-sm font-medium">{label}</span>
                <span className="block truncate text-[11px] text-arena-dim">
                  {description}
                </span>
              </span>
            </>
          )}
        </NavLink>
      ))}
    </nav>
  );
}

function ScenarioSummary() {
  const { scenario, scenarioId, scenarioStatus, connectionStatus } = useArena();
  const name = scenario?.name ?? scenarioId;
  const status = scenario?.status ?? (scenarioStatus === "loading" ? "syncing" : "unknown");

  return (
    <div className="space-y-3 rounded-xl border border-arena-border-soft bg-arena-bg/50 p-3.5">
      <div className="flex items-center justify-between gap-2">
        <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-arena-dim">
          Active scenario
        </p>
        <Activity
          className={cn(
            "h-3.5 w-3.5",
            connectionStatus === "online"
              ? "text-arena-green"
              : connectionStatus === "offline"
                ? "text-arena-red"
                : "text-arena-amber",
          )}
        />
      </div>
      <div>
        <p className="truncate text-sm font-semibold text-arena-text" title={name}>
          {name}
        </p>
        <p className="mt-0.5 font-mono text-[11px] text-arena-dim">{scenarioId}</p>
      </div>
      <div className="flex flex-wrap items-center gap-1.5">
        <Badge tone="accent">{humanizeKey(status)}</Badge>
        {scenario?.difficulty ? (
          <Badge tone="neutral">{humanizeKey(scenario.difficulty)}</Badge>
        ) : null}
      </div>
    </div>
  );
}

export function SidebarContent({ onNavigate }: { onNavigate?: () => void }) {
  const { session, logout } = useAuth();

  return (
    <div className="flex h-full flex-col gap-6 p-4">
      <Brand />
      <div className="flex-1 space-y-6">
        <div>
          <p className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-[0.2em] text-arena-dim">
            Workspace
          </p>
          <NavItems onNavigate={onNavigate} />
        </div>
        <ScenarioSummary />
      </div>
      <div className="rounded-lg border border-arena-border-soft bg-arena-panel-2/60 p-3 text-[11px] leading-5 text-arena-dim">
        <p className="flex items-center gap-2 font-medium text-arena-muted">
          <ShieldCheck className="h-3.5 w-3.5 text-arena-accent" />
          Backend-authoritative scoring
        </p>
        <p className="mt-1">
          Answers are verified and scored by the SOC Arena API. This console never
          computes correctness locally.
        </p>
      </div>
      <div className="flex items-center gap-2.5 border-t border-arena-border-soft pt-3">
        <span className="grid h-8 w-8 shrink-0 place-items-center rounded-lg border border-arena-border bg-arena-panel-2 text-arena-accent">
          <UserRound className="h-4 w-4" />
        </span>
        <div className="min-w-0 flex-1">
          <p className="truncate text-xs font-medium text-arena-text">
            {session?.teamName ?? "Participant"}
          </p>
          <p className="truncate font-mono text-[10px] text-arena-dim">
            {session?.participantId ?? "not signed in"}
          </p>
        </div>
        <button
          type="button"
          onClick={logout}
          className="grid h-8 w-8 shrink-0 place-items-center rounded-lg border border-arena-border bg-arena-panel-2 text-arena-dim transition-colors hover:border-arena-red/35 hover:text-arena-red focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-arena-accent/40"
          aria-label="Sign out"
          title="Sign out"
        >
          <LogOut className="h-3.5 w-3.5" />
        </button>
      </div>
    </div>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();

  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!mobileOpen) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setMobileOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [mobileOpen]);

  return (
    <div className="flex min-h-screen">
      <aside className="hidden w-64 shrink-0 border-r border-arena-border-soft bg-arena-panel/60 lg:block">
        <div className="sticky top-0 h-screen">
          <SidebarContent />
        </div>
      </aside>

      {mobileOpen ? (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true">
          <button
            type="button"
            aria-label="Close navigation"
            className="absolute inset-0 bg-black/70 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <div className="drawer-enter absolute inset-y-0 left-0 w-72 border-r border-arena-border bg-arena-panel shadow-2xl">
            <button
              type="button"
              className="absolute right-3 top-3 grid h-8 w-8 place-items-center rounded-lg border border-arena-border bg-arena-panel-2 text-arena-muted hover:text-arena-text"
              onClick={() => setMobileOpen(false)}
              aria-label="Close navigation"
            >
              <X className="h-4 w-4" />
            </button>
            <SidebarContent onNavigate={() => setMobileOpen(false)} />
          </div>
        </div>
      ) : null}

      <div className="flex min-w-0 flex-1 flex-col">
        <button
          type="button"
          className="fixed bottom-5 right-5 z-40 grid h-11 w-11 place-items-center rounded-full border border-arena-border bg-arena-panel-2 text-arena-text shadow-lg lg:hidden"
          onClick={() => setMobileOpen(true)}
          aria-label="Open navigation"
        >
          <Menu className="h-5 w-5" />
        </button>
        {children}
      </div>
    </div>
  );
}
