import { useEffect, useRef } from "react";
import { RefreshCw, ScrollText, TerminalSquare } from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader } from "@/components/ui/Card";
import { formatTime, humanizeKey } from "@/lib/format";
import type { SupportLogs } from "@/types/api";

export function SupportLogCard({
  logs,
  loading,
  error,
  onRefresh,
}: {
  logs: SupportLogs | null;
  loading: boolean;
  error: string | null;
  onRefresh: () => void;
}) {
  const preRef = useRef<HTMLPreElement | null>(null);

  useEffect(() => {
    const element = preRef.current;
    if (element) element.scrollTop = element.scrollHeight;
  }, [logs?.updatedAt, logs?.lines.length]);

  const lineCount = logs?.lines.length ?? 0;

  return (
    <Card>
      <CardHeader
        title="Attacker & log generator output"
        description="Live tail of the synthetic process launched by the support runbook"
        icon={<TerminalSquare className="h-4 w-4" />}
        action={
          <div className="flex items-center gap-2">
            <Badge tone={logs?.attacker.running ? "success" : "neutral"}>
              {logs?.attacker.running
                ? `Running · ${lineCount} lines`
                : humanizeKey(logs?.attacker.status ?? "idle")}
            </Badge>
            <Button
              variant="ghost"
              size="sm"
              onClick={onRefresh}
              loading={loading}
              icon={!loading ? <RefreshCw className="h-3.5 w-3.5" /> : undefined}
            >
              Tail
            </Button>
          </div>
        }
      />

      {error ? (
        <p className="border-b border-arena-amber/20 bg-arena-amber/5 px-4 py-2 text-[11px] text-arena-amber">
          Log tail failed: {error}
        </p>
      ) : null}

      <div className="p-4">
        {logs?.available && lineCount > 0 ? (
          <pre
            ref={preRef}
            className="max-h-[320px] min-h-[160px] overflow-auto rounded-lg border border-arena-border-soft bg-[#040810] p-3 font-mono text-[11px] leading-5 text-arena-muted"
          >
            {logs.lines.join("\n")}
          </pre>
        ) : (
          <div className="flex min-h-[160px] flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-arena-border-soft bg-arena-bg/40 px-4 py-8 text-center">
            <ScrollText className="h-6 w-6 text-arena-dim" />
            <p className="text-xs font-medium text-arena-muted">
              No attacker output yet
            </p>
            <p className="max-w-md text-[11px] leading-5 text-arena-dim">
              Run a phase to launch the synthetic attacker. Its stdout and
              stderr are captured here from the backend-configured log file.
            </p>
          </div>
        )}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-arena-border-soft px-4 py-2.5 text-[10px] text-arena-dim">
        <span className="truncate font-mono" title={logs?.logPath}>
          {logs?.logPath ?? "Log path not reported"}
        </span>
        <span>
          Updated {logs?.updatedAt ? formatTime(logs.updatedAt) : "—"}
        </span>
      </div>
    </Card>
  );
}
