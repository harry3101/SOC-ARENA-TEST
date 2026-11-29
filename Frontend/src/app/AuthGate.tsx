import type { ReactNode } from "react";

import { useAuth } from "@/app/providers/auth-context";
import { LoginScreen } from "@/features/auth/components/LoginScreen";

export function AuthGate({ children }: { children: ReactNode }) {
  const { isAuthenticated } = useAuth();

  if (!isAuthenticated) {
    return <LoginScreen />;
  }

  return <>{children}</>;
}
