import { AlertTriangle, RefreshCw } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/Button";
import { useArena } from "@/app/providers/arena-context";
import { API_BASE_URL } from "@/lib/config";

export function ConnectionBanner() {
  const { connectionStatus, connectionError, refreshAll } = useArena();
  const [retrying, setRetrying] = useState(false);

  if (connectionStatus === "online") return null;

  if (connectionStatus === "connecting") {
    return (
      <div className="border-b border-arena-border-soft bg-arena-panel-2/60 px-4 py-2 text-xs text-arena-muted sm:px-6">
        <span className="mr-2 inline-block h-2 w-2 animate-pulse rounded-full bg-arena-amber align-middle" />
        Connecting to the SOC Arena API at{" "}
        <code className="font-mono text-arena-text">{API_BASE_URL}</code>…
      </div>
    );
  }

  async function handleRetry() {
    setRetrying(true);
    try {
      await refreshAll(true);
    } finally {
      setRetrying(false);
    }
  }

  return (
    <div
      role="alert"
      className="flex flex-wrap items-start gap-3 border-b border-arena-red/30 bg-arena-red/10 px-4 py-3 sm:px-6"
    >
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-arena-red" />
      <div className="min-w-0 flex-1">
        <p className="text-sm font-semibold text-arena-red">Backend unavailable</p>
        <p className="mt-0.5 break-words text-xs leading-5 text-arena-muted">
          {connectionError ??
            "The SOC Arena API could not be reached. No local substitute data will be shown."}
        </p>
        <p className="mt-1 text-[11px] text-arena-dim">
          API base URL: <code className="font-mono">{API_BASE_URL}</code>
        </p>
      </div>
      <Button
        variant="secondary"
        size="sm"
        onClick={handleRetry}
        loading={retrying}
        icon={!retrying ? <RefreshCw className="h-3.5 w-3.5" /> : undefined}
      >
        Retry connection
      </Button>
    </div>
  );
}
