from pathlib import Path
from contextlib import closing
from tempfile import TemporaryDirectory
import csv
import sqlite3

from physics import populate

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "output"
DB = DATA / "semiconductors.sqlite"
RAW_DB = DATA / "temporary.sqlite"
SQL = ROOT / "sql"


def sql(name):
    return (SQL / (name + ".sql")).read_text(encoding="utf-8")


def connect(path=DB, readonly=True):
    mode = "ro" if readonly else "rwc"
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=" + mode, uri=True)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    if readonly:
        db.execute("PRAGMA query_only=ON")
    return db


def quote(name):
    return '"' + name.replace('"', '""') + '"'


def inspect_tables(db):
    result = {}
    for (name,) in db.execute(
        "SELECT name FROM sqlite_schema WHERE type='table' ORDER BY name"
    ):
        table = quote(name)
        columns = list(map(dict, db.execute(f"PRAGMA table_info({table})")))
        for c in columns:
            field = quote(c["name"])
            c["missing"], c["distinct_non_null"] = db.execute(
                f"SELECT sum({field} IS NULL OR trim({field})=''),count(DISTINCT {field}) FROM {table}"
            ).fetchone()
            if c["type"] == "TEXT" and c["distinct_non_null"] <= 40:
                c["values"] = [
                    r[0]
                    for r in db.execute(
                        f"SELECT DISTINCT {field} FROM {table} ORDER BY 1"
                    )
                ]
        result[name] = dict(
            rows=db.execute(f"SELECT count(*) FROM {table}").fetchone()[0],
            columns=columns,
        )
    return result


def stage(db, folder):
    for path in sorted(folder.glob("*.csv")):
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f)
            fields = next(reader)
            columns = ", ".join(quote(c) + " TEXT" for c in fields)
            db.execute(f"CREATE TABLE {quote(path.stem)} ({columns})")
            placeholders = ",".join("?" for _ in fields)
            db.executemany(
                f"INSERT INTO {quote(path.stem)} VALUES ({placeholders})", reader
            )
    db.commit()
    return inspect_tables(db)


def validate(db):
    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise ValueError("Нарушена целостность базы данных")
    if db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Нарушено ограничение внешнего ключа")
    if (
        db.execute("SELECT count(*) FROM mobility_fit").fetchone()[0]
        != 2 * db.execute("SELECT count(*) FROM material").fetchone()[0]
    ):
        raise ValueError(
            "Для каждого материала требуются параметры подвижности электронов и дырок"
        )


def build(folder=DATA / "raw", data=DATA):
    if sqlite3.sqlite_version_info < (3, 37):
        raise RuntimeError("Требуется SQLite версии 3.37 или выше.")
    data.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=data) as temp:
        raw = Path(temp) / RAW_DB.name
        target = Path(temp) / DB.name
        with closing(connect(raw, False)) as db:
            profile = stage(db, folder)
        with closing(connect(target, False)) as db:

            def index(a, b):
                return complex(float(a), float(b)) ** 0.5

            db.create_function("real_index", 2, lambda a, b: index(a, b).real)
            db.create_function("imag_index", 2, lambda a, b: index(a, b).imag)
            db.execute("ATTACH DATABASE ? AS raw", (str(raw),))
            try:
                db.executescript(
                    "BEGIN IMMEDIATE;\n" + sql("schema") + "\n" + sql("load")
                )
                for a, b in [
                    ("sources", "source"),
                    ("materials", "material"),
                    ("dopants", "level"),
                    ("interface", "interface"),
                    ("mobility", "mobility_fit"),
                    ("spectra", "spectrum"),
                ]:
                    if (
                        db.execute(f"SELECT count(*) FROM {b}").fetchone()[0]
                        != profile[a]["rows"]
                    ):
                        raise ValueError(f"Не совпадает число строк в таблице {a}")
                populate(db)
                validate(db)
                db.commit()
            except Exception:
                db.rollback()
                raise
            db.execute("DETACH DATABASE raw")
        raw.replace(data / RAW_DB.name)
        target.replace(data / DB.name)
