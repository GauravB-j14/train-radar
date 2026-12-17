"""Database read/write helpers. Routers call these instead of writing queries themselves."""

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import Favorite, LiveTrainLocation, ReplayFavorite, Route, Station, Train, User


# ---------------------------------------------------------------- users
def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.strip().lower()))


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def create_user(db: Session, name: str, email: str, hashed_password: str) -> User:
    user = User(name=name, email=email.strip().lower(), hashed_password=hashed_password)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# --------------------------------------------------------------- trains
def _apply_train_filters(
    stmt: Select, search: str | None, train_type: str | None, status: str | None
) -> Select:
    """Add the optional filters to a query."""
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(Train.train_name.ilike(pattern), Train.train_number.ilike(pattern))
        )
    if train_type and train_type.strip():
        stmt = stmt.where(func.lower(Train.train_type) == train_type.strip().lower())
    if status and status.strip():
        stmt = stmt.where(func.lower(Train.status) == status.strip().lower())
    return stmt


def list_trains(
    db: Session,
    *,
    page: int,
    limit: int,
    search: str | None = None,
    train_type: str | None = None,
    status: str | None = None,
) -> tuple[list[Train], int]:
    """Return one page of trains and the total number of matching trains."""
    count_stmt = _apply_train_filters(
        select(func.count()).select_from(Train), search, train_type, status
    )
    total = db.scalar(count_stmt) or 0

    stmt = _apply_train_filters(select(Train), search, train_type, status)
    stmt = stmt.order_by(Train.id).offset((page - 1) * limit).limit(limit)
    return list(db.scalars(stmt).all()), total


def search_trains(db: Session, query: str, limit: int) -> list[Train]:
    stmt = _apply_train_filters(select(Train), query, None, None)
    return list(db.scalars(stmt.order_by(Train.id).limit(limit)).all())


def get_train(db: Session, train_id: int) -> Train | None:
    return db.get(Train, train_id)


def _train_with_route_stmt() -> Select:
    # Load the stops and their stations together to avoid many small queries.
    return select(Train).options(selectinload(Train.routes).joinedload(Route.station))


def get_train_with_route(db: Session, train_id: int) -> Train | None:
    return db.scalar(_train_with_route_stmt().where(Train.id == train_id))


def get_train_with_route_by_number(db: Session, train_number: str) -> Train | None:
    return db.scalar(
        _train_with_route_stmt().where(Train.train_number == train_number.strip())
    )


# ------------------------------------------------------------- stations
def list_stations(db: Session, search: str | None = None) -> list[Station]:
    stmt = select(Station)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(or_(Station.name.ilike(pattern), Station.code.ilike(pattern)))
    return list(db.scalars(stmt.order_by(Station.name)).all())


def get_station(db: Session, station_id: int) -> Station | None:
    return db.get(Station, station_id)


def get_station_by_code(db: Session, code: str) -> Station | None:
    return db.scalar(select(Station).where(func.upper(Station.code) == code.strip().upper()))


def get_station_by_name(db: Session, name: str) -> Station | None:
    return db.scalar(select(Station).where(func.lower(Station.name) == name.strip().lower()))


# ----------------------------------------------------------- live data
def get_live_location(db: Session, train_id: int) -> LiveTrainLocation | None:
    return db.scalar(select(LiveTrainLocation).where(LiveTrainLocation.train_id == train_id))


# ------------------------------------------------------------ favorites
def list_favorites(db: Session, user_id: int) -> list[Favorite]:
    stmt = (
        select(Favorite)
        .where(Favorite.user_id == user_id)
        .options(joinedload(Favorite.train))
        .order_by(Favorite.created_at.desc(), Favorite.id.desc())
    )
    return list(db.scalars(stmt).all())


def list_replay_favorites(db: Session, user_id: int) -> list[ReplayFavorite]:
    stmt = select(ReplayFavorite).where(ReplayFavorite.user_id == user_id).order_by(
        ReplayFavorite.created_at.desc(), ReplayFavorite.id.desc()
    )
    return list(db.scalars(stmt).all())


def get_replay_favorite(db: Session, user_id: int, trip_id: int) -> ReplayFavorite | None:
    return db.scalar(select(ReplayFavorite).where(
        ReplayFavorite.user_id == user_id, ReplayFavorite.trip_id == trip_id
    ))


def add_replay_favorite(db: Session, user_id: int, trip_id: int) -> ReplayFavorite:
    favorite = ReplayFavorite(user_id=user_id, trip_id=trip_id)
    db.add(favorite)
    db.commit()
    db.refresh(favorite)
    return favorite


def delete_replay_favorite(db: Session, favorite: ReplayFavorite) -> None:
    db.delete(favorite)
    db.commit()


def get_favorite(db: Session, user_id: int, train_id: int) -> Favorite | None:
    return db.scalar(
        select(Favorite).where(Favorite.user_id == user_id, Favorite.train_id == train_id)
    )


def add_favorite(db: Session, user_id: int, train_id: int) -> Favorite:
    favorite = Favorite(user_id=user_id, train_id=train_id)
    db.add(favorite)
    db.commit()
    db.refresh(favorite)
    return favorite


def delete_favorite(db: Session, favorite: Favorite) -> None:
    db.delete(favorite)
    db.commit()
