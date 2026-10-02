"""Favorite trains of the logged-in user."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy.exc import IntegrityError

from app import crud
from app.dependencies import CurrentUser, DbSession
from app.schemas import FavoriteResponse

router = APIRouter(prefix="/favorites", tags=["Favorites"])

# The user id always comes from the login token, never from the request.


@router.get("", response_model=list[FavoriteResponse], summary="List my favorite trains")
def list_my_favorites(current_user: CurrentUser, db: DbSession):
    return crud.list_favorites(db, current_user.id)


@router.post(
    "/{train_id}",
    response_model=FavoriteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a train to my favorites",
)
def add_favorite(train_id: int, current_user: CurrentUser, db: DbSession):
    if crud.get_train(db, train_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Train not found")
    if crud.get_favorite(db, current_user.id, train_id) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Train is already in favorites")
    try:
        return crud.add_favorite(db, current_user.id, train_id)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Train is already in favorites")


@router.delete(
    "/{train_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a train from my favorites",
)
def remove_favorite(train_id: int, current_user: CurrentUser, db: DbSession):
    favorite = crud.get_favorite(db, current_user.id, train_id)
    if favorite is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Train is not in favorites")
    crud.delete_favorite(db, favorite)
