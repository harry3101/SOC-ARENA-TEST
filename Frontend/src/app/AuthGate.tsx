import { useEffect, type ReactNode } from "react";

import { useAuth } from "@/app/providers/auth-context";
import { useOps } from "@/app/providers/ops-context";
import { getAccessToken } from "@/features/auth/services/authService";
import { FinishPage } from "@/features/auth/components/FinishPage";
import { LoginScreen } from "@/features/auth/components/LoginScreen";
import { WelcomePage } from "@/features/auth/components/WelcomePage";

function readTokenEpoch(token: string | null): number {
  if (!token) return 0;
  try {
    const parts = token.split(".");
    if (parts.length !== 3) return 0;
    const base64 = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    const padded = base64 + "=".repeat((4 - (base64.length % 4)) % 4);
    const payload = JSON.parse(window.atob(padded)) as { epoch?: unknown };
    return typeof payload.epoch === "number" && Number.isFinite(payload.epoch)
      ? Math.floor(payload.epoch)
      : 0;
  } catch {
    return 0;
  }
}

export function AuthGate({ children }: { children: ReactNode }) {
  const { isAuthenticated, logout } = useAuth();
  const { state, welcomeGateActive, finishGateActive } = useOps();
  const requiredEpoch = state.sessionEpoch ?? 2;
  const token = getAccessToken();
  const tokenInvalidated =
    isAuthenticated && (!token || readTokenEpoch(token) < requiredEpoch);

  useEffect(() => {
    if (tokenInvalidated) {
      logout();
    }
  }, [logout, tokenInvalidated]);

  // Event-ended screen takes highest priority across all participant sessions.
  if (finishGateActive) {
    return <FinishPage />;
  }

  // Pre-event gate blocks both unauthenticated visitors and stale JWT sessions
  // until the countdown expires or Operations Command closes the welcome page.
  if (welcomeGateActive) {
    return <WelcomePage />;
  }

  if (!isAuthenticated || !token || tokenInvalidated) {
    return <LoginScreen />;
  }

  return <>{children}</>;
}
