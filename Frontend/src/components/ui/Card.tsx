import type { ReactNode } from "react";

import { cn } from "@/lib/cn";

export function Card({
  children,
  className,
  as: Component = "section",
}: {
  children: ReactNode;
  className?: string;
  as?: "section" | "div" | "article";
}) {
  return <Component className={cn("panel", className)}>{children}</Component>;
}

export function CardHeader({
  title,
  description,
  action,
  icon,
  className,
  dense = false,
}: {
  title: ReactNode;
  description?: ReactNode;
  action?: ReactNode;
  icon?: ReactNode;
  className?: string;
  dense?: boolean;
}) {
  return (
    <div
      className={cn(
        "flex flex-wrap items-start justify-between gap-3 border-b border-arena-border-soft",
        dense ? "px-3 py-1.5" : "px-5 py-4",
        className,
      )}
    >
      <div className={cn("flex min-w-0 items-start", dense ? "gap-2" : "gap-3")}>
        {icon ? (
          <span
            className={cn(
              "grid shrink-0 place-items-center border border-arena-border bg-arena-panel-2 text-arena-accent",
              dense
                ? "h-6 w-6 rounded-md"
                : "mt-0.5 h-8 w-8 rounded-lg",
            )}
          >
            {icon}
          </span>
        ) : null}
        <div className="min-w-0">
          <h2 className="text-sm font-semibold tracking-tight text-arena-text">
            {title}
          </h2>
          {description ? (
            <p className="mt-1 text-xs leading-5 text-arena-muted">
              {description}
            </p>
          ) : null}
        </div>
      </div>
      {action ? <div className="flex shrink-0 items-center gap-2">{action}</div> : null}
    </div>
  );
}
