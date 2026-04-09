from app.database import get_async_db
from app.schemas.auth import RegisterRequest, LoginRequest
from app.crud.user import authenticate_user, get_user_by_email, create_user
from app.jwt import create_access_token, create_refresh_token
from app.config import settings

from fastapi import status, Depends, HTTPException, APIRouter
from sqlalchemy.ext.asyncio import AsyncSession
from jose import jwt, JWTError
# groups all routes under /auth prefix
# all routes here will be: /auth/register, /auth/login, /auth/refresh
router = APIRouter(prefix='/auth', tags=["auth"])


@router.post("/register")
async def register(
    data: RegisterRequest, # request body validated by pydantic schema
    db: AsyncSession = Depends(get_async_db) # FastAPI injects the DB session
):
    # check if email is already taken
    existing_user = await get_user_by_email(db, data.email)
    if existing_user:
        # stop here and return 400 if email exists
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already registered"
        )
    # email is free — create the user (password gets hashed inside create_user)
    user = await create_user(db=db, email=data.email, password=data.password)
    return {
        "id": user.id,
        "email": user.email,
        "is_active": user.is_active
    }


@router.post("/login")
async def login_user(
    data: LoginRequest,
    db: AsyncSession = Depends(get_async_db)
):
    # checks email exists + password matches + account is active
# returns None if any check fails
    user = await authenticate_user(db=db, email=data.email, password=data.password)
    if not user:
        # deliberately vague — don't tell attacker whether email or password was wrong
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
# both tokens are tied to the user's email
# access_token: short lived, used for every request
# refresh_token: long lived, used only to get a new access_token
    access_token = create_access_token(user.email)
    refresh_token = create_refresh_token(user.email)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"  # tells the client how to send the token
    }


@router.post("/refresh")
async def refresh_token(token: str):
    try:
        # decode and verify the token signature and expiry
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
    except JWTError:
        # token is expired, tampered, or invalid
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    # make sure this is a refresh token not an access token
# prevents access tokens from being used to generate new tokens
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid token type")
    # extract the email stored in the token when it was created
    email = payload.get("sub")
    # issue a fresh access token
    new_access_token = create_access_token(subject=email)
    return {
        "access_token": new_access_token,
        "token_type": "bearer"
    }
