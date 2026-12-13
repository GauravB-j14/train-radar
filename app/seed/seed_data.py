"""DEMO Mumbai suburban railway data.

IMPORTANT: everything here is sample data made for a college project.
Train numbers are fictional, timetables are made up, and the "live" positions
are fixed sample positions. Station coordinates are approximate.
This is NOT real-time railway data.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import LiveTrainLocation, Route, Station, Train, utc_now

# (name, code, latitude, longitude)
DEMO_STATIONS: list[tuple[str, str, float, float]] = [
    ("CSMT", "CSMT", 18.9398, 72.8355),
    ("Masjid", "MSD", 18.9469, 72.8386),
    ("Sandhurst Road", "SNRD", 18.9608, 72.8408),
    ("Byculla", "BY", 18.9767, 72.8325),
    ("Dadar", "DR", 19.0186, 72.8424),
    ("Matunga", "MTN", 19.0273, 72.8498),
    ("Sion", "SIN", 19.0396, 72.8617),
    ("Wadala Road", "VDLR", 19.0163, 72.8586),
    ("Kurla", "KRL", 19.0652, 72.8794),
    ("Vidyavihar", "VVH", 19.0791, 72.8975),
    ("Chembur", "CMBR", 19.0622, 72.9005),
    ("Ghatkopar", "GC", 19.0860, 72.9081),
    ("Vikhroli", "VK", 19.1106, 72.9262),
    ("Kanjurmarg", "KJRD", 19.1301, 72.9318),
    ("Bhandup", "BND", 19.1433, 72.9377),
    ("Nahur", "NHU", 19.1568, 72.9464),
    ("Mulund", "MLND", 19.1728, 72.9563),
    ("Thane", "TNA", 19.1860, 72.9756),
    ("Diva", "DIVA", 19.1853, 73.0430),
    ("Kalyan", "KYN", 19.2360, 73.1300),
    ("Mahim", "MM", 19.0410, 72.8402),
    ("Bandra", "BA", 19.0544, 72.8408),
    ("Khar Road", "KHAR", 19.0715, 72.8398),
    ("Santacruz", "STC", 19.0816, 72.8417),
    ("Vile Parle", "VLP", 19.0996, 72.8441),
    ("Andheri", "ADH", 19.1197, 72.8464),
    ("Jogeshwari", "JOS", 19.1360, 72.8494),
    ("Ram Mandir", "RMAR", 19.1507, 72.8500),
    ("Goregaon", "GMN", 19.1650, 72.8496),
    ("Malad", "MDD", 19.1864, 72.8486),
    ("Kandivali", "KILE", 19.2038, 72.8523),
    ("Borivali", "BVI", 19.2288, 72.8570),
    ("Dahisar", "DIC", 19.2500, 72.8590),
    ("Mira Road", "MIRA", 19.2813, 72.8686),
    ("Bhayandar", "BYR", 19.3106, 72.8517),
    ("Naigaon", "NIG", 19.3504, 72.8453),
    ("Vasai Road", "BSR", 19.3821, 72.8318),
    ("Nalasopara", "NSP", 19.4171, 72.8181),
    ("Virar", "VR", 19.4557, 72.8118),
    ("Vashi", "VSH", 19.0634, 72.9988),
    ("Panvel", "PNVL", 18.9910, 73.1185),
    ("Mumbai Central", "MMCT", 18.9690, 72.8194),
    ("Churchgate", "CCG", 18.9322, 72.8264),
]


@dataclass(frozen=True)
class DemoTrain:
    train_number: str
    train_name: str
    train_type: str
    status: str
    start_time: str  # "HH:MM" departure from the first station
    stops: list[tuple[str, int]]  # (station code, minutes after start)
    live_stop_index: int  # the train is between stops[i] and stops[i + 1]
    live_fraction: float  # 0.0 = at stops[i], 1.0 = at stops[i + 1]
    live_speed: float  # km/h


# The order of this list decides the train ids: the first train gets id 1, and so on.
DEMO_TRAINS: list[DemoTrain] = [
    DemoTrain(
        "90101", "CSMT - Kalyan Fast", "Fast", "Running", "08:00",
        [("CSMT", 0), ("BY", 8), ("DR", 16), ("KRL", 24), ("GC", 30), ("TNA", 42), ("DIVA", 55), ("KYN", 68)],
        live_stop_index=2, live_fraction=0.15, live_speed=45.0,
    ),
    DemoTrain(
        "90102", "Kalyan - CSMT Fast", "Fast", "Running", "09:30",
        [("KYN", 0), ("DIVA", 13), ("TNA", 26), ("GC", 38), ("KRL", 44), ("DR", 52), ("BY", 60), ("CSMT", 68)],
        live_stop_index=2, live_fraction=0.4, live_speed=52.0,
    ),
    DemoTrain(
        "90201", "CSMT - Thane Slow", "Slow", "Running", "08:15",
        [("CSMT", 0), ("MSD", 4), ("SNRD", 8), ("BY", 12), ("DR", 20), ("KRL", 32), ("GC", 38), ("TNA", 52)],
        live_stop_index=3, live_fraction=0.5, live_speed=32.0,
    ),
    DemoTrain(
        "90301", "Andheri - CSMT Harbour", "Slow", "Delayed", "08:30",
        [("ADH", 0), ("BA", 8), ("MM", 12), ("VDLR", 24), ("SNRD", 34), ("MSD", 38), ("CSMT", 42)],
        live_stop_index=1, live_fraction=0.5, live_speed=38.0,
    ),
    DemoTrain(
        "90401", "CSMT - Panvel Harbour", "Slow", "Running", "08:45",
        [("CSMT", 0), ("MSD", 4), ("SNRD", 8), ("VDLR", 16), ("KRL", 26), ("CMBR", 32), ("VSH", 45), ("PNVL", 62)],
        live_stop_index=4, live_fraction=0.3, live_speed=41.5,
    ),
    DemoTrain(
        "90501", "Churchgate - Virar Fast", "Fast", "Running", "08:20",
        [("CCG", 0), ("MMCT", 8), ("DR", 16), ("BA", 24), ("ADH", 32), ("BVI", 45), ("VR", 70)],
        live_stop_index=3, live_fraction=0.6, live_speed=62.0,
    ),
    DemoTrain(
        "90502", "Virar - Churchgate Fast", "Fast", "Scheduled", "18:00",
        [("VR", 0), ("BVI", 25), ("ADH", 38), ("BA", 46), ("DR", 54), ("MMCT", 62), ("CCG", 70)],
        live_stop_index=0, live_fraction=0.0, live_speed=0.0,
    ),
    DemoTrain(
        "90601", "Churchgate - Borivali AC Local", "AC Local", "Running", "09:00",
        [("CCG", 0), ("MMCT", 8), ("DR", 16), ("BA", 25), ("ADH", 35), ("BVI", 48)],
        live_stop_index=2, live_fraction=0.5, live_speed=55.0,
    ),
]


def _time_after(start: str, minutes: int) -> time:
    """Clock time that is `minutes` after `start` ("HH:MM")."""
    start_datetime = datetime.combine(date(2000, 1, 1), time.fromisoformat(start))
    return (start_datetime + timedelta(minutes=minutes)).time()


def _between(start: float, end: float, fraction: float) -> float:
    """A value `fraction` of the way from start to end."""
    return round(start + (end - start) * fraction, 6)


def seed_demo_data(db: Session) -> bool:
    """Fill an EMPTY database with demo data. Returns True if data was added.

    It is safe to call on every startup: if data already exists it does nothing.
    """
    # Keep older databases current as the station directory grows.
    existing_stations = {
        station.name.casefold(): station
        for station in db.scalars(select(Station)).all()
    }
    stations: dict[str, Station] = {}
    stations_added = False
    for name, code, latitude, longitude in DEMO_STATIONS:
        station = existing_stations.get(name.casefold())
        if station is None:
            station = Station(name=name, code=code, latitude=latitude, longitude=longitude)
            db.add(station)
            existing_stations[name.casefold()] = station
            stations_added = True
        stations[code] = station

    already_seeded = db.scalar(select(func.count()).select_from(Train))
    if already_seeded:
        if stations_added:
            db.commit()
        return stations_added

    for demo in DEMO_TRAINS:
        first_station = stations[demo.stops[0][0]]
        last_station = stations[demo.stops[-1][0]]
        train = Train(
            train_number=demo.train_number,
            train_name=demo.train_name,
            train_type=demo.train_type,
            source=first_station.name,
            destination=last_station.name,
            status=demo.status,
        )

        last_index = len(demo.stops) - 1
        for index, (code, minutes) in enumerate(demo.stops):
            train.routes.append(
                Route(
                    station=stations[code],
                    station_order=index + 1,
                    scheduled_arrival=None if index == 0 else _time_after(demo.start_time, minutes),
                    scheduled_departure=None if index == last_index else _time_after(demo.start_time, minutes + 1),
                )
            )

        # Demo position: somewhere between two consecutive stops.
        current = stations[demo.stops[demo.live_stop_index][0]]
        upcoming = stations[demo.stops[demo.live_stop_index + 1][0]]
        train.live_location = LiveTrainLocation(
            current_station=current.name,
            next_station=upcoming.name,
            latitude=_between(current.latitude, upcoming.latitude, demo.live_fraction),
            longitude=_between(current.longitude, upcoming.longitude, demo.live_fraction),
            speed=demo.live_speed,
            last_updated=utc_now(),
        )
        db.add(train)

    db.commit()
    return True
