"""Station information."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app import crud
from app.dependencies import DbSession
from app.schemas import StationResponse

router = APIRouter(prefix="/stations", tags=["Stations"])


@router.get("", response_model=list[StationResponse], summary="List stations")
def list_stations(
    db: DbSession,
    search: Annotated[str | None, Query(description="Part of a station name or code")] = None,
):
    return crud.list_stations(db, search)


# Declared before "/{station_id}" so "code" is not mistaken for an id.
@router.get("/code/{code}", response_model=StationResponse, summary="Get a station by its code")
def get_station_by_code(code: str, db: DbSession):
    station = crud.get_station_by_code(db, code)
    if station is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Station not found")
    return station


@router.get("/{station_id}", response_model=StationResponse, summary="Get station details")
def get_station(station_id: int, db: DbSession):
    station = crud.get_station(db, station_id)
    if station is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Station not found")
    return station
