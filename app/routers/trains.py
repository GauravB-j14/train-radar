"""Train listing, search and details."""

import math
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app import crud
from app.dependencies import DbSession
from app.models import Train
from app.schemas import (
    PaginatedTrainResponse,
    RouteStopResponse,
    TrainDetailResponse,
    TrainResponse,
)

router = APIRouter(prefix="/trains", tags=["Trains"])


def _to_detail(train: Train) -> TrainDetailResponse:
    """Build the full train-details response (train info + ordered stops)."""
    return TrainDetailResponse(
        **TrainResponse.model_validate(train).model_dump(),
        total_stops=len(train.routes),
        stops=[RouteStopResponse.model_validate(stop) for stop in train.routes],
    )


@router.get("", response_model=PaginatedTrainResponse, summary="List trains (paginated)")
def list_trains(
    db: DbSession,
    page: Annotated[int, Query(ge=1, description="Page number, starting at 1")] = 1,
    limit: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
    search: Annotated[str | None, Query(description="Text in train name or number")] = None,
    train_type: Annotated[str | None, Query(description="e.g. Fast, Slow, AC Local")] = None,
    status_filter: Annotated[
        str | None, Query(alias="status", description="e.g. Running, Delayed, Scheduled")
    ] = None,
):
    trains, total = crud.list_trains(
        db, page=page, limit=limit, search=search, train_type=train_type, status=status_filter
    )
    return PaginatedTrainResponse(
        items=[TrainResponse.model_validate(train) for train in trains],
        page=page,
        limit=limit,
        total=total,
        pages=math.ceil(total / limit),
    )


# NOTE: fixed paths such as "/search" must be declared BEFORE "/{train_id}",
# otherwise FastAPI would try to read the word "search" as a train id.
@router.get("/search", response_model=list[TrainResponse], summary="Search by name or number")
def search_trains(
    db: DbSession,
    q: Annotated[str, Query(min_length=1, description="Part of a train name or number")],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    if not q.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Search text must not be blank")
    return crud.search_trains(db, q, limit)


@router.get(
    "/number/{train_number}",
    response_model=TrainDetailResponse,
    summary="Get a train by its train number",
)
def get_train_by_number(train_number: str, db: DbSession):
    train = crud.get_train_with_route_by_number(db, train_number)
    if train is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Train not found")
    return _to_detail(train)


@router.get("/{train_id}", response_model=TrainDetailResponse, summary="Get complete train details")
def get_train(train_id: int, db: DbSession):
    train = crud.get_train_with_route(db, train_id)
    if train is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Train not found")
    return _to_detail(train)


@router.get(
    "/{train_id}/delay-prediction",
    summary="Delay prediction (not implemented yet)",
    responses={501: {"description": "Not implemented"}},
)
def get_delay_prediction(train_id: int, db: DbSession):
    """Reserved for a future machine-learning feature. It does NOT return fake predictions."""
    if crud.get_train(db, train_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Train not found")
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Delay prediction is not implemented yet.",
    )
