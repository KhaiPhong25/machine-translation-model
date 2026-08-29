"""Authentication HTTP endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.modules.auth.dependencies import get_auth_service
from app.modules.auth.exceptions import (
    DuplicateEmailError,
    InvalidCredentialsError,
    InvalidTokenError,
)
from app.modules.auth.schemas import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenPairResponse,
    UserResponse,
)
from app.modules.auth.service import AuthService

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest, service: Annotated[AuthService, Depends(get_auth_service)]
) -> UserResponse:
    """Create a user account without exposing its password hash."""
    try:
        return UserResponse.model_validate(await service.register(request))
    except DuplicateEmailError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error


@router.post("/login", response_model=TokenPairResponse)
async def login(
    request: LoginRequest, service: Annotated[AuthService, Depends(get_auth_service)]
) -> TokenPairResponse:
    """Authenticate credentials and return a new JWT token pair."""
    try:
        return await service.login(request)
    except InvalidCredentialsError as error:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(error)) from error


@router.post("/refresh", response_model=TokenPairResponse)
async def refresh(
    request: RefreshRequest, service: Annotated[AuthService, Depends(get_auth_service)]
) -> TokenPairResponse:
    """Rotate a valid single-use refresh token."""
    try:
        return await service.rotate(request.refresh_token)
    except InvalidTokenError as error:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(error)) from error


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: RefreshRequest, service: Annotated[AuthService, Depends(get_auth_service)]
) -> Response:
    """Revoke all refresh tokens in the current session family."""
    try:
        await service.logout(request.refresh_token)
    except InvalidTokenError as error:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(error)) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)
