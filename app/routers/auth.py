
from fastapi import APIRouter, Depends, Header
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
from typing import Optional

from app.core.config import settings
from app.models.schemas import (
    UserLogin, ResponseSuccess, SignerCreate, SignupRequest,
    RefreshTokenReq,
    User as UserSchema,
)
from app.services import auth_service

router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login", auto_error=False)

async def get_current_user(
    authorization: Optional[str] = Header(None),
    token: Optional[str] = Depends(oauth2_scheme),
) -> UserSchema:
    auth_token = authorization.replace("Bearer ", "") if authorization else token
    if not auth_token:
        from app.core.exceptions import AuthenticationError
        raise AuthenticationError("Missing authentication token")

    user_dict = auth_service.get_current_user_from_token(auth_token)
    return UserSchema(**user_dict)


async def optional_current_user(
    authorization: Optional[str] = Header(None),
    token: Optional[str] = Depends(oauth2_scheme),
) -> Optional[UserSchema]:
    auth_token = authorization.replace("Bearer ", "") if authorization else token
    if not auth_token:
        return None
    try:
        user_dict = auth_service.get_current_user_from_token(auth_token)
        return UserSchema(**user_dict)
    except Exception:
        return None


class PrivyRegisterRequest(BaseModel):
    username: str
    email: Optional[str] = None

@router.post("/privy/register", response_model=ResponseSuccess)
async def register_privy_user(
    body: PrivyRegisterRequest,
    authorization: str = Header(...),
):
    auth_token = authorization.replace("Bearer ", "")
    data = auth_service.register_privy_user(auth_token, body.username, body.email)
    return ResponseSuccess(data=data)

@router.post("/signup", response_model=ResponseSuccess)
def signup(request: SignupRequest):
    data = auth_service.signup(
        email=request.user.email,
        username=request.user.username,
        password=request.user.password,
        signer=request.signer,
    )
    return ResponseSuccess(data=data)

@router.post("/signers", response_model=ResponseSuccess)
def add_signer(signer: SignerCreate, current_user: UserSchema = Depends(get_current_user)):
    data = auth_service.add_signer(current_user.id, signer.public_key, signer.type, signer.permissions)
    return ResponseSuccess(data=data)

@router.get("/signers", response_model=ResponseSuccess)
def get_signers(current_user: UserSchema = Depends(get_current_user)):
    data = auth_service.get_signers(current_user.id)
    return ResponseSuccess(data=data)

@router.post("/login", response_model=ResponseSuccess)
def login(user_in: UserLogin):
    data = auth_service.login(user_in.email, user_in.password)
    return ResponseSuccess(data=data)

@router.get("/me", response_model=ResponseSuccess)
def read_users_me(current_user: UserSchema = Depends(get_current_user)):
    return ResponseSuccess(data=current_user.model_dump())

@router.post("/refresh", response_model=ResponseSuccess)
def refresh_token(body: RefreshTokenReq):
    data = auth_service.refresh_token(body.refreshToken)
    return ResponseSuccess(data=data)

@router.post("/logout", response_model=ResponseSuccess)
def logout(body: RefreshTokenReq):
    auth_service.logout(body.refreshToken)
    return ResponseSuccess(data={"message": "Logged out"})
