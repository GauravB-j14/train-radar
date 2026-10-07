# Train Radar – Backend

Backend REST API for **Train Radar**, a college project for tracking trains.

> The train locations, timetables and train numbers are sample data
> for Mumbai suburban trains. They are **not** real-time railway data.

## 1. Project description
A FastAPI server with a SQLite database. A frontend (for example a Leaflet map) can
call it to search trains, see routes and stations, show a (demo) train marker and save favorite trains.

## 2. Features
- User registration and login with JWT tokens
- Train search, details, pagination and filters
- Stations and ordered train routes
- Demo live location, current station, next station and approximate ETA
- Favorite trains per user
- Demo Mumbai local-train data, seeded automatically
- Swagger / ReDoc documentation
- Automated tests (pytest) using a separate test database
- Live-data code separated in a service, so a real provider can be added later

## 3. Technology stack
Python 3.12+, FastAPI, Uvicorn, SQLite, SQLAlchemy 2.x, Pydantic 2.x,
PyJWT (tokens), PBKDF2 (password hashing, built into Python), python-multipart, pytest, httpx.

## 4. Folder structure
```text
train-radar-backend/
├── app/
│   ├── main.py            # creates the app, connects everything
│   ├── config.py          # settings from environment variables
│   ├── database.py        # SQLite connection + sessions
│   ├── models.py          # database tables
│   ├── schemas.py         # request/response shapes
│   ├── crud.py            # database queries
│   ├── auth.py             # password hashing + JWT
│   ├── dependencies.py    # current user, DB session, live-data service
│   ├── routers/           # API endpoints
│   ├── services/          # live location + ETA logic
│   └── seed/               # demo data
├── tests/
├── .env.example
├── requirements.txt
├── pytest.ini
├── run.py
└── README.md
```

## 5. Virtual environment
```bash
python -m venv venv
source venv/bin/activate
```
(On Windows: `venv\Scripts\activate`.) Run `deactivate` to leave it.

## 6. Install dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

## 7. Environment variables
```bash
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
```
Paste the printed text after `SECRET_KEY=` in `.env`.
Never share or commit `.env`.

| Variable | Meaning | Default |
|---|---|---|
| `SECRET_KEY` | Signs login tokens | random temporary key |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime | `60` |
| `DATABASE_URL` | Database location | `sqlite:///./train_radar.db` |
| `CORS_ORIGINS` | Allowed frontend addresses (comma-separated) | localhost/127.0.0.1 ports 3000, 5500, 8080 |
| `SEED_DEMO_DATA` | Add demo data to an empty DB | `true` |

## 8. Database setup
There is nothing to do. On startup the server creates `train_radar.db`,
creates the tables and fills them with demo data (only if the DB is empty).
To start again from scratch, stop the server and delete `train_radar.db`.

## 9. Link to the server

https://train-radar.onrender.com
