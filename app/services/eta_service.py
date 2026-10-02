"""Approximate ETA calculation (simple maths, not machine learning)."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_KM = 6371.0

# Used when the train is standing still (speed ~ 0) so we can still give an estimate.
DEFAULT_AVERAGE_SPEED_KMH = 35.0
MIN_MOVING_SPEED_KMH = 5.0


@dataclass(frozen=True)
class EtaResult:
    distance_km: float
    speed_used_kmh: float
    eta_minutes: float
    estimated_arrival: datetime


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Straight-line distance between two GPS points, in kilometres."""
    d_lat = radians(lat2 - lat1)
    d_lon = radians(lon2 - lon1)
    a = sin(d_lat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(d_lon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * asin(sqrt(a))


def calculate_eta(
    current_latitude: float,
    current_longitude: float,
    destination_latitude: float,
    destination_longitude: float,
    speed_kmh: float,
    now: datetime | None = None,
) -> EtaResult:
    """Estimate the time to reach the destination: distance / speed."""
    now = now or datetime.now(timezone.utc)
    distance = haversine_km(
        current_latitude, current_longitude, destination_latitude, destination_longitude
    )
    speed_used = speed_kmh if speed_kmh >= MIN_MOVING_SPEED_KMH else DEFAULT_AVERAGE_SPEED_KMH
    minutes = distance / speed_used * 60
    return EtaResult(
        distance_km=round(distance, 2),
        speed_used_kmh=round(speed_used, 1),
        eta_minutes=round(minutes, 1),
        estimated_arrival=now + timedelta(minutes=minutes),
    )


def build_eta_notice(is_demo: bool) -> str:
    """Text that tells the user how much to trust the ETA."""
    if is_demo:
        return (
            "Approximate ETA based on DEMO data and straight-line distance. "
            "This is NOT an official railway ETA."
        )
    return (
        "Approximate ETA based on straight-line distance. "
        "This is NOT an official railway ETA."
    )
