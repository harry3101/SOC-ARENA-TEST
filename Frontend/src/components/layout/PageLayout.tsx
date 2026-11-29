import type { ReactNode } from "react";

import { ConnectionBanner } from "@/components/layout/ConnectionBanner";
import { Header } from "@/components/layout/Header";
import { cn } from "@/lib/cn";

export function PageLayout({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div className="flex min-h-screen flex-1 flex-col">
      <Header />
      <ConnectionBanner />
      <main className={cn("flex-1 px-4 py-5 sm:px-6 sm:py-6", className)}>
        <div className="mx-auto w-full max-w-[1500px]">{children}</div>
      </main>
      <footer className="border-t border-arena-border-soft px-4 py-4 text-[11px] text-arena-dim sm:px-6">
        <div className="mx-auto flex w-full max-w-[1500px] flex-wrap items-center justify-between gap-2">
          <span>SOC Arena · Analyst &amp; support console</span>
          <span>Answers and scoring are verified by the backend API.</span>
        </div>
      </footer>
    </div>
  );
}
