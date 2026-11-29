import { Suspense, useEffect } from "react";
import { Outlet } from "react-router-dom";

import { AppShell } from "@/components/layout/AppShell";
import { PageLayout } from "@/components/layout/PageLayout";
import { LoadingBlock } from "@/components/ui/Feedback";
import { useArena } from "@/app/providers/arena-context";
import { useAuth } from "@/app/providers/auth-context";

export function AppLayout() {
  const { session } = useAuth();
  const { participantId, setParticipantId } = useArena();

  // The login flow persists the participant ID before mounting ArenaProvider.
  // This also keeps a cross-tab login/session change in sync.
  useEffect(() => {
    if (session && session.participantId !== participantId) {
      setParticipantId(session.participantId);
    }
  }, [participantId, session, setParticipantId]);

  return (
    <AppShell>
      <PageLayout>
        <Suspense
          fallback={
            <div className="panel">
              <LoadingBlock label="Loading view…" />
            </div>
          }
        >
          <Outlet />
        </Suspense>
      </PageLayout>
    </AppShell>
  );
}
