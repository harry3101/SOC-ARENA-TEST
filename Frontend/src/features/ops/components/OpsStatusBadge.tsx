import type { ReactNode } from "react";

import { cn } from "@/lib/cn";

export function OpsStatusBadge({
  children,
  className,
  dot,
  title,
}: {
  children: ReactNode;
  className?: string;
  dot?: string;
  title?: string;
}) {
  return (
    <span
      title={title}
      className={cn(
        "inline-flex items-center gap-1.5 rounded border px-1.5 py-0.5 font-mono text-[9px] font-bold uppercase tracking-[0.1em]",
        className,
      )}
    >
      {dot ? <span className={cn("h-1.5 w-1.5 rounded-full", dot)} /> : null}
      {children}
    </span>
  );
}
