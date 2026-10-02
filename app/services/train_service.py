"""Where live train positions come from.

The API routes only depend on the abstract `TrainService`. Today we use
`DemoTrainService` (reads sample data from our own database).

To use a real railway data provider later:
  1. Write a class `RealTimeTrainService(TrainService)` that implements
     `get_live_location` by calling the provider's official API.
  2. Change ONE line in `app/dependencies.py` (`get_train_service`) to return it.
The API routes and the JSON responses stay the same.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from app import crud
from app.config import DEMO_DATA_NOTICE


@dataclass(frozen=True)
class LiveLocation:
    """Provider-independent description of where a train is."""

    train_id: int
    current_station: str
    next_station: str | None
    latitude: float
    longitude: float
    speed: float  # km/h
    last_updated: datetime
    is_demo: bool
    data_source: str
    notice: str | None = None


class TrainService(ABC):
    """The interface every live-data provider must follow."""

    @abstractmethod
    def get_live_location(self, train_id: int) -> LiveLocation | None:
        """Return the train's current location, or None if unknown."""


class DemoTrainService(TrainService):
    """Reads the seeded DEMO locations from the database. NOT real railway data."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_live_location(self, train_id: int) -> LiveLocation | None:
        row = crud.get_live_location(self._db, train_id)
        if row is None:
            return None
        return LiveLocation(
            train_id=row.train_id,
            current_station=row.current_station,
            next_station=row.next_station,
            latitude=row.latitude,
            longitude=row.longitude,
            speed=row.speed,
            last_updated=row.last_updated,
            is_demo=True,
            data_source="demo",
            notice=DEMO_DATA_NOTICE,
        )
