import type { ReactNode } from "react";
import { AlertTriangle, Inbox, RefreshCw } from "lucide-react";
import { Loader2 } from "lucide-react";

import { cn } from "@/lib/cn";
import { Button } from "@/components/ui/Button";

export function Spinner({ className }: { className?: string }) {
  return <Loader2 className={cn("h-5 w-5 animate-spin text-arena-accent", className)} />;
}

export function LoadingBlock({
  label = "Loading…",
  className,
}: {
  label?: string;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex min-h-40 flex-col items-center justify-center gap-3 text-sm text-arena-muted",
        className,
      )}
      role="status"
    >
      <Spinner />
      <span>{label}</span>
    </div>
  );
}

export function SkeletonRows({
  rows = 6,
  className,
}: {
  rows?: number;
  className?: string;
}) {
  return (
    <div className={cn("space-y-2 p-4", className)} aria-hidden="true">
      {Array.from({ length: rows }, (_, index) => (
        <div key={index} className="skeleton h-9 rounded-md" />
      ))}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  icon,
  action,
  className,
}: {
  title: string;
  description: string;
  icon?: ReactNode;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex min-h-48 flex-col items-center justify-center gap-3 px-6 py-10 text-center",
        className,
      )}
    >
      <span className="grid h-11 w-11 place-items-center rounded-xl border border-arena-border bg-arena-panel-2 text-arena-dim">
        {icon ?? <Inbox className="h-5 w-5" />}
      </span>
      <div>
        <h3 className="text-sm font-semibold text-arena-text">{title}</h3>
        <p className="mx-auto mt-1 max-w-md text-xs leading-5 text-arena-muted">
          {description}
        </p>
      </div>
      {action}
    </div>
  );
}

export function ErrorState({
  title = "Something went wrong",
  message,
  onRetry,
  retryLabel = "Retry",
  className,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
  retryLabel?: string;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex min-h-44 flex-col items-center justify-center gap-3 px-6 py-10 text-center",
        className,
      )}
      role="alert"
    >
      <span className="grid h-11 w-11 place-items-center rounded-xl border border-arena-red/30 bg-arena-red/10 text-arena-red">
        <AlertTriangle className="h-5 w-5" />
      </span>
      <div>
        <h3 className="text-sm font-semibold text-arena-text">{title}</h3>
        <p className="mx-auto mt-1 max-w-xl text-xs leading-5 text-arena-muted">
          {message}
        </p>
      </div>
      {onRetry ? (
        <Button
          variant="secondary"
          size="sm"
          onClick={onRetry}
          icon={<RefreshCw className="h-3.5 w-3.5" />}
        >
          {retryLabel}
        </Button>
      ) : null}
    </div>
  );
}
