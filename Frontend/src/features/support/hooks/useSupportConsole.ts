import { useCallback, useEffect, useState } from "react";

import { SCENARIO_ID } from "@/lib/config";
import { errorMessage } from "@/services/apiClient";
import {
  getSupportLogs,
  getSupportOverview,
  registerSupportParticipant,
  reinstateSupportParticipant,
  resetSupportParticipant,
  runSupportSimulation,
  stopSupportSimulation,
  terminateSupportParticipant,
} from "@/features/support/services/supportService";
import type {
  LoadStatus,
  SimulationMode,
  SupportLogs,
  SupportOverview,
  SupportParticipant,
} from "@/types/api";

export type SupportActionState = "run" | "stop" | null;

export interface SupportConsoleController {
  overview: SupportOverview | null;
  overviewStatus: LoadStatus;
  overviewError: string | null;
  logs: SupportLogs | null;
  logsLoading: boolean;
  logsError: string | null;
  mode: SimulationMode;
  setMode: (mode: SimulationMode) => void;
  action: SupportActionState;
  actionError: string | null;
  runNotice: string | null;
  participantNotice: string | null;
  participantError: string | null;
  busyKey: string | null;
  registering: boolean;
  loadOverview: (force?: boolean) => Promise<void>;
  loadLogs: () => Promise<void>;
  refresh: () => void;
  handleRun: () => Promise<void>;
  handleStop: () => Promise<void>;
  handleRegister: (participantId: string, displayName: string) => Promise<boolean>;
  terminateParticipant: (participant: SupportParticipant) => void;
  reinstateParticipant: (participant: SupportParticipant) => void;
  resetParticipant: (participant: SupportParticipant) => void;
}

export function useSupportConsole(): SupportConsoleController {
  const [overview, setOverview] = useState<SupportOverview | null>(null);
  const [overviewStatus, setOverviewStatus] = useState<LoadStatus>("idle");
  const [overviewError, setOverviewError] = useState<string | null>(null);

  const [logs, setLogs] = useState<SupportLogs | null>(null);
  const [logsLoading, setLogsLoading] = useState(false);
  const [logsError, setLogsError] = useState<string | null>(null);

  const [mode, setMode] = useState<SimulationMode>("demo");
  const [action, setAction] = useState<SupportActionState>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [runNotice, setRunNotice] = useState<string | null>(null);

  const [participantNotice, setParticipantNotice] = useState<string | null>(null);
  const [participantError, setParticipantError] = useState<string | null>(null);
  const [busyKey, setBusyKey] = useState<string | null>(null);
  const [registering, setRegistering] = useState(false);

  const loadOverview = useCallback(async (force = false) => {
    try {
      if (!force) {
        setOverviewStatus((current) =>
          current === "ready" ? current : "loading",
        );
      }
      setOverviewError(null);
      const next = await getSupportOverview(SCENARIO_ID, force);
      setOverview(next);
      setOverviewStatus("ready");
      if (
        next.simulation &&
        (next.simulation.mode === "demo" || next.simulation.mode === "normal")
      ) {
        setMode(next.simulation.mode);
      }
    } catch (error) {
      setOverviewError(errorMessage(error));
      setOverviewStatus((current) => (current === "ready" ? current : "error"));
    }
  }, []);

  const loadLogs = useCallback(async () => {
    setLogsLoading(true);
    setLogsError(null);
    try {
      setLogs(await getSupportLogs(220, true));
    } catch (error) {
      setLogsError(errorMessage(error));
    } finally {
      setLogsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadOverview(true);
    void loadLogs();
    const interval = window.setInterval(() => {
      if (document.visibilityState === "hidden") return;
      void loadOverview(true);
      void loadLogs();
    }, 4_000);
    return () => window.clearInterval(interval);
  }, [loadOverview, loadLogs]);

  useEffect(() => {
    const handler = () => {
      void loadOverview(true);
      void loadLogs();
    };
    window.addEventListener("soc-arena:support-refresh", handler);
    return () => window.removeEventListener("soc-arena:support-refresh", handler);
  }, [loadOverview, loadLogs]);

  const refresh = useCallback(() => {
    void loadOverview(true);
    void loadLogs();
  }, [loadLogs, loadOverview]);

  const handleRun = useCallback(async () => {
    setAction("run");
    setActionError(null);
    setRunNotice(null);
    try {
      const result = await runSupportSimulation(SCENARIO_ID, mode);
      setOverview(result.overview);
      setOverviewStatus("ready");
      setRunNotice(result.message);
      await loadLogs();
    } catch (error) {
      setActionError(errorMessage(error));
    } finally {
      setAction(null);
    }
  }, [loadLogs, mode]);

  const handleStop = useCallback(async () => {
    setAction("stop");
    setActionError(null);
    setRunNotice(null);
    try {
      const result = await stopSupportSimulation(SCENARIO_ID);
      setOverview(result.overview);
      setOverviewStatus("ready");
      setRunNotice(result.message);
      await loadLogs();
    } catch (error) {
      setActionError(errorMessage(error));
    } finally {
      setAction(null);
    }
  }, [loadLogs]);

  const handleRegister = useCallback(
    async (participantId: string, displayName: string): Promise<boolean> => {
      setRegistering(true);
      setParticipantError(null);
      setParticipantNotice(null);
      try {
        await registerSupportParticipant(participantId, displayName);
        await loadOverview(true);
        setParticipantNotice(`Registered participant "${participantId}".`);
        return true;
      } catch (error) {
        setParticipantError(errorMessage(error));
        return false;
      } finally {
        setRegistering(false);
      }
    },
    [loadOverview],
  );

  const runParticipantAction = useCallback(
    async (
      participant: SupportParticipant,
      label: string,
      request: () => Promise<unknown>,
    ) => {
      setBusyKey(participant.participantId);
      setParticipantError(null);
      setParticipantNotice(null);
      try {
        await request();
        await loadOverview(true);
        setParticipantNotice(`${label} ${participant.displayName}.`);
      } catch (error) {
        setParticipantError(errorMessage(error));
      } finally {
        setBusyKey(null);
      }
    },
    [loadOverview],
  );

  const terminateParticipant = useCallback(
    (participant: SupportParticipant) => {
      void runParticipantAction(participant, "Terminated", () =>
        terminateSupportParticipant(participant.participantId),
      );
    },
    [runParticipantAction],
  );

  const reinstateParticipant = useCallback(
    (participant: SupportParticipant) => {
      void runParticipantAction(participant, "Reinstated", () =>
        reinstateSupportParticipant(participant.participantId),
      );
    },
    [runParticipantAction],
  );

  const resetParticipant = useCallback(
    (participant: SupportParticipant) => {
      void runParticipantAction(participant, "Cleared submissions for", () =>
        resetSupportParticipant(SCENARIO_ID, participant.participantId),
      );
    },
    [runParticipantAction],
  );

  return {
    overview,
    overviewStatus,
    overviewError,
    logs,
    logsLoading,
    logsError,
    mode,
    setMode,
    action,
    actionError,
    runNotice,
    participantNotice,
    participantError,
    busyKey,
    registering,
    loadOverview,
    loadLogs,
    refresh,
    handleRun,
    handleStop,
    handleRegister,
    terminateParticipant,
    reinstateParticipant,
    resetParticipant,
  };
}
