import { useState } from "react";
import type { ReactNode } from "react";
import {
  Clock3,
  CloudOff,
  Radio,
  RefreshCw,
  Wifi,
  WifiOff,
} from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader } from "@/components/ui/Card";
import { useArena } from "@/app/providers/arena-context";
import { API_BASE_URL } from "@/lib/config";

const STREAM_COPY = {
  connecting: { label: "Connecting", tone: "warning" as const },
  open: { label: "Live stream", tone: "success" as const },
  reconnecting: { label: "Polling fallback", tone: "warning" as const },
  closed: { label: "Polling only", tone: "neutral" as const },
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

function StatusRow({
  label,
  children,
}: {
  label: string;
  children: ReactNode;
}) {
  return (
    <div className="flex items-center justify-between gap-3 border-b border-arena-border-soft pb-2.5 last:border-0 last:pb-0">
      <span className="text-[11px] text-arena-dim">{label}</span>
      <span className="flex items-center gap-1.5 text-[11px] text-arena-muted">
        {children}
      </span>
    </div>
  );
}

export function ConnectionStatusPanel() {
  const {
    connectionStatus,
    connectionError,
    lastSyncedAt,
    streamStatus,
    refreshAll,
  } = useArena();
  const [refreshing, setRefreshing] = useState(false);
  const stream = STREAM_COPY[streamStatus];
  const online = connectionStatus === "online";

  async function handleRefresh() {
    setRefreshing(true);
    try {
      await refreshAll(true);
    } finally {
      setRefreshing(false);
    }
  }

  return (
    <Card>
      <CardHeader
        title="Connection status"
        icon={<Wifi className="h-4 w-4" />}
        action={
          <Button
            variant="ghost"
            size="sm"
            onClick={() => void handleRefresh()}
            loading={refreshing}
            icon={
              !refreshing ? <RefreshCw className="h-3.5 w-3.5" /> : undefined
            }
            aria-label="Refresh connection status"
            title="Refresh connection status"
          />
        }
      />

      <div className="space-y-2.5 p-4">
        <StatusRow label="API">
          <Badge tone={online ? "success" : connectionStatus === "connecting" ? "warning" : "danger"}>
            {online ? (
              <Wifi className="mr-1 h-3 w-3" />
            ) : (
              <WifiOff className="mr-1 h-3 w-3" />
            )}
            {online ? "Online" : connectionStatus === "connecting" ? "Connecting" : "Offline"}
          </Badge>
        </StatusRow>

        <StatusRow label="Live stream">
          <Badge tone={stream.tone}>
            <Radio className="mr-1 h-3 w-3" />
            {stream.label}
          </Badge>
        </StatusRow>

        <StatusRow label="Last sync">
          <Clock3 className="h-3 w-3 text-arena-accent" />
          {relativeTime(lastSyncedAt)}
        </StatusRow>

        <div className="rounded-lg border border-arena-border-soft bg-arena-bg/45 px-2.5 py-2 text-[10px] leading-4 text-arena-dim">
          API base URL:{" "}
          <code className="break-all font-mono text-arena-muted">{API_BASE_URL}</code>
        </div>

        {!online ? (
          <div
            role="alert"
            className="flex items-start gap-2 rounded-lg border border-arena-red/25 bg-arena-red/5 px-2.5 py-2 text-[10px] leading-4 text-arena-red"
          >
            <CloudOff className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            <span>
              {connectionError ??
                "The console cannot reach the backend. Explicit errors are shown instead of fallback data."}
            </span>
          </div>
        ) : null}
      </div>
    </Card>
  );
}
