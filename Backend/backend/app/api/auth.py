from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.auth_service import login_account, register_account

router = APIRouter(tags=["auth"])


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    email: str
    password: str = Field(min_length=8)
    display_name: str | None = None


class LoginRequest(BaseModel):
    login: str
    password: str


@router.post("/auth/register")
def register(request: RegisterRequest) -> dict:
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
    try:
        return login_account(login=request.login, password=request.password)
    except ValueError as error:
        raise HTTPException(status_code=401, detail=str(error)) from error
