import { useEffect, type ReactNode } from "react";

import { useAuth } from "@/app/providers/auth-context";
import { useOps } from "@/app/providers/ops-context";
import { getAccessToken } from "@/features/auth/services/authService";
import { FinishPage } from "@/features/auth/components/FinishPage";
import { LoginScreen } from "@/features/auth/components/LoginScreen";
import { WelcomePage } from "@/features/auth/components/WelcomePage";

export function AuthGate({ children }: { children: ReactNode }) {
  const { isAuthenticated, logout } = useAuth();
  const { welcomeGateActive, finishGateActive } = useOps();

  useEffect(() => {
    if (isAuthenticated && !getAccessToken()) {
      logout();
    }
  }, [isAuthenticated, logout]);

  // Event-ended screen takes highest priority across all participant sessions.
  if (finishGateActive) {
    return <FinishPage />;
  }

  // Pre-event gate blocks both unauthenticated visitors and stale JWT sessions
  // until the countdown expires or Operations Command closes the welcome page.
  if (welcomeGateActive) {
    return <WelcomePage />;
  }

  if (!isAuthenticated || !getAccessToken()) {
    return <LoginScreen />;
  }

  return <>{children}</>;
}
