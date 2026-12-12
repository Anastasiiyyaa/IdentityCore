"""Internal API consumed by other microservices (service-to-service)."""

from fastapi import APIRouter, Depends, HTTPException, status

from account_app.services.account_service import AccountService, get_account_service
from shared.app.exceptions import AuthenticationError, NotFoundError
from shared.app.internal_auth import require_internal_token
from shared.app.schemas import InternalCredentials, UserResponse

router = APIRouter(
    prefix="/internal",
    tags=["Internal"],
    dependencies=[Depends(require_internal_token)],
)


@router.post(
    "/authenticate",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify user credentials",
    description="Internal: verify email/password and return the user. Used by auth_service.",
    responses={
        200: {"description": "Credentials are valid"},
        401: {"description": "Invalid credentials"},
    },
)
async def authenticate(
    credentials: InternalCredentials,
    account_service: AccountService = Depends(get_account_service),
) -> UserResponse:
    """Verify credentials for auth_service."""
    user = await account_service.authenticate(credentials.email, credentials.password)
    if not user:
        raise AuthenticationError("Invalid email or password")
    return UserResponse.model_validate(user)


@router.get(
    "/users/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get user by id",
    description="Internal: return a user profile. Used by auth_service.",
    responses={
        200: {"description": "User profile"},
        404: {"description": "User not found"},
    },
)
async def get_user(
    user_id: int,
    account_service: AccountService = Depends(get_account_service),
) -> UserResponse:
    """Return a user profile for auth_service."""
    try:
        return await account_service.get_user(user_id)
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail) from e
