import { useEffect, type ReactNode } from "react";

import { useAuth } from "@/app/providers/auth-context";
import { getAccessToken } from "@/features/auth/services/authService";
import { LoginScreen } from "@/features/auth/components/LoginScreen";

export function AuthGate({ children }: { children: ReactNode }) {
  const { isAuthenticated, logout } = useAuth();

  useEffect(() => {
    if (isAuthenticated && !getAccessToken()) {
      logout();
    }
  }, [isAuthenticated, logout]);

  if (!isAuthenticated || !getAccessToken()) {
    return <LoginScreen />;
  }

  return <>{children}</>;
}
