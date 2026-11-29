import { Suspense, useEffect } from "react";
import { Outlet } from "react-router-dom";

import { AuthGate } from "@/app/AuthGate";
import { ArenaProvider } from "@/app/providers/ArenaProvider";
import { AuthProvider } from "@/app/providers/AuthProvider";
import { CelebrationProvider } from "@/app/providers/CelebrationProvider";
import { useArena } from "@/app/providers/arena-context";
import { useAuth } from "@/app/providers/auth-context";

function ParticipantShell() {
  const { session } = useAuth();
  const { participantId, setParticipantId } = useArena();

  // The login flow persists the participant ID before ArenaProvider mounts.
  // Keep a cross-tab login/session change in sync as well.
  useEffect(() => {
    if (session && session.participantId !== participantId) {
      setParticipantId(session.participantId);
    }
  }, [participantId, session, setParticipantId]);

  return (
    <Suspense
      fallback={
        <div className="grid h-screen place-items-center bg-soc-bg">
          <div className="flex flex-col items-center gap-3 font-mono text-[11px] uppercase tracking-[0.2em] text-soc-dim">
            <span className="h-6 w-6 animate-spin rounded-full border-2 border-soc-border border-t-soc-cyan" />
            Loading analyst console…
          </div>
        </div>
      }
    >
      <Outlet />
    </Suspense>
  );
}

/**
 * Participant-only route shell. It intentionally excludes the admin/support
 * navigation and the legacy shell so the console owns the full viewport.
 */
export function ParticipantLayout() {
  return (
    <AuthProvider>
      <AuthGate>
        <ArenaProvider>
          <CelebrationProvider>
            <ParticipantShell />
          </CelebrationProvider>
        </ArenaProvider>
      </AuthGate>
    </AuthProvider>
  );
}
