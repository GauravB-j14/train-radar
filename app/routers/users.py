"""Registration, login and "who am I" endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.exc import IntegrityError

from app import crud
from app.auth import create_access_token, hash_password, verify_password
from app.config import get_settings
from app.dependencies import CurrentUser, DbSession
from app.schemas import Token, UserCreate, UserResponse

router = APIRouter(prefix="/users", tags=["Users"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new account",
)
def register(payload: UserCreate, db: DbSession):
    if crud.get_user_by_email(db, payload.email) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    try:
        return crud.create_user(
            db,
            name=payload.name,
            email=payload.email,
            hashed_password=hash_password(payload.password),
        )
    except IntegrityError:
        # Two people registered the same email at the same instant.
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")


@router.post("/login", response_model=Token, summary="Log in and receive a JWT token")
def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    """OAuth2 form login: send `username` (your email) and `password` as form fields."""
    username = form_data.username.strip().lower()
    settings = get_settings()
    if (
        username == "admin"
        and settings.default_account_name.strip().lower() == "admin"
        and settings.default_account_email
    ):
        username = settings.default_account_email.strip().lower()
    user = crud.get_user_by_email(db, username)
    # Same message for "unknown email" and "wrong password" so attackers learn nothing.
    if user is None or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user")
    return Token(access_token=create_access_token(user.id), token_type="bearer")


@router.get("/me", response_model=UserResponse, summary="Get the logged-in user")
def read_current_user(current_user: CurrentUser):
    return current_user
