export { LoginScreen } from "@/features/auth/components/LoginScreen";
export {
  clearAuthSession,
  getAccessToken,
  loginWithPassword,
  normalizeParticipantId,
  persistAuthSession,
  persistParticipantId,
  readAuthSession,
  readStoredParticipantId,
  registerAccount,
  validateLoginCredentials,
} from "@/features/auth/services/authService";
export type {
  AuthSession,
  AuthUser,
  LoginCredentials,
  LoginResult,
  RegisterCredentials,
} from "@/features/auth/services/authService";
