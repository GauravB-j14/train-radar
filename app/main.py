"""Application entry point: creates the FastAPI app and connects everything."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app import crud
from app.auth import hash_password, verify_password
from app.config import API_V1_PREFIX, DEMO_DATA_NOTICE, get_settings
from app.database import SessionLocal, init_db
from app.routers import favorites, qa, replay, routes, stations, trains, users
from app.schemas import HealthResponse
from app.seed.seed_data import seed_demo_data

logger = logging.getLogger("train_radar")
settings = get_settings()
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DASHBOARD_FILE = PROJECT_ROOT / "frontend" / "index.html"


def seed_default_account(db) -> bool:
    """Create or sync the configured account without logging its credentials."""
    email = (settings.default_account_email or "").strip().lower()
    password = settings.default_account_password or ""
    if not email or not password:
        return False
    if len(password) < 8:
        logger.warning("Default account was not created: DEFAULT_ACCOUNT_PASSWORD must be at least 8 characters.")
        return False
    existing_user = crud.get_user_by_email(db, email)
    if existing_user is not None:
        if verify_password(password, existing_user.hashed_password):
            return False
        existing_user.hashed_password = hash_password(password)
        db.commit()
        return True
    try:
        crud.create_user(
            db,
            name=settings.default_account_name.strip() or "Gaurav",
            email=email,
            hashed_password=hash_password(password),
        )
    except IntegrityError:
        db.rollback()
        return False
    return True


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs once when the server starts: create tables and add configured demo data."""
    init_db()
    with SessionLocal() as db:
        if settings.seed_demo_data and seed_demo_data(db):
            logger.info("Demo Mumbai train data added to the empty database.")
        if seed_default_account(db):
            logger.info("Configured default account created.")
    yield


tags_metadata = [
    {"name": "Users", "description": "Register, log in and view your account."},
    {"name": "Trains", "description": "List, search and view trains."},
    {"name": "Stations", "description": "Station information."},
    {"name": "Routes & Live Location", "description": "Train routes and DEMO live location, next station and ETA."},
    {"name": "Favorites", "description": "Your favorite trains (login required)."},
    {"name": "Railway Q&A", "description": "Ask questions using live railway MCP data."},
    {"name": "Simulated Train Replay", "description": "Historical playback of simulated Mumbai suburban positions."},
    {"name": "Health", "description": "Service health check."},
]

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Backend of the **Train Radar** college project.\n\n"
        f"**{DEMO_DATA_NOTICE}**"
    ),
    openapi_tags=tags_metadata,
    lifespan=lifespan,
)

# CORS lets a browser frontend running on another address call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """422 errors, without echoing back the submitted values (they could contain passwords)."""
    errors = [
        {"loc": list(error["loc"]), "msg": error["msg"], "type": error["type"]}
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})


@app.exception_handler(SQLAlchemyError)
async def database_error_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    """Log database problems on the server but never leak details to the client."""
    logger.exception("Database error")
    return JSONResponse(status_code=500, content={"detail": "A database error occurred."})


app.include_router(users.router, prefix=API_V1_PREFIX)
app.include_router(trains.router, prefix=API_V1_PREFIX)
app.include_router(stations.router, prefix=API_V1_PREFIX)
app.include_router(routes.router, prefix=API_V1_PREFIX)
app.include_router(favorites.router, prefix=API_V1_PREFIX)
app.include_router(qa.router, prefix=API_V1_PREFIX)
app.include_router(replay.router, prefix=API_V1_PREFIX)


@app.get(f"{API_V1_PREFIX}/health", response_model=HealthResponse, tags=["Health"], summary="Health check")
def health_check() -> HealthResponse:
    return HealthResponse(status="ok", service=settings.app_name)


@app.get("/", include_in_schema=False)
def root():
    """Serve the dashboard at the Render service URL."""
    if DASHBOARD_FILE.is_file():
        return FileResponse(DASHBOARD_FILE, media_type="text/html")
    return {
        "service": settings.app_name,
        "docs": "/docs",
        "redoc": "/redoc",
        "notice": DEMO_DATA_NOTICE,
    }
