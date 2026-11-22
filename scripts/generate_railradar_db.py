"""
RailRadar - synthetic 24h GPS dataset for Mumbai suburban railways.
Lines: Western, Central (Main), Harbour, Trans-Harbour.
Output: railradar_mumbai.db (SQLite)

NOTE: Real train GPS is not public, so positions are simulated from a
physical motion model (accel / cruise / brake / dwell) along real station
coordinates (approximate, ~100-300 m). Re-run with other DATE / PING_SEC.
"""
import bisect, math, random, sqlite3, datetime as dt
from pathlib import Path

random.seed(42)
DATE = dt.date(2026, 11, 21)
PING_SEC = 20
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
DB = str(Path(__file__).resolve().parents[1] / "data" / "rail_database.db")

ST = {  # name: (lat, lon)
 "Churchgate": (18.9322, 72.8264), "Marine Lines": (18.9439, 72.8228),
 "Charni Road": (18.9525, 72.8183), "Grant Road": (18.9644, 72.8153),
 "Mumbai Central": (18.9696, 72.8196), "Mahalaxmi": (18.9826, 72.8230),
 "Lower Parel": (18.9972, 72.8301), "Elphinstone Road": (19.0072, 72.8330),
 "Dadar (WR)": (19.0178, 72.8431), "Matunga Road": (19.0272, 72.8408),
 "Mahim Junction": (19.0405, 72.8407), "Bandra": (19.0544, 72.8403),
 "Khar Road": (19.0715, 72.8398), "Santacruz": (19.0816, 72.8417),
 "Vile Parle": (19.0996, 72.8441), "Andheri": (19.1197, 72.8464),
 "Jogeshwari": (19.1360, 72.8494), "Ram Mandir": (19.1507, 72.8500),
 "Goregaon": (19.1650, 72.8496), "Malad": (19.1864, 72.8486),
 "Kandivali": (19.2038, 72.8523), "Borivali": (19.2307, 72.8567),
 "Dahisar": (19.2500, 72.8590), "Mira Road": (19.2813, 72.8686),
 "Bhayandar": (19.3106, 72.8517), "Naigaon": (19.3504, 72.8453),
 "Vasai Road": (19.3821, 72.8318), "Nalasopara": (19.4171, 72.8181),
 "Virar": (19.4559, 72.8118),
 "CSMT": (18.9398, 72.8355), "Masjid": (18.9519, 72.8366),
 "Sandhurst Road": (18.9608, 72.8400), "Byculla": (18.9766, 72.8326),
 "Chinchpokli": (18.9859, 72.8333), "Currey Road": (18.9948, 72.8336),
 "Parel": (19.0100, 72.8408), "Dadar (CR)": (19.0195, 72.8438),
 "Matunga": (19.0273, 72.8498), "Sion": (19.0396, 72.8617),
 "Kurla": (19.0653, 72.8794), "Vidyavihar": (19.0791, 72.8975),
 "Ghatkopar": (19.0860, 72.9082), "Vikhroli": (19.1106, 72.9262),
 "Kanjurmarg": (19.1301, 72.9318), "Bhandup": (19.1433, 72.9377),
 "Nahur": (19.1568, 72.9464), "Mulund": (19.1728, 72.9563),
 "Thane": (19.1860, 72.9757), "Kalwa": (19.1970, 73.0013),
 "Mumbra": (19.1890, 73.0240), "Diva": (19.1896, 73.0430),
 "Kopar": (19.2101, 73.0625), "Dombivli": (19.2183, 73.0866),
 "Thakurli": (19.2276, 73.0990), "Kalyan": (19.2350, 73.1305),
 "Dockyard Road": (18.9690, 72.8445), "Reay Road": (18.9757, 72.8458),
 "Cotton Green": (18.9862, 72.8457), "Sewri": (19.0000, 72.8570),
 "Wadala Road": (19.0163, 72.8589), "GTB Nagar": (19.0274, 72.8650),
 "Chunabhatti": (19.0507, 72.8714), "Tilak Nagar": (19.0696, 72.8892),
 "Chembur": (19.0627, 72.8995), "Govandi": (19.0555, 72.9156),
 "Mankhurd": (19.0462, 72.9322), "Vashi": (19.0634, 72.9987),
 "Sanpada": (19.0657, 73.0113), "Juinagar": (19.0553, 73.0197),
 "Nerul": (19.0338, 73.0189), "Seawoods-Darave": (19.0206, 73.0194),
 "CBD Belapur": (19.0235, 73.0394), "Kharghar": (19.0233, 73.0618),
 "Mansarovar": (19.0150, 73.0953), "Khandeshwar": (19.0050, 73.1066),
 "Panvel": (18.9892, 73.1100),
 "Airoli": (19.1565, 72.9994), "Rabale": (19.1393, 73.0038),
 "Ghansoli": (19.1230, 73.0073), "Kopar Khairane": (19.1029, 73.0114),
 "Turbhe": (19.0733, 73.0115),
}

WR = ["Churchgate","Marine Lines","Charni Road","Grant Road","Mumbai Central","Mahalaxmi",
      "Lower Parel","Elphinstone Road","Dadar (WR)","Matunga Road","Mahim Junction","Bandra",
      "Khar Road","Santacruz","Vile Parle","Andheri","Jogeshwari","Ram Mandir","Goregaon",
      "Malad","Kandivali","Borivali","Dahisar","Mira Road","Bhayandar","Naigaon",
      "Vasai Road","Nalasopara","Virar"]
CR = ["CSMT","Masjid","Sandhurst Road","Byculla","Chinchpokli","Currey Road","Parel",
      "Dadar (CR)","Matunga","Sion","Kurla","Vidyavihar","Ghatkopar","Vikhroli","Kanjurmarg",
      "Bhandup","Nahur","Mulund","Thane","Kalwa","Mumbra","Diva","Kopar","Dombivli",
      "Thakurli","Kalyan"]
HB = ["CSMT","Masjid","Sandhurst Road","Dockyard Road","Reay Road","Cotton Green","Sewri",
      "Wadala Road","GTB Nagar","Chunabhatti","Kurla","Tilak Nagar","Chembur","Govandi",
      "Mankhurd","Vashi","Sanpada","Juinagar","Nerul","Seawoods-Darave","CBD Belapur",
      "Kharghar","Mansarovar","Khandeshwar","Panvel"]
TH = ["Thane","Airoli","Rabale","Ghansoli","Kopar Khairane","Turbhe","Sanpada","Juinagar",
      "Nerul","Seawoods-Darave","CBD Belapur","Kharghar","Mansarovar","Khandeshwar","Panvel"]

LINES = {  # code: (name, stations, fast_stops or None, vmax_slow km/h, vmax_fast km/h, headway scale)
 "WR": ("Western", WR, ["Churchgate","Mumbai Central","Dadar (WR)","Bandra","Andheri",
        "Borivali","Bhayandar","Vasai Road","Virar"], 80, 105, 1.0),
 "CR": ("Central", CR, ["CSMT","Byculla","Dadar (CR)","Kurla","Ghatkopar","Mulund",
        "Thane","Dombivli","Kalyan"], 80, 105, 1.0),
 "HB": ("Harbour", HB, None, 80, 80, 1.6),
 "TH": ("Trans-Harbour", TH, None, 80, 80, 1.6),
}

def hav(a, b):
    R = 6371000
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))

def bearing(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dl = math.radians(b[1] - a[1])
    y = math.sin(dl)*math.cos(p2)
    x = math.cos(p1)*math.sin(p2) - math.sin(p1)*math.cos(p2)*math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360) % 360

def headway_min(m, scale):
    """m = minutes since 00:00"""
    if 420 <= m < 660 or 1020 <= m < 1260: base = 5     # peaks
    elif 240 <= m < 330 or m >= 1350 or m < 60: base = 15
    else: base = 9
    return base * scale

def departures(scale):
    out, m = [], 0.0
    while m < 50: out.append(m); m += headway_min(m, scale)       # late-night tail
    m = 240.0
    while m < 1439: out.append(m); m += headway_min(m, scale)
    return out

def simulate(path, stops, vmax_kmh, t0):
    """yield (t_abs_sec, lat, lon, speed_kmh, heading) rows for one trip"""
    pts = [ST[n] for n in path]
    cum = [0.0]
    for i in range(1, len(pts)): cum.append(cum[-1] + hav(pts[i-1], pts[i]) * 1.03)
    stop_s = [cum[path.index(n)] for n in stops]
    A, D = 0.9, 1.0                                    # m/s^2
    legs, t = [], 0.0                                  # (t_start, t_end, s0, D, vpk, tacc, tcru)
    for i in range(len(stop_s) - 1):
        dist = stop_s[i+1] - stop_s[i]
        vm = vmax_kmh / 3.6 * random.uniform(0.85, 1.0)
        vpk = min(vm, math.sqrt(2*dist*A*D/(A+D)))
        tacc, tdec = vpk/A, vpk/D
        dcru = dist - vpk**2/(2*A) - vpk**2/(2*D)
        tcru = dcru / vpk
        legs.append((t, t+tacc+tcru+tdec, stop_s[i], dist, vpk, tacc, tcru))
        t += tacc + tcru + tdec + random.uniform(28, 45)   # dwell
    t_end = legs[-1][1]
    k, off = 0, random.uniform(0, PING_SEC)
    while True:
        tt = off + k*PING_SEC; k += 1
        if tt > t_end + PING_SEC: break
        s, v = None, 0.0
        for (a, b, s0, dist, vpk, ta, tc) in legs:
            if a <= tt <= b:
                tau = tt - a
                if tau < ta: v = A*tau; s = s0 + 0.5*A*tau**2
                elif tau < ta + tc: v = vpk; s = s0 + vpk**2/(2*A) + vpk*(tau-ta)
                else:
                    r = tau - ta - tc; v = vpk - D*r
                    s = s0 + vpk**2/(2*A) + vpk*tc + vpk*r - 0.5*D*r*r
                break
        if s is None:                                   # dwelling at a station
            prev = [l for l in legs if l[1] < tt]
            s = (prev[-1][2] + prev[-1][3]) if prev else 0.0
        s = min(max(s, 0), cum[-1])
        i = min(max(bisect.bisect_right(cum, s) - 1, 0), len(pts) - 2)
        f = (s - cum[i]) / (cum[i+1] - cum[i])
        lat = pts[i][0] + f*(pts[i+1][0] - pts[i][0])
        lon = pts[i][1] + f*(pts[i+1][1] - pts[i][1])
        lat += random.gauss(0, 4) / 111_000                # ~4 m GPS noise
        lon += random.gauss(0, 4) / (111_000 * math.cos(math.radians(lat)))
        kmh = max(0.0, v*3.6 + random.gauss(0, 0.7)) if v > 0.3 else 0.0
        yield t0 + tt, lat, lon, round(kmh, 1), round(bearing(pts[i], pts[i+1]), 0)

def main():
    con = sqlite3.connect(DB); cur = con.cursor()
    cur.executescript("""
    DROP TABLE IF EXISTS train_positions; DROP TABLE IF EXISTS trips;
    DROP TABLE IF EXISTS line_stations; DROP TABLE IF EXISTS stations; DROP TABLE IF EXISTS lines;
    CREATE TABLE lines(line_code TEXT PRIMARY KEY, name TEXT);
    CREATE TABLE stations(station_id INTEGER PRIMARY KEY, name TEXT UNIQUE, latitude REAL, longitude REAL);
    CREATE TABLE line_stations(line_code TEXT, seq INTEGER, station_id INTEGER, is_fast_stop INTEGER,
                               PRIMARY KEY(line_code, seq));
    CREATE TABLE trips(trip_id INTEGER PRIMARY KEY, train_no TEXT, line_code TEXT, service_type TEXT,
                       origin TEXT, destination TEXT, direction TEXT, scheduled_departure TEXT);
    CREATE TABLE train_positions(id INTEGER PRIMARY KEY, trip_id INTEGER REFERENCES trips(trip_id),
                       ts_unix INTEGER, ts_local TEXT, latitude REAL, longitude REAL,
                       speed_kmh REAL, heading_deg REAL);
    """)
    sid = {}
    for i, (n, (la, lo)) in enumerate(ST.items(), 1):
        sid[n] = i; cur.execute("INSERT INTO stations VALUES(?,?,?,?)", (i, n, la, lo))
    for code, (name, sts, fast, *_r) in LINES.items():
        cur.execute("INSERT INTO lines VALUES(?,?)", (code, name))
        for seq, n in enumerate(sts, 1):
            cur.execute("INSERT INTO line_stations VALUES(?,?,?,?)",
                        (code, seq, sid[n], int(bool(fast) and n in fast)))
    base = dt.datetime.combine(DATE, dt.time(0, 0), tzinfo=IST).timestamp()
    trip_id = 0
    for code, (name, sts, fast, vs, vf, scale) in LINES.items():
        for direction, path in (("DOWN", sts), ("UP", sts[::-1])):
            for n, m in enumerate(departures(scale)):
                is_fast = bool(fast) and n % 2 == 0
                stops = [x for x in path if x in fast] if is_fast else path
                trip_id += 1
                t0 = base + m*60
                dep = dt.datetime.fromtimestamp(t0, IST).strftime("%Y-%m-%d %H:%M:%S")
                cur.execute("INSERT INTO trips VALUES(?,?,?,?,?,?,?,?)",
                            (trip_id, f"{code}-{trip_id:04d}", code, "FAST" if is_fast else "SLOW",
                             path[0], path[-1], direction, dep))
                rows = []
                for ts, la, lo, v, h in simulate(path, stops, vf if is_fast else vs, t0):
                    loc = dt.datetime.fromtimestamp(ts, IST).strftime("%Y-%m-%d %H:%M:%S")
                    rows.append((trip_id, int(ts), loc, round(la, 6), round(lo, 6), v, h))
                cur.executemany("INSERT INTO train_positions(trip_id,ts_unix,ts_local,latitude,longitude,"
                                "speed_kmh,heading_deg) VALUES(?,?,?,?,?,?,?)", rows)
    cur.executescript("""
    CREATE INDEX idx_pos_ts ON train_positions(ts_unix);
    CREATE INDEX idx_pos_trip_ts ON train_positions(trip_id, ts_unix);
    CREATE VIEW v_positions AS
      SELECT t.train_no, t.line_code, t.service_type, t.direction, p.ts_local,
             p.latitude, p.longitude, p.speed_kmh, p.heading_deg
      FROM train_positions p JOIN trips t USING(trip_id);
    """)
    con.commit(); con.execute("VACUUM"); con.close()

if __name__ == "__main__":
    main()
