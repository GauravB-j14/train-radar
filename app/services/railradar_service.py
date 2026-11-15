
import httpx
from fastapi import HTTPException

from app.config import get_settings


def get_train_live_data(train_number: str) -> dict:
    settings = get_settings()

    if not settings.railradar_api_key:
        raise HTTPException(
            status_code=503,
            detail="RailRadar API key is not configured.",
        )

    url = (
        f"{settings.railradar_base_url.rstrip('/')}"
        f"/v1/trains/{train_number}/live"
    )

    try:
        response = httpx.get(
            url,
            headers={
                "Authorization": f"Bearer {settings.railradar_api_key}"
            },
            timeout=15.0,
        )
        response.raise_for_status()
        payload = response.json()

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="RailRadar request timed out.",
        )
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 429:
            try:
                provider_error = exc.response.json().get("error", {}).get("message")
            except ValueError:
                provider_error = None
            raise HTTPException(
                status_code=429,
                detail="RailRadar rate limit reached. " + (provider_error or "Wait for the quota to reset."),
                headers={"Retry-After": exc.response.headers.get("Retry-After", "60")},
            )
        raise HTTPException(
            status_code=502,
            detail="RailRadar returned an error.",
        )
    except (httpx.RequestError, ValueError):
        raise HTTPException(
            status_code=502,
            detail="Could not retrieve valid RailRadar data.",
        )

    data = payload.get("data", payload)
    location = data.get("currentLocation") or {}

    if not location:
        raise HTTPException(
            status_code=502,
            detail="No current-location data was returned.",
        )

    return {
        "trainNumber": data.get("trainNumber", train_number),
        "trainName": data.get("trainName"),
        "status": data.get("status"),
        "delayMinutes": data.get("delayMinutes"),
        "isLive": data.get("isLive", False),
        "lastUpdatedAt": data.get("lastUpdatedAt"),
        "currentLocation": location,
        "previousHalt": data.get("previousHalt"),
        "nextHalt": data.get("nextHalt"),
        "route": data.get("route", []),
        "train": data.get("train", {}),
        "dataSource": "railradar",
    }


def get_station_live_board(station_code: str, hours: int = 2) -> dict:
    settings = get_settings()
    if not settings.railradar_api_key:
        raise HTTPException(status_code=503, detail="RailRadar API key is not configured.")

    url = f"{settings.railradar_base_url.rstrip('/')}" f"/v1/stations/{station_code}/live"
    try:
        response = httpx.get(
            url,
            params={"hrs": hours},
            headers={"Authorization": f"Bearer {settings.railradar_api_key}"},
            timeout=15.0,
        )
        response.raise_for_status()
        payload = response.json()
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="RailRadar request timed out.")
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 429:
            try:
                provider_error = exc.response.json().get("error", {}).get("message")
            except ValueError:
                provider_error = None
            raise HTTPException(
                status_code=429,
                detail="RailRadar rate limit reached. " + (provider_error or "Wait for the quota to reset."),
                headers={"Retry-After": exc.response.headers.get("Retry-After", "60")},
            )
        raise HTTPException(status_code=502, detail="RailRadar returned an error.")
    except (httpx.RequestError, ValueError):
        raise HTTPException(status_code=502, detail="Could not retrieve valid RailRadar data.")

    data = payload.get("data", payload)
    return {"stationCode": station_code.upper(), "data": data, "dataSource": "railradar"}
