from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.config import DEFAULT_SCENARIO_ID
from app.services.auth_service import login_account, register_account
from app.services.ops_service import welcome_gate_status

router = APIRouter(tags=["auth"])


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    email: str
    password: str = Field(min_length=8)
    display_name: str | None = None


class LoginRequest(BaseModel):
    login: str
    password: str


def _enforce_welcome_gate() -> None:
    gate = welcome_gate_status(DEFAULT_SCENARIO_ID)
    if not gate["active"]:
        return
    remaining = gate.get("remainingSeconds")
    if isinstance(remaining, int) and remaining > 0:
        mins, secs = divmod(remaining, 60)
        raise HTTPException(
            status_code=423,
            detail=(
                f"Hackathon has not started yet. Login opens in "
                f"{mins:02d}:{secs:02d} or when Operations Command launches the arena."
            ),
        )
    raise HTTPException(
        status_code=423,
        detail=(
            "Hackathon has not started yet. Please wait on the welcome screen "
            "until Operations Command opens login."
        ),
    )


@router.post("/auth/register")
def register(request: RegisterRequest) -> dict:
    _enforce_welcome_gate()
    try:
        return register_account(
            username=request.username,
            email=request.email,
            password=request.password,
            display_name=request.display_name,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/auth/login")
def login(request: LoginRequest) -> dict:
    _enforce_welcome_gate()
    try:
        return login_account(login=request.login, password=request.password)
    except ValueError as error:
        raise HTTPException(status_code=401, detail=str(error)) from error
