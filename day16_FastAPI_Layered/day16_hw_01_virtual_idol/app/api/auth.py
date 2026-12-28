import sqlite3

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_member
from app.api.schemas import LoginRequest, LoginResponse, MemberResponse, SignupRequest
from app.core.deps import get_database
from app.services.auth_service import login, sign_up


router = APIRouter(tags=["회원"])


@router.post("/auth/signup", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
def signup(
    request: SignupRequest,
    connection: sqlite3.Connection = Depends(get_database),
) -> dict:
    member = sign_up(
        connection,
        request.username,
        request.password,
        request.nickname,
    )
    if member is None:
        raise HTTPException(status_code=409, detail="이미 사용 중인 아이디입니다.")
    return member


@router.post("/auth/login", response_model=LoginResponse)
def login_member(
    request: LoginRequest,
    connection: sqlite3.Connection = Depends(get_database),
) -> LoginResponse:
    access_token = login(connection, request.username, request.password)
    if access_token is None:
        raise HTTPException(status_code=401, detail="아이디 또는 비밀번호가 틀립니다.")
    return LoginResponse(access_token=access_token)


@router.get("/members/me", response_model=MemberResponse)
def read_me(
    member: dict = Depends(get_current_member),
) -> dict:
    return member
