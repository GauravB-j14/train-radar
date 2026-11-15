"""Pydantic schemas: the shape of request bodies and API responses.

Database models are never returned directly; they always pass through a schema.
"""

import re
from datetime import datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ORMModel(BaseModel):
    """Base for responses built from database objects."""

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------- users
class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100, examples=["Test User"])
    email: str = Field(max_length=254, examples=["test@example.com"])
    password: str = Field(min_length=8, max_length=128, examples=["password123"])

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name must not be empty")
        return value

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not _EMAIL_PATTERN.match(value):
            raise ValueError("Enter a valid email address")
        return value


class UserResponse(ORMModel):
    id: int
    name: str
    email: str
    is_active: bool
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# --------------------------------------------------------------- trains
class TrainResponse(ORMModel):
    id: int
    train_number: str
    train_name: str
    train_type: str
    source: str
    destination: str
    status: str


class RouteStopResponse(ORMModel):
    station_id: int
    station_name: str
    station_code: str
    station_order: int
    scheduled_arrival: time | None
    scheduled_departure: time | None
    latitude: float
    longitude: float


class TrainDetailResponse(TrainResponse):
    total_stops: int
    stops: list[RouteStopResponse]


class PaginatedTrainResponse(BaseModel):
    items: list[TrainResponse]
    page: int
    limit: int
    total: int
    pages: int


# ------------------------------------------------------------- stations
class StationResponse(ORMModel):
    id: int
    name: str
    code: str
    latitude: float
    longitude: float


# --------------------------------------------------------------- routes
class TrainRouteResponse(BaseModel):
    train_id: int
    train_number: str
    train_name: str
    total_stops: int
    stops: list[RouteStopResponse]


# ------------------------------------------------------------ live data
class LiveLocationResponse(BaseModel):
    train_id: int
    current_station: str
    next_station: str | None
    latitude: float
    longitude: float
    speed: float
    last_updated: datetime
    is_demo: bool
    data_source: str
    notice: str | None = None


class NextStationResponse(BaseModel):
    train_id: int
    current_station: str
    next_station: str | None
    next_station_code: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    is_demo: bool
    data_source: str
    notice: str | None = None


class EtaResponse(BaseModel):
    train_id: int
    current_station: str
    next_station: str
    distance_km: float
    speed_used_kmh: float
    eta_minutes: float
    estimated_arrival: datetime
    is_demo: bool
    data_source: str
    notice: str


# ------------------------------------------------------------ favorites
class FavoriteResponse(ORMModel):
    id: int
    train_id: int
    created_at: datetime
    train: TrainResponse


# --------------------------------------------------------------- health
class HealthResponse(BaseModel):
    status: str
    service: str


# ---------------------------------------------------------------- railway Q&A
class RailwayChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class RailwayQuestionRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    context_train_number: str | None = Field(default=None, max_length=20)
    history: list[RailwayChatMessage] = Field(default_factory=list, max_length=10)


class RailwayQuestionResponse(BaseModel):
    answer: str
    train_number: str | None = None
    data_source: str = "Gemini AI with railway MCP data when needed"
