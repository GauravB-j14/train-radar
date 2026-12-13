# Train Radar

Train Radar is a college project that demonstrates train search, route planning, and train tracking on a map. It combines a FastAPI backend, a SQLite database, and a browser dashboard.

## Features

- Search trains and stations, and view train routes
- Plan journeys with direct or connecting routes
- View train locations and estimated arrival times
- Create an account and save favorite trains
- Ask railway questions
- View simulated train movements with the replay feature

## Technology

- Python, FastAPI, SQLAlchemy, and SQLite
- HTML, CSS, JavaScript, and Leaflet maps
- JWT authentication

## Run locally

1. Install Python and the dependencies:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and adjust the settings as needed.

3. Start the backend:

   ```bash
   python run.py
   ```

4. Open the dashboard in a browser. The API documentation is available at `http://localhost:8000/docs`.

The database and sample data are initialized by the application on startup. Run automated checks with `pytest -v`.

## Project structure

- `app/` - API, database models, authentication, and services
- `frontend/index.html` - browser dashboard
- `docs/index.html` - dashboard copy for static hosting
- `data/rail_database.db` - simulated train replay data
- `tests/` - API tests

## Data note

Mumbai train and replay data included with the project is simulated or sample data. It should not be treated as official train schedules, live GPS, or travel advice. Optional live status and Q&A features rely on third-party services and may be unavailable or delayed.
