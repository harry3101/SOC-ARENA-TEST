import { useCallback, useEffect, useState } from "react";

import { ADMIN_TEAM_STORAGE_KEY } from "@/lib/config";
import {
  addAdminTeamMember,
  listAdminTeam,
  setAdminTeamRole,
  setAdminTeamStatus,
} from "@/features/ops/services/adminTeamService";
import type {
  AdminRole,
  AdminTeamMember,
  AdminTeamMemberInput,
  AdminTeamStatus,
} from "@/features/ops/types";

export interface AdminTeamController {
  members: AdminTeamMember[];
  addMember: (input: AdminTeamMemberInput) => void;
  changeRole: (id: string, role: AdminRole) => void;
  changeStatus: (id: string, status: AdminTeamStatus) => void;
}

/** Local roster state with cross-tab storage sync. */
export function useAdminTeam(): AdminTeamController {
  const [members, setMembers] = useState<AdminTeamMember[]>(() =>
    listAdminTeam(),
  );

  useEffect(() => {
    const handleStorage = (event: StorageEvent) => {
      if (event.key === ADMIN_TEAM_STORAGE_KEY) {
        setMembers(listAdminTeam());
      }
    };
    window.addEventListener("storage", handleStorage);
    return () => window.removeEventListener("storage", handleStorage);
  }, []);

  const addMember = useCallback((input: AdminTeamMemberInput) => {
    setMembers(addAdminTeamMember(input));
  }, []);

  const changeRole = useCallback((id: string, role: AdminRole) => {
    setMembers(setAdminTeamRole(id, role));
  }, []);

  const changeStatus = useCallback((id: string, status: AdminTeamStatus) => {
    setMembers(setAdminTeamStatus(id, status));
  }, []);

  return { members, addMember, changeRole, changeStatus };
}
