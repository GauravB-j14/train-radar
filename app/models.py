"""Database tables (SQLAlchemy ORM models)."""

from datetime import datetime, time, timezone
from typing import Optional

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator


def utc_now() -> datetime:
    """Current time in UTC (timezone-aware)."""
    return datetime.now(timezone.utc)


class UTCDateTime(TypeDecorator):
    """A DateTime column that always returns timezone-aware UTC values.

    SQLite cannot store timezones, so we store naive UTC and add the
    UTC timezone back when reading. JSON output then ends with "Z".
    """

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None:
            if value.tzinfo is None:
                value = value.replace(tzinfo=timezone.utc)
            value = value.astimezone(timezone.utc).replace(tzinfo=None)
        return value

    def process_result_value(self, value, dialect):
        if value is not None:
            value = value.replace(tzinfo=timezone.utc)
        return value


from app.database import Base  # noqa: E402  (kept below the helpers on purpose)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now)

    favorites: Mapped[list["Favorite"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Train(Base):
    __tablename__ = "trains"

    id: Mapped[int] = mapped_column(primary_key=True)
    train_number: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    train_name: Mapped[str] = mapped_column(String(150), index=True)
    train_type: Mapped[str] = mapped_column(String(50))
    source: Mapped[str] = mapped_column(String(100))
    destination: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(30), default="Scheduled")

    # The ordered list of stops. Ordering is done by station_order.
    routes: Mapped[list["Route"]] = relationship(
        back_populates="train",
        cascade="all, delete-orphan",
        order_by="Route.station_order",
    )
    # One train has exactly one live-location row (uselist=False).
    live_location: Mapped[Optional["LiveTrainLocation"]] = relationship(
        back_populates="train", cascade="all, delete-orphan", uselist=False
    )
    favorites: Mapped[list["Favorite"]] = relationship(
        back_populates="train", cascade="all, delete-orphan"
    )


class Station(Base):
    __tablename__ = "stations"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), index=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    latitude: Mapped[float]
    longitude: Mapped[float]

    routes: Mapped[list["Route"]] = relationship(back_populates="station")


class Route(Base):
    """One stop of one train (a row links a train to a station)."""

    __tablename__ = "routes"
    __table_args__ = (
        UniqueConstraint("train_id", "station_order", name="uq_route_train_order"),
        UniqueConstraint("train_id", "station_id", name="uq_route_train_station"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    train_id: Mapped[int] = mapped_column(ForeignKey("trains.id", ondelete="CASCADE"), index=True)
    station_id: Mapped[int] = mapped_column(ForeignKey("stations.id"), index=True)
    station_order: Mapped[int]
    # The first stop has no arrival time and the last stop has no departure time.
    scheduled_arrival: Mapped[Optional[time]] = mapped_column(Time, nullable=True)
    scheduled_departure: Mapped[Optional[time]] = mapped_column(Time, nullable=True)

    train: Mapped["Train"] = relationship(back_populates="routes")
    station: Mapped["Station"] = relationship(back_populates="routes")

    # Small shortcuts so schemas can read station details straight from a Route.
    @property
    def station_name(self) -> str:
        return self.station.name

    @property
    def station_code(self) -> str:
        return self.station.code

    @property
    def latitude(self) -> float:
        return self.station.latitude

    @property
    def longitude(self) -> float:
        return self.station.longitude


class LiveTrainLocation(Base):
    """The (demo) current position of a train."""

    __tablename__ = "live_train_locations"

    id: Mapped[int] = mapped_column(primary_key=True)
    train_id: Mapped[int] = mapped_column(
        ForeignKey("trains.id", ondelete="CASCADE"), unique=True, index=True
    )
    current_station: Mapped[str] = mapped_column(String(100))
    next_station: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    latitude: Mapped[float]
    longitude: Mapped[float]
    speed: Mapped[float] = mapped_column(default=0.0)  # km/h
    last_updated: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now)

    train: Mapped["Train"] = relationship(back_populates="live_location")


class Favorite(Base):
    __tablename__ = "favorites"
    # A user can favorite a given train only once.
    __table_args__ = (UniqueConstraint("user_id", "train_id", name="uq_favorite_user_train"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    train_id: Mapped[int] = mapped_column(ForeignKey("trains.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now)

    user: Mapped["User"] = relationship(back_populates="favorites")
    train: Mapped["Train"] = relationship(back_populates="favorites")


class ReplayFavorite(Base):
    __tablename__ = "replay_favorites"
    __table_args__ = (UniqueConstraint("user_id", "trip_id", name="uq_replay_favorite_user_trip"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    trip_id: Mapped[int] = mapped_column(Integer, index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now)

    user: Mapped["User"] = relationship()
