"""Favorite trains of the logged-in user."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy.exc import IntegrityError

from app import crud
from app.dependencies import CurrentUser, DbSession
from app.schemas import FavoriteResponse
from app.services.replay_service import get_replay_trip_details

router = APIRouter(prefix="/favorites", tags=["Favorites"])

# The user id always comes from the login token, never from the request.


@router.get("", response_model=list[FavoriteResponse], summary="List my favorite trains")
def list_my_favorites(current_user: CurrentUser, db: DbSession):
    return crud.list_favorites(db, current_user.id)


@router.get("/replay", summary="List my favorite replay trains")
def list_my_replay_favorites(current_user: CurrentUser, db: DbSession):
    favorites = crud.list_replay_favorites(db, current_user.id)
    details = get_replay_trip_details([favorite.trip_id for favorite in favorites])
    by_trip_id = {item["trip_id"]: item for item in details}
    return [
        {"id": favorite.id, **by_trip_id[favorite.trip_id], "created_at": favorite.created_at}
        for favorite in favorites if favorite.trip_id in by_trip_id
    ]


@router.post("/replay/{trip_id}", status_code=status.HTTP_201_CREATED, summary="Favorite a replay train")
def add_replay_favorite(trip_id: int, current_user: CurrentUser, db: DbSession):
    details = get_replay_trip_details([trip_id])
    if not details:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Replay train not found")
    if crud.get_replay_favorite(db, current_user.id, trip_id) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Replay train is already in favorites")
    try:
        favorite = crud.add_replay_favorite(db, current_user.id, trip_id)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Replay train is already in favorites")
    return {"id": favorite.id, **details[0], "created_at": favorite.created_at}


@router.delete("/replay/{trip_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Remove a replay train from favorites")
def remove_replay_favorite(trip_id: int, current_user: CurrentUser, db: DbSession):
    favorite = crud.get_replay_favorite(db, current_user.id, trip_id)
    if favorite is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Replay train is not in favorites")
    crud.delete_replay_favorite(db, favorite)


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
    summary="Remove a train from favorites",
)
def remove_favorite(train_id: int, current_user: CurrentUser, db: DbSession):
    favorite = crud.get_favorite(db, current_user.id, train_id)
    if favorite is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Train is not in favorites")
    crud.delete_favorite(db, favorite)
