"""Создание базы данных и построение графиков."""

import argparse
import csv
import json
import sys
from contextlib import closing

from database import OUT, SQL, build, connect, sql, validate
from physics import contact_pair, equilibrium, inputs


def export(db, name, file):
    rows = db.execute(sql("q_" + name))
    writer = csv.writer(file)
    writer.writerow([col[0] for col in rows.description])
    writer.writerows(rows)


def analyze(db):
    from figures import plot_all

    plot_all(db)
    for name in ("doping", "solver"):
        with (OUT / f"{name}.csv").open("w", encoding="utf-8", newline="") as file:
            export(db, name, file)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action")
    subs.add_parser("build", help="Создать базу данных")
    subs.add_parser("plot", help="Построить графики и выгрузить таблицы")
    subs.add_parser("check", help="Проверить целостность базы данных")
    query = subs.add_parser("query", help="Выполнить SQL-запрос")
    query.add_argument("name", choices=sorted(p.stem[2:] for p in SQL.glob("q_*.sql")))
    dope = subs.add_parser("dope", help="Рассчитать параметры легированного материала")
    dope.add_argument("host")
    dope.add_argument("symbol")
    dope.add_argument("role", choices=["A", "D"])
    dope.add_argument("density", type=float, help="Концентрация примеси, см⁻³")
    pin = subs.add_parser("pin", help="Рассчитать контактную разность потенциалов")
    pin.add_argument("--acceptor", default="Zn")
    pin.add_argument("--na", type=float, default=1e17)
    pin.add_argument("--donor", default="Si")
    pin.add_argument("--nd", type=float, default=1e16)
    args = parser.parse_args()

    if args.action in (None, "build"):
        build()
    if args.action == "build":
        return

    with closing(connect()) as db:
        try:
            if args.action in (None, "plot"):
                analyze(db)
            elif args.action == "check":
                validate(db)
                print("Проверка пройдена.")
            elif args.action == "query":
                export(db, args.name, sys.stdout)
            elif args.action == "dope":
                level = db.execute(
                    "SELECT * FROM level WHERE host=? AND symbol=? AND role=?",
                    (args.host, args.symbol, args.role),
                ).fetchone()
                if not level:
                    parser.error("Для указанного материала и примеси нет данных.")
                materials, fits = inputs(db)
                result = equilibrium(materials[args.host], level, args.density, fits)
                result["ionized_cm3"] = result["ionized_fraction"] * args.density
                print(json.dumps(result, indent=2))
            elif args.action == "pin":
                result = contact_pair(db, args.acceptor, args.na, args.donor, args.nd)
                print(json.dumps(result, indent=2, ensure_ascii=False))
        except ValueError as exc:
            parser.error(str(exc))


if __name__ == "__main__":
    main()
