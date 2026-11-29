import { ADMIN_TEAM_STORAGE_KEY } from "@/lib/config";
import type {
  AdminRole,
  AdminTeamMember,
  AdminTeamMemberInput,
  AdminTeamStatus,
} from "@/features/ops/types";

/**
 * Local admin/support roster service.
 *
 * The FastAPI backend does not expose an admin-team or auth endpoint yet, so
 * these functions keep the same shape a future API service would use. Replace
 * the localStorage reads/writes with apiGet/apiPost calls when endpoints exist;
 * the ManageTeamPanel and useAdminTeam hook need no changes.
 */

const SEED_MEMBER: AdminTeamMember = {
  id: "local-super-admin",
  name: "Arena Command",
  handle: "ops-command",
  email: "ops@soc-arena.local",
  role: "SUPER_ADMIN",
  status: "ACTIVE",
  createdAt: "2026-01-01T00:00:00.000Z",
};

function isMember(value: unknown): value is AdminTeamMember {
  if (!value || typeof value !== "object") return false;
  const record = value as Record<string, unknown>;
  return (
    typeof record.id === "string" &&
    typeof record.name === "string" &&
    typeof record.handle === "string" &&
    typeof record.email === "string" &&
    typeof record.role === "string" &&
    typeof record.status === "string"
  );
}

function readMembers(): AdminTeamMember[] {
  try {
    const raw = window.localStorage.getItem(ADMIN_TEAM_STORAGE_KEY);
    if (!raw) return [SEED_MEMBER];
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [SEED_MEMBER];
    const members = parsed.filter(isMember);
    return members.length > 0 ? members : [SEED_MEMBER];
  } catch {
    return [SEED_MEMBER];
  }
}

function writeMembers(members: AdminTeamMember[]): AdminTeamMember[] {
  try {
    window.localStorage.setItem(
      ADMIN_TEAM_STORAGE_KEY,
      JSON.stringify(members),
    );
  } catch {
    // Storage can be blocked; the in-memory hook state still works.
  }
  return members;
}

function makeId(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `admin-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

export function listAdminTeam(): AdminTeamMember[] {
  return readMembers();
}

export function addAdminTeamMember(
  input: AdminTeamMemberInput,
): AdminTeamMember[] {
  const member: AdminTeamMember = {
    id: makeId(),
    name: input.name.trim(),
    handle: input.handle.trim(),
    email: input.email.trim(),
    role: input.role,
    status: "ACTIVE",
    createdAt: new Date().toISOString(),
  };
  return writeMembers([...readMembers(), member]);
}

export function setAdminTeamRole(
  id: string,
  role: AdminRole,
): AdminTeamMember[] {
  return writeMembers(
    readMembers().map((member) =>
      member.id === id ? { ...member, role } : member,
    ),
  );
}

export function setAdminTeamStatus(
  id: string,
  status: AdminTeamStatus,
): AdminTeamMember[] {
  return writeMembers(
    readMembers().map((member) =>
      member.id === id ? { ...member, status } : member,
    ),
  );
}
