"""Read-only access to the bundled simulated Mumbai train replay dataset."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "rail_database.db"
IST = timezone(timedelta(hours=5, minutes=30))
REPLAY_DAY = "2026-11-21"


def _connect():
    return sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)


def get_adjacent_stations(station_name: str) -> list[dict]:
    """Get the previous and next stations in the bundled route sequence."""
    with _connect() as db:
        rows = db.execute(
            """SELECT s.name, ls.line_code, l.name, ls.seq,
                      prev.name, next.name
               FROM stations s
               JOIN line_stations ls ON ls.station_id = s.station_id
               JOIN lines l ON l.line_code = ls.line_code
               LEFT JOIN line_stations prev_ls
                 ON prev_ls.line_code = ls.line_code AND prev_ls.seq = ls.seq - 1
               LEFT JOIN stations prev ON prev.station_id = prev_ls.station_id
               LEFT JOIN line_stations next_ls
                 ON next_ls.line_code = ls.line_code AND next_ls.seq = ls.seq + 1
               LEFT JOIN stations next ON next.station_id = next_ls.station_id
               WHERE lower(s.name) = lower(?)
               ORDER BY ls.line_code""",
            (station_name.strip(),),
        ).fetchall()
    return [
        {"station": row[0], "line_code": row[1], "line_name": row[2],
         "previous": row[4], "next": row[5]}
        for row in rows
    ]


def find_station_name(question: str) -> str | None:
    """Find the longest bundled station name mentioned in a question."""
    with _connect() as db:
        names = [row[0] for row in db.execute("SELECT name FROM stations")]
    lowered = question.casefold()
    matches = [name for name in names if name.casefold() in lowered]
    return max(matches, key=len) if matches else None


def get_replay_summary():
    with _connect() as db:
        lines = [
            {"code": row[0], "name": row[1]}
            for row in db.execute("SELECT line_code, name FROM lines ORDER BY line_code")
        ]
        trip_count = db.execute("SELECT COUNT(*) FROM trips").fetchone()[0]
        station_count = db.execute("SELECT COUNT(*) FROM stations").fetchone()[0]
        position_count = db.execute("SELECT COUNT(*) FROM train_positions").fetchone()[0]
    return {
        "date": REPLAY_DAY,
        "timezone": "Asia/Kolkata",
        "lines": lines,
        "trip_count": trip_count,
        "station_count": station_count,
        "position_count": position_count,
        "is_simulated": True,
        "notice": "Simulated replay data. These are not live train locations.",
    }


def get_replay_positions(at: datetime, line_code: str | None = None):
    target = at.replace(tzinfo=at.tzinfo or IST).timestamp()
    query = """
        WITH nearby AS (
          SELECT t.trip_id, t.train_no, t.line_code, l.name AS line_name,
                 t.service_type, t.origin, t.destination, t.direction, t.scheduled_departure,
                 p.ts_local, p.latitude, p.longitude, p.speed_kmh, p.heading_deg,
                 ROW_NUMBER() OVER (
                   PARTITION BY t.trip_id ORDER BY ABS(p.ts_unix - ?)
                 ) AS rn
          FROM train_positions p
          JOIN trips t ON t.trip_id = p.trip_id
          JOIN lines l ON l.line_code = t.line_code
          WHERE p.ts_unix BETWEEN ? AND ?
            AND (? IS NULL OR t.line_code = ?)
        )
        SELECT trip_id, train_no, line_code, line_name, service_type,
               origin, destination, direction, scheduled_departure, ts_local, latitude, longitude,
               speed_kmh, heading_deg
        FROM nearby WHERE rn = 1 ORDER BY line_code, train_no
    """
    with _connect() as db:
        db.row_factory = sqlite3.Row
        rows = db.execute(query, (target, target - 20, target + 20, line_code, line_code)).fetchall()
    return {
        "at": at.isoformat(),
        "line": line_code,
        "is_simulated": True,
        "notice": "Simulated replay data. These are not live train locations.",
        "items": [dict(row) for row in rows],
    }


def get_replay_trip_details(trip_ids: list[int]) -> list[dict]:
    """Return identifying details for saved trips in the bundled replay database."""
    if not trip_ids:
        return []
    placeholders = ",".join("?" for _ in trip_ids)
    query = f"""
        SELECT t.trip_id, t.train_no, t.line_code, l.name AS line_name,
               t.service_type, t.origin, t.destination, t.direction
        FROM trips t JOIN lines l ON l.line_code = t.line_code
        WHERE t.trip_id IN ({placeholders})
        ORDER BY t.line_code, t.train_no
    """
    with _connect() as db:
        rows = db.execute(query, trip_ids).fetchall()
    columns = (
        "trip_id", "train_no", "line_code", "line_name",
        "service_type", "origin", "destination", "direction",
    )
    return [dict(zip(columns, row)) for row in rows]
