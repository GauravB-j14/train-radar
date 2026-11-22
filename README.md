# Train Radar – Backend

Backend REST API for **Train Radar**, a college project for tracking trains.

> ⚠️ **DEMO DATA.** The train locations, timetables and train numbers are sample data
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

## 5. Installation (Termux on Android)
```bash
pkg update && pkg upgrade
pkg install python git
# only if "pip" is missing:  pkg install python-pip
```
Go into the project folder:
```bash
cd train-radar-backend
```

## 6. Virtual environment
```bash
python -m venv venv
source venv/bin/activate
```
(On Windows: `venv\Scripts\activate`.) Run `deactivate` to leave it.

## 7. Install dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```
If installing `pydantic-core` fails in Termux (it may need to be compiled), run
`pkg install rust binutils clang make` and try `pip install -r requirements.txt` again.
The first build can take several minutes.

## 8. Environment variables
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
| `RAILWAY_MCP_URL` | Indian Railway MCP Streamable HTTP endpoint | `https://indian-railways-live-status.fastmcp.app/mcp` |
| `GEMINI_API_KEY` | Gemini key for custom AI Q&A | empty until configured |
| `GEMINI_MODEL` | Gemini model used for Q&A | `gemini-3.8-flash` |

## 9. Database setup
There is nothing to do. On startup the server creates `train_radar.db`,
creates the tables and fills them with demo data (only if the DB is empty).
To start again from scratch, stop the server and delete `train_radar.db`.

## 10. Run the server
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
(or `python run.py`).

## 11. Swagger documentation
- Swagger UI: http://localhost:8000/docs (use the **Authorize** button: username = your email)
- ReDoc: http://localhost:8000/redoc

## 12. API endpoints (base: `/api/v1`)
| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/health` | – | Health check |
| POST | `/users/register` | – | Create account |
| POST | `/users/login` | – | Login (form: `username`=email, `password`) |
| GET | `/users/me` | ✅ | Current user |
| GET | `/trains` | – | List (`page`, `limit`, `search`, `train_type`, `status`) |
| GET | `/trains/search?q=` | – | Search name/number |
| GET | `/trains/number/{train_number}` | – | Train by number |
| GET | `/trains/{train_id}` | – | Train details + stops |
| GET | `/trains/{train_id}/delay-prediction` | – | Returns 501 (not implemented) |
| GET | `/stations` | – | List (`search`) |
| GET | `/stations/{station_id}` | – | Station details |
| GET | `/stations/code/{code}` | – | Station by code |
| GET | `/routes/train/{train_id}` | – | Ordered route |
| GET | `/routes/live/{train_id}` | – | Demo live location |
| GET | `/routes/mcp/live/number/{train_number}` | – | Live running status via Indian Railway MCP (`date` optional, `YYYY-MM-DD`) |
| GET | `/routes/live/{train_id}/next-station` | – | Next station |
| GET | `/routes/live/{train_id}/eta` | – | Approximate ETA |
| GET | `/favorites` | ✅ | My favorites |
| POST | `/favorites/{train_id}` | ✅ | Add favorite |
| DELETE | `/favorites/{train_id}` | ✅ | Remove favorite |

## 13. Testing
```bash
pytest -v
```
Tests use a temporary database, so your real `train_radar.db` is never touched.

## 14. About the demo data
- 21 Mumbai stations with approximate coordinates and 8 demo trains (train numbers are fictional).
- Each train has a fixed sample position between two stations. The position does not move.
- Live responses contain `"is_demo": true`, `"data_source": "demo"` and a `notice`.
- The ETA is calculated as *straight-line distance ÷ speed*. It is **not** an official ETA.
- Train IDs follow the order in `app/seed/seed_data.py` (train 1 = CSMT - Kalyan Fast).

## 15. Future: real-time railway data
`app/services/train_service.py` defines the interface `TrainService`. Today `DemoTrainService`
implements it. Later: write a `RealTimeTrainService` that calls an official provider, then return it
from `get_train_service()` in `app/dependencies.py`. The API responses stay the same, so the frontend
does not need to change.

## 16. Future: AI delay prediction
`GET /api/v1/trains/{train_id}/delay-prediction` is reserved and returns HTTP 501.
A real model needs real historical data. No fake AI is included.


## Railway MCP data source

The backend connects to the hosted, read-only Indian Railways MCP server at
https://indian-railways-live-status.fastmcp.app/mcp. It supplies live train status,
route and station search tools used by the dashboard and railway Q&A. Set
RAILWAY_MCP_URL in .env to use a different compatible Streamable HTTP MCP endpoint.
Provider data comes from third-party sources and may be delayed or approximate.

## Custom railway Q&A

Ask Railways uses the Gemini API for custom questions and follow-ups. It can call
read-only railway MCP tools for current train status, routes, and station/train
searches. Add GEMINI_API_KEY to your local .env file; never put the key in
frontend code or commit .env. Questions and chat history are sent to Google
Gemini, and live lookup requests go to the configured third-party railway MCP.



## Plan a Journey

The dashboard planner searches for direct routes between stations in the local
Mumbai demo dataset and draws the selected route through its ordered station
coordinates. It is sample route data; the map line is an approximate station path,
not live track geometry or a real-time Mumbai-to-Surat timetable.

## Mumbai suburban replay dataset

data/rail_database.db contains 186,481 simulated train-position samples for 2026-11-21 across Western, Central, Harbour, and Trans-Harbour lines. Open **Train Replay** on the dashboard to select a line and time and see the simulated positions on the map. The dashboard preview map and its train/station counts now use this replay dataset. This is generated demo/replay data, not live GPS. Regenerate it with `python scripts/generate_railradar_db.py`.

