"""Reusable FastAPI dependencies (database session, current user, live-data service)."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app import crud
from app.auth import decode_access_token
from app.config import API_V1_PREFIX
from app.database import get_db
from app.models import User
from app.services.train_service import DemoTrainService, TrainService

# Tells Swagger where the login endpoint is (so the "Authorize" button works).
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{API_V1_PREFIX}/users/login")

# "Annotated" aliases keep the router functions short and readable.
DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: DbSession) -> User:
    """Find the logged-in user from the "Authorization: Bearer <token>" header."""
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    user_id = decode_access_token(token)
    if user_id is None:
        raise credentials_error

    user = crud.get_user_by_id(db, user_id)
    if user is None:
        raise credentials_error
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_train_service(db: DbSession) -> TrainService:
    """Which live-data provider the API uses.

    To switch to real data later, return your RealTimeTrainService here.
    """
    return DemoTrainService(db)


TrainServiceDep = Annotated[TrainService, Depends(get_train_service)]
