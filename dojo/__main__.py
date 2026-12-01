"""Aufruf: python -m dojo [init|serve|lage]"""
from __future__ import annotations

import sys
from datetime import date

from . import config


def cmd_init(ziel=None, heute: date | None = None) -> int:
    from . import beispiel
    ziel = ziel or config.US
    if ziel.exists() and any(ziel.glob("*.md")):
        print(f"In {ziel} liegen schon Daten. Nichts überschrieben.")
        return 1
    n = beispiel.anlegen(ziel, heute or date.today())
    print(f"{n} Dateien mit Beispieldaten angelegt in {ziel}")
    print("Start: python -m dojo serve")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    cmd = argv[0] if argv else "serve"
    if cmd == "init":
        return cmd_init()
    if cmd == "serve":
        if not (config.US / "Aufgaben.md").is_file():
            print(f"Im Datenordner {config.US} liegt noch nichts. Zuerst: python -m dojo init")
            return 1
        from . import server
        server.serve()
        return 0
    if cmd == "lage":
        from . import service
        print(service.dashboard_leicht(date.today()))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
