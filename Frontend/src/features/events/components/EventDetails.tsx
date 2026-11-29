import { useEffect, useMemo, useState } from "react";
import {
  Check,
  ClipboardCopy,
  Code2,
  ListTree,
  ShieldCheck,
  X,
} from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import type { EventRecord } from "@/types/api";
import { cn } from "@/lib/cn";
import { formatTimestamp, humanizeKey } from "@/lib/format";
import { sanitizeRecord } from "@/lib/sanitize";

function valueToText(value: unknown): string | null {
  if (value === null || value === undefined) return null;
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  return null;
}

function EntryValue({ value }: { value: unknown }) {
  const text = valueToText(value);
  if (text !== null) {
    return (
      <p className="break-words font-mono text-[11.5px] leading-5 text-arena-text">
        {text}
      </p>
    );
  }

  return (
    <pre className="max-h-56 overflow-auto rounded-md border border-arena-border-soft bg-[#05080e] p-2.5 font-mono text-[11px] leading-5 text-arena-muted">
      {JSON.stringify(value, null, 2)}
    </pre>
  );
}

export function EventDetails({
  event,
  onClose,
}: {
  event: EventRecord | null;
  onClose: () => void;
}) {
  const [tab, setTab] = useState<"structured" | "raw">("structured");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    setTab("structured");
    setCopied(false);
  }, [event?.id]);

  useEffect(() => {
    if (!event) return;
    const onKeyDown = (keyboardEvent: KeyboardEvent) => {
      if (keyboardEvent.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [event, onClose]);

  const sanitized = useMemo(
    () => (event ? sanitizeRecord(event.data) : {}),
    [event],
  );

  const entries = useMemo(() => {
    return Object.entries(sanitized)
      .filter(([, value]) => value !== null && value !== undefined && value !== "")
      .sort(([left], [right]) => left.localeCompare(right));
  }, [sanitized]);

  const rawJson = useMemo(() => JSON.stringify(sanitized, null, 2), [sanitized]);

  if (!event) return null;

  async function copyRaw() {
    try {
      await navigator.clipboard.writeText(rawJson);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      setCopied(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50" role="dialog" aria-modal="true">
      <button
        type="button"
        aria-label="Close event details"
        className="absolute inset-0 bg-black/70 backdrop-blur-sm"
        onClick={onClose}
      />
      <aside className="drawer-enter absolute inset-y-0 right-0 flex w-full max-w-xl flex-col border-l border-arena-border bg-arena-panel shadow-2xl">
        <div className="flex items-start justify-between gap-3 border-b border-arena-border-soft px-5 py-4">
          <div className="min-w-0">
            <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-arena-dim">
              Event inspection
            </p>
            <h2 className="mt-0.5 truncate font-mono text-sm text-arena-text">
              {event.id}
            </h2>
            <div className="mt-2 flex flex-wrap items-center gap-1.5">
              <Badge tone="info">{event.eventType ?? "unknown event"}</Badge>
              {event.hostname ? <Badge tone="neutral">{event.hostname}</Badge> : null}
              {event.username ? <Badge tone="violet">{event.username}</Badge> : null}
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="grid h-8 w-8 place-items-center rounded-lg border border-arena-border bg-arena-panel-2 text-arena-muted transition-colors hover:text-arena-text"
            aria-label="Close event details"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex items-center justify-between gap-2 border-b border-arena-border-soft px-4 py-2">
          <div className="flex gap-1 rounded-lg border border-arena-border bg-arena-bg/60 p-0.5">
            <button
              type="button"
              onClick={() => setTab("structured")}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors",
                tab === "structured"
                  ? "bg-arena-panel-3 text-arena-text"
                  : "text-arena-muted hover:text-arena-text",
              )}
            >
              <ListTree className="h-3.5 w-3.5" />
              Structured
            </button>
            <button
              type="button"
              onClick={() => setTab("raw")}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors",
                tab === "raw"
                  ? "bg-arena-panel-3 text-arena-text"
                  : "text-arena-muted hover:text-arena-text",
              )}
            >
              <Code2 className="h-3.5 w-3.5" />
              Raw JSON
            </button>
          </div>
          <Button
            variant="ghost"
            size="sm"
            onClick={copyRaw}
            icon={
              copied ? (
                <Check className="h-3.5 w-3.5 text-arena-green" />
              ) : (
                <ClipboardCopy className="h-3.5 w-3.5" />
              )
            }
          >
            {copied ? "Copied" : "Copy"}
          </Button>
        </div>

        <div className="flex-1 overflow-y-auto px-5 py-4">
          {tab === "structured" ? (
            <div className="space-y-4">
              <div className="grid gap-2 sm:grid-cols-2">
                <div className="rounded-lg border border-arena-border-soft bg-arena-bg/40 px-3 py-2">
                  <p className="text-[10px] uppercase tracking-[0.16em] text-arena-dim">
                    Timestamp
                  </p>
                  <p className="mt-0.5 font-mono text-[11.5px] text-arena-text">
                    {formatTimestamp(event.timestamp)}
                  </p>
                </div>
                <div className="rounded-lg border border-arena-border-soft bg-arena-bg/40 px-3 py-2">
                  <p className="text-[10px] uppercase tracking-[0.16em] text-arena-dim">
                    Process
                  </p>
                  <p className="mt-0.5 font-mono text-[11.5px] text-arena-text">
                    {event.processName ?? "—"}
                  </p>
                </div>
              </div>

              <div>
                <h3 className="mb-2 text-[10px] font-semibold uppercase tracking-[0.18em] text-arena-dim">
                  Event fields
                </h3>
                <dl className="divide-y divide-arena-border-soft rounded-lg border border-arena-border-soft">
                  {entries.map(([key, value]) => (
                    <div key={key} className="grid gap-1 px-3 py-2 sm:grid-cols-[180px_1fr]">
                      <dt className="break-words text-[11px] font-medium text-arena-muted">
                        {humanizeKey(key)}
                      </dt>
                      <dd className="min-w-0">
                        <EntryValue value={value} />
                      </dd>
                    </div>
                  ))}
                </dl>
              </div>
            </div>
          ) : (
            <pre className="overflow-auto rounded-lg border border-arena-border-soft bg-[#05080e] p-4 font-mono text-[11.5px] leading-6 text-arena-muted">
              {rawJson}
            </pre>
          )}
        </div>

        <div className="flex items-start gap-2 border-t border-arena-border-soft px-5 py-3 text-[11px] leading-5 text-arena-dim">
          <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-arena-accent" />
          <span>
            Display is sanitized: answer keys, analyst conclusions, suspicion labels,
            and hidden metadata are removed before rendering.
          </span>
        </div>
      </aside>
    </div>
  );
}
