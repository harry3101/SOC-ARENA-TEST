import { useState } from "react";
import { useLocation } from "react-router-dom";
import {
  CloudOff,
  LogOut,
  RefreshCw,
  UserRound,
  Volume2,
  VolumeX,
  Wifi,
} from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { useArena } from "@/app/providers/arena-context";
import { useAuth } from "@/app/providers/auth-context";
import { useCelebration } from "@/app/providers/celebration-context";
import { cn } from "@/lib/cn";

const ROUTE_META: Record<string, { title: string; subtitle: string }> = {
  "/": {
    title: "Home",
    subtitle: "Questions, storyline, and live logs",
  },
  "/dashboard": {
    title: "Mission Control",
    subtitle: "Full scenario overview, scoring, and telemetry",
  },
  "/events": {
    title: "Event Explorer",
    subtitle: "Search, filter, and inspect scenario telemetry",
  },
  "/investigation": {
    title: "Investigation",
    subtitle: "Answer verification and staged hints",
  },
  "/support": {
    title: "Support Console",
    subtitle: "One-button orchestration, participants, and operations",
  },
};

function relativeTime(value: Date | null): string {
  if (!value) return "Not synced yet";
  const seconds = Math.max(0, Math.round((Date.now() - value.getTime()) / 1000));
  if (seconds < 10) return "Synced just now";
  if (seconds < 60) return `Synced ${seconds}s ago`;
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `Synced ${minutes}m ago`;
  return `Synced at ${value.toLocaleTimeString("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
  })}`;
}

export function Header() {
  const { pathname } = useLocation();
  const {
    connectionStatus,
    lastSyncedAt,
    refreshAll,
    refreshScenario,
    refreshQuestions,
    refreshProgress,
    ensureEvents,
  } = useArena();
  const { session, logout } = useAuth();
  const { soundEnabled, toggleSound } = useCelebration();
  const [refreshing, setRefreshing] = useState(false);

  const meta = ROUTE_META[pathname] ?? {
    title: "SOC Arena",
    subtitle: "Analyst console",
  };

  async function handleRefresh() {
    setRefreshing(true);
    try {
      if (pathname === "/events") {
        await ensureEvents(true);
      } else if (pathname === "/investigation") {
        await Promise.allSettled([
          refreshScenario(true),
          refreshQuestions(true),
          refreshProgress(true),
        ]);
      } else if (pathname === "/support") {
        window.dispatchEvent(new Event("soc-arena:support-refresh"));
      } else if (pathname === "/") {
        await Promise.allSettled([refreshAll(true), ensureEvents(true)]);
      } else {
        await refreshAll(true);
      }
    } finally {
      setRefreshing(false);
    }
  }

  return (
    <header className="sticky top-0 z-30 border-b border-arena-border-soft bg-arena-bg/85 backdrop-blur-md">
      <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3.5 sm:px-6">
        <div className="min-w-0 pl-0">
          <p className="text-[10px] font-semibold uppercase tracking-[0.22em] text-arena-dim">
            SOC Arena / {meta.title}
          </p>
          <h1 className="mt-0.5 truncate text-lg font-semibold tracking-tight text-arena-text">
            {meta.title}
          </h1>
          <p className="truncate text-xs text-arena-muted">{meta.subtitle}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="hidden items-center gap-2 rounded-lg border border-arena-border bg-arena-panel-2 px-2.5 py-1.5 sm:flex">
            <UserRound className="h-3.5 w-3.5 shrink-0 text-arena-accent" />
            <div className="min-w-0">
              <p className="max-w-[10rem] truncate text-xs font-medium text-arena-text">
                {session?.teamName ?? "Participant"}
              </p>
              <p className="max-w-[10rem] truncate font-mono text-[10px] text-arena-dim">
                {session?.participantId ?? "not signed in"}
              </p>
            </div>
          </div>
          <div className="hidden text-right md:block">
            <p className="text-[11px] text-arena-muted">{relativeTime(lastSyncedAt)}</p>
            <p className="text-[10px] uppercase tracking-[0.16em] text-arena-dim">
              API status
            </p>
          </div>
          <Button
            variant="ghost"
            size="sm"
            onClick={toggleSound}
            aria-pressed={soundEnabled}
            aria-label={soundEnabled ? "Mute celebration sound" : "Enable celebration sound"}
            title={soundEnabled ? "Celebration sound on" : "Celebration sound off"}
            icon={
              soundEnabled ? (
                <Volume2 className="h-3.5 w-3.5" />
              ) : (
                <VolumeX className="h-3.5 w-3.5" />
              )
            }
          />
          <Badge
            tone={
              connectionStatus === "online"
                ? "success"
                : connectionStatus === "offline"
                  ? "danger"
                  : "warning"
            }
            className="gap-1.5"
          >
            {connectionStatus === "online" ? (
              <Wifi className="h-3 w-3" />
            ) : (
              <CloudOff className="h-3 w-3" />
            )}
            {connectionStatus === "online"
              ? "Connected"
              : connectionStatus === "offline"
                ? "Disconnected"
                : "Connecting"}
          </Badge>
          <Button
            variant="secondary"
            size="sm"
            onClick={handleRefresh}
            loading={refreshing}
            icon={!refreshing ? <RefreshCw className={cn("h-3.5 w-3.5")} /> : undefined}
            aria-label="Refresh data"
          >
            <span className="hidden sm:inline">Refresh</span>
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={logout}
            aria-label="Sign out"
            title="Sign out"
            icon={<LogOut className="h-3.5 w-3.5" />}
          />
        </div>
      </div>
    </header>
  );
}
