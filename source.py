"""SD-01 V1. See docs/data.md §§ 'Контракт исходных файлов', 'Расхождения'."""
import csv
import hashlib
import json
import sqlite3
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REG = ROOT / "docs/archive.csv"
HEADER = ("system_id,last_reported,station_id,num_bikes_available,num_docks_available,"
          "is_installed,is_renting,is_returning,name,short_name,address,lat,lon,region_id,capacity").split(",")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def save(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def registry():
    with REG.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    require([int(r["month"]) for r in rows] == list(range(1, 13)), "Invalid register")
    return rows


def fetch(folder, r):
    path = folder / r["url"].split("/")[-1]
    if not path.exists():
        for attempt in range(3):
            part = path.with_suffix(f".{time.time_ns()}.part")
            try:
                with urllib.request.urlopen(r["url"] + ("?download=1" if attempt else ""), timeout=45) as response, part.open("xb") as f:
                    while block := response.read(1024 * 512):
                        f.write(block)
                break
            except OSError:
                if path.exists():
                    validate(path, r)
                    return path
                if attempt == 2:
                    raise
                time.sleep(2**attempt)
        validate(part, r)
        if not path.exists():
            part.rename(path)
    validate(path, r)
    return path


def validate(path, r):
    actual = sha(path)
    require(path.stat().st_size == int(r["bytes"]) and actual == r["sha256"],
            f"{path.name}: expected {r['bytes']} bytes SHA256 {r['sha256']}, "
            f"got {path.stat().st_size} and {actual}. Preserve file and investigate version.")


def ingest(path, month, db):
    coords, stamps, systems, seen = {}, set(), set(), set()
    anomalies, batch = [], []
    diff = flags = rows = 0
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, strict=True)
        require(next(reader, None) == HEADER, "Unexpected header")
        for rows, fields in enumerate(reader, 1):
            try:
                system, t, sid, bikes, docks, install, _, returns, name, _, _, lat, lon, _, cap = fields
                systems.add(system)
                if t not in stamps:
                    dt = datetime.fromisoformat(t)
                    require(dt.year == 2025 and dt.month == month and dt.minute % 5 == 0
                            and dt.second == 0 and dt.strftime("%Y-%m-%d %H:%M:%S") == t, t)
                    stamps.add(t)
                i, b, d, c = map(int, (sid, bikes, docks, cap))
                xy = float(lat), float(lon)
                require(53 < xy[0] < 54 and -7 < xy[1] < -6 and coords.setdefault(i, xy) == xy,
                        "Coordinate mismatch")
                require(c > 0 and min(b, d) >= 0 and install in ("true", "false")
                        and returns in ("true", "false"), "Invalid status or count")
                key = (t, i)
                require(key not in seen, "Duplicate station/time")
                seen.add(key)
                closed = install != "true" or returns != "true"
                flags += returns == "false" or returns != install
                diff += b + d != c
                bad = max(b, d) > c
                if bad:
                    anomalies.append(rows)
                # Full original values remain in the byte-verified CSV at logical record n.
                batch.append((t, i, rows, d, c, *xy, 2 if closed else int(d == 0), bad))
                if len(batch) == 8192:
                    db.executemany("INSERT INTO obs VALUES(?,?,?,?,?,?,?,?,?)", batch)
                    batch.clear()
            except (ValueError, OverflowError) as e:
                raise ValueError(f"{path.name} record {rows}: {e}") from e
    db.executemany("INSERT INTO obs VALUES(?,?,?,?,?,?,?,?,?)", batch)
    require(len(systems) == 1 and "" not in systems, "Expected one system")
    return dict(rows=rows, timestamps=len(stamps), stations=len(coords), invalid=0,
                not_returning_or_flag_mismatch=flags, inventory_sum_diff=diff,
                over_capacity=len(anomalies), suspect=anomalies, system=systems.pop())


def compare(profile, r):
    for k, v in profile.items():
        if k in r and r[k]:
            require(v == int(r[k]), f"Month {r['month']} {k}: expected {r[k]}, got {v}")


def check(data, out):
    data.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True)
    marker = out / "INCOMPLETE"
    marker.touch()
    audit = []
    db = sqlite3.connect(out / "archive.db")
    db.execute("CREATE TABLE obs(t TEXT,i INT,n INT,d INT,c INT,lat REAL,lon REAL,"
               "status INT,bad INT,PRIMARY KEY(t,i)) WITHOUT ROWID")
    for r in registry():
        m = int(r["month"])
        path = fetch(data, r)
        print("Checking", path.name, flush=True)
        with db:
            profile = ingest(path, m, db)
            compare(profile, r)
            require(not audit or profile["system"] == audit[0]["system"], "System changed")
            profile.update(month=m, sha256=r["sha256"], file=path.name,
                           obtained=datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat())
            audit.append(profile)
            print(m, profile["rows"], "verified", flush=True)
    db.close()
    save(out / "audit.json", audit)
    save(out / "manifest.json", {p.name: sha(p) for p in (out / "archive.db", out / "audit.json", REG)})
    marker.unlink()


if __name__ == "__main__":
    check(Path("data"), Path("runs/source"))
