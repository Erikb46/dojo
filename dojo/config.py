"""Konfiguration. Alles Fachliche (Ziele, Regeln, Punkte) steht als Markdown im Datenordner, nicht im Code.

Werte kommen aus Umgebungsvariablen oder aus einer Datei `.env` im Projektordner (siehe `.env.example`).
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _env_datei() -> None:
    f = ROOT / ".env"
    if not f.is_file():
        return
    for zeile in f.read_text(encoding="utf-8").splitlines():
        zeile = zeile.strip()
        if not zeile or zeile.startswith("#") or "=" not in zeile:
            continue
        k, v = zeile.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_env_datei()


def _pfad(name: str, standard: Path) -> Path:
    v = os.environ.get(name)
    return Path(v).expanduser() if v else standard


# Datenordner mit den Markdown-Tabellen (Aufgaben.md, Regeln.md, Tagebuch.md …)
US = _pfad("DOJO_DATA", ROOT / "data")
# ActivityWatch (optional): misst, woran am Rechner gearbeitet wird
AW_URL = os.environ.get("DOJO_AW", "http://127.0.0.1:5600")
# Zwischenspeicher für vergangene Tracking-Tage
CACHE = _pfad("DOJO_CACHE", US / ".cache" / "tage.json")
HOST = "127.0.0.1"
PORT = int(os.environ.get("DOJO_PORT", "8765"))
WEB = ROOT / "web"
BEISPIEL = ROOT / "example"
