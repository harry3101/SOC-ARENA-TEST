from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class APIModel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)


class AnswerField(APIModel):
    name: str
    label: str
    type: Literal["text", "number", "textarea"] = "text"
    placeholder: str | None = None
    required: bool = True
    help: str | None = None


class Scenario(APIModel):
    id: str
    name: str
    description: str
    status: str
    difficulty: str
    category: str
    total_questions: int
    total_points: int
    raw: dict[str, Any]


class Question(APIModel):
    id: str
    scenario_id: str
    prompt: str
    answer_type: str
    points: int
    completed: bool
    order: int
    answer_fields: list[AnswerField]
    phase_id: str | None = None
    optional: bool = False
    locked: bool = False
    negative_mark_points: int = 2
    free_attempts: int = 2
    raw: dict[str, Any]


class Hint(APIModel):
    id: str
    text: str
    order: int
    penalty: int | None = None
    locked: bool = False


class EventRecord(APIModel):
    id: str
    timestamp: str | None = None
    event_type: str | None = None
    event_id: str | None = None
    severity: str | None = None
    phase_id: str | None = None
    subphase_id: str | None = None
    subphase_title: str | None = None
    hostname: str | None = None
    username: str | None = None
    source_ip: str | None = None
    destination_ip: str | None = None
    process_name: str | None = None
    parent_process_name: str | None = None
    parent_process_id: str | None = None
    message: str | None = None
    sequence: int | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class EventPage(APIModel):
    events: list[EventRecord]
    total: int
    limit: int
    offset: int


class SubmissionHistoryItem(APIModel):
    id: str
    question_id: str
    submitted_at: str
    correct: bool
    points_awarded: int


class Progress(APIModel):
    participant_id: str
    participant_name: str
    participant_status: str
    total_score: int
    total_available_points: int
    completed_questions: int
    total_questions: int
    remaining_questions: int
    completion_percentage: float
    submissions: list[SubmissionHistoryItem]


class SubmissionResult(APIModel):
    correct: bool
    points_awarded: int
    total_score: int
    question_completed: bool
    message: str
    raw: dict[str, Any]


class PhaseInfo(APIModel):
    id: str
    name: str
    description: str
    objectives: list[str]
    question_ids: list[str]
    index: int
    total_phases: int
    started_at: str | None = None
    duration_seconds: int
    elapsed_seconds: int
    remaining_seconds: int
    progress_percentage: float
    status: str


class NextPhaseInfo(APIModel):
    id: str
    name: str
    description: str
    objectives: list[str]
    question_ids: list[str]
    index: int
    total_phases: int
    duration_seconds: int
    starts_in_seconds: int | None = None


class Simulation(APIModel):
    scenario_id: str
    scenario_name: str
    status: str
    mode: str
    run_id: str | None = None
    started_at: str | None = None
    stopped_at: str | None = None
    phase_count: int
    question_count: int
    total_points: int
    current_phase: PhaseInfo | None = None
    next_phase: NextPhaseInfo | None = None
    elapsed_seconds: int
    duration_seconds: int
    progress_percentage: float
    server_time: str
    raw: dict[str, Any]


class LeaderboardEntry(APIModel):
    rank: int
    participant_id: str
    display_name: str
    status: str
    score: int
    completed_questions: int
    total_questions: int
    completion_percentage: float
    last_submission_at: str | None = None
    is_current_participant: bool


class Leaderboard(APIModel):
    scenario_id: str
    entries: list[LeaderboardEntry]
    generated_at: str
    participant_count: int


class SupportParticipant(APIModel):
    rank: int
    participant_id: str
    display_name: str
    status: str
    score: int
    completed_questions: int
    total_questions: int
    completion_percentage: float
    last_submission_at: str | None = None
    created_at: str
    terminated_at: str | None = None
    is_default: bool
    avatar_url: str | None = None


class SetParticipantAvatarRequest(APIModel):
    avatar_url: str | None = None
    scenario_id: str = "SOC-TEST-001"


class SupportAttacker(APIModel):
    status: str
    running: bool
    pid: int | None = None
    started_at: str | None = None
    stopped_at: str | None = None
    last_exit_code: int | None = None
    last_error: str | None = None
    log_path: str
    api_url: str


class SupportSubsystem(APIModel):
    key: str
    label: str
    status: str
    detail: str


class SupportEventSummary(APIModel):
    total: int
    by_severity: dict[str, int]
    by_type: dict[str, int]
    last_event_at: str | None = None
    events_last_minute: int


class SupportTotals(APIModel):
    participants: int
    active_participants: int
    terminated_participants: int
    total_events: int
    total_submissions: int
    total_score_awarded: int


class SupportOverview(APIModel):
    scenario_id: str
    scenario_name: str
    scenario_description: str
    server_time: str
    simulation: Simulation | None
    attacker: SupportAttacker
    participants: list[SupportParticipant]
    event_summary: SupportEventSummary
    subsystems: list[SupportSubsystem]
    totals: SupportTotals
    raw: dict[str, Any]


class SupportLogs(APIModel):
    available: bool
    log_path: str
    lines: list[str]
    updated_at: str | None = None
    attacker: SupportAttacker
    raw: dict[str, Any]


class SupportRunResult(APIModel):
    message: str
    started_simulation: bool
    started_attacker: bool
    overview: SupportOverview
    raw: dict[str, Any]


class SupportStopResult(APIModel):
    message: str
    stopped_simulation: bool
    stopped_attacker: bool
    overview: SupportOverview
    raw: dict[str, Any]


class StartSimulationRequest(APIModel):
    mode: Literal["demo", "normal"] = "normal"
    scenario_id: str = "SOC-TEST-001"


class StopSimulationRequest(APIModel):
    scenario_id: str = "SOC-TEST-001"


class SubmitAnswerRequest(APIModel):
    answer: str | dict[str, Any]
    participant_id: str = "analyst-01"


class SupportRunRequest(APIModel):
    scenario_id: str = "SOC-TEST-001"
    mode: Literal["demo", "normal"] = "normal"


class SupportStopRequest(APIModel):
    scenario_id: str = "SOC-TEST-001"


class RegisterParticipantRequest(APIModel):
    participant_id: str
    display_name: str | None = None
    avatar_url: str | None = None
    scenario_id: str = "SOC-TEST-001"


class ResetParticipantRequest(APIModel):
    scenario_id: str = "SOC-TEST-001"
