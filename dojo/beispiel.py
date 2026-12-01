"""Beispieldaten aus example/ in den Datenordner kopieren. Platzhalter machen die Daten immer aktuell:

{{T}} heute, {{T+2}} in zwei Tagen, {{T-5}} vor fünf Tagen, {{M}} der laufende Monat (2026-01).
"""
from __future__ import annotations

import re
from datetime import date, timedelta
from pathlib import Path

from . import config


def aufloesen(text: str, heute: date) -> str:
    text = text.replace("{{M}}", heute.isoformat()[:7])
    return re.sub(r"\{\{T(?:([+-])(\d+))?\}\}",
                  lambda m: (heute + timedelta(days=int(m.group(2) or 0) * (-1 if m.group(1) == "-" else 1))).isoformat(), text)


def anlegen(ziel: Path, heute: date, quelle: Path | None = None) -> int:
    quelle = quelle or config.BEISPIEL
    ziel.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in sorted(quelle.glob("*.md")):
        (ziel / f.name).write_text(aufloesen(f.read_text(encoding="utf-8"), heute), encoding="utf-8")
        n += 1
    return n
