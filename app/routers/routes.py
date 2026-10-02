"""Train routes (ordered stops) and live location / next station / ETA."""

from fastapi import APIRouter, HTTPException, status

from app import crud
from app.dependencies import DbSession, TrainServiceDep
from app.schemas import (
    EtaResponse,
    LiveLocationResponse,
    NextStationResponse,
    RouteStopResponse,
    TrainRouteResponse,
)
from app.services.eta_service import build_eta_notice, calculate_eta
from app.services.train_service import LiveLocation

router = APIRouter(prefix="/routes", tags=["Routes & Live Location"])


def _get_live_location_or_404(db: DbSession, service: TrainServiceDep, train_id: int) -> LiveLocation:
    """Shared by the three live endpoints so the checks are written only once."""
    if crud.get_train(db, train_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Train not found")
    location = service.get_live_location(train_id)
    if location is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No live location is available for this train",
        )
    return location


@router.get("/train/{train_id}", response_model=TrainRouteResponse, summary="Get a train's ordered route")
def get_train_route(train_id: int, db: DbSession):
    train = crud.get_train_with_route(db, train_id)
    if train is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Train not found")
    return TrainRouteResponse(
        train_id=train.id,
        train_number=train.train_number,
        train_name=train.train_name,
        total_stops=len(train.routes),
        stops=[RouteStopResponse.model_validate(stop) for stop in train.routes],
    )


@router.get(
    "/live/{train_id}",
    response_model=LiveLocationResponse,
    summary="Get the (demo) live location of a train",
)
def get_live_location(train_id: int, db: DbSession, service: TrainServiceDep):
    return _get_live_location_or_404(db, service, train_id)


@router.get(
    "/live/{train_id}/next-station",
    response_model=NextStationResponse,
    summary="Get the next station of a train",
)
def get_next_station(train_id: int, db: DbSession, service: TrainServiceDep):
    location = _get_live_location_or_404(db, service, train_id)
    station = crud.get_station_by_name(db, location.next_station) if location.next_station else None
    return NextStationResponse(
        train_id=location.train_id,
        current_station=location.current_station,
        next_station=location.next_station,
        next_station_code=station.code if station else None,
        latitude=station.latitude if station else None,
        longitude=station.longitude if station else None,
        is_demo=location.is_demo,
        data_source=location.data_source,
        notice=location.notice,
    )


@router.get(
    "/live/{train_id}/eta",
    response_model=EtaResponse,
    summary="Get an approximate ETA to the next station",
)
def get_eta(train_id: int, db: DbSession, service: TrainServiceDep):
    location = _get_live_location_or_404(db, service, train_id)
    if location.next_station is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This train has no next station (it is at its final stop)",
        )
    station = crud.get_station_by_name(db, location.next_station)
    if station is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Coordinates of the next station are not available",
        )

    result = calculate_eta(
        current_latitude=location.latitude,
        current_longitude=location.longitude,
        destination_latitude=station.latitude,
        destination_longitude=station.longitude,
        speed_kmh=location.speed,
    )
    return EtaResponse(
        train_id=location.train_id,
        current_station=location.current_station,
        next_station=station.name,
        distance_km=result.distance_km,
        speed_used_kmh=result.speed_used_kmh,
        eta_minutes=result.eta_minutes,
        estimated_arrival=result.estimated_arrival,
        is_demo=location.is_demo,
        data_source=location.data_source,
        notice=build_eta_notice(location.is_demo),
    )
