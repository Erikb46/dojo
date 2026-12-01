"""Markdown-Tabellen im Datenordner lesen und zeilenweise ändern (ein Fakt, ein Ort)."""
from __future__ import annotations

import re
from datetime import date

from . import config
from .tabellen import clean as _clean, tabellen

_TRENN = re.compile(r"^\s*\|[\s:|-]+\|\s*$")


def text(name: str) -> str:
    p = config.US / name
    return p.read_text(encoding="utf-8") if p.exists() else ""


def tab(name: str, spalte: str) -> list[dict]:
    """Zeilen der ersten Tabelle, die diese Spalte hat."""
    for _, header, rows in tabellen(text(name)):
        if spalte in header:
            return [{k: _clean(v) for k, v in r.items()} for r in rows]
    return []


def _zelle(s) -> str:
    return str(s if s is not None else "").replace("|", "/").replace("\n", " ").strip()


def _zellen(zeile: str, n: int) -> list[str]:
    c = [x.strip() for x in zeile.strip().strip("|").split("|")]
    return c + [""] * (n - len(c))


def _kopf(lines: list[str], spalte: str) -> tuple[int, list[str]]:
    for i in range(len(lines) - 1):
        if lines[i].strip().startswith("|") and _TRENN.match(lines[i + 1]):
            header = _zellen(lines[i], 0)
            if spalte in header:
                return i, header
    raise KeyError(f"Tabelle mit Spalte {spalte}")


def _schreiben(name: str, lines: list[str]) -> None:
    t = "\n".join(lines) + "\n"
    t = re.sub(r"(?m)^aktualisiert: .*$", "aktualisiert: " + date.today().isoformat(), t, count=1)
    (config.US / name).write_text(t, encoding="utf-8")


def zeile_neu(name: str, spalte: str, werte: dict, oben: bool = False) -> None:
    lines = text(name).splitlines()
    i, header = _kopf(lines, spalte)
    j = i + 2
    if not oben:
        while j < len(lines) and lines[j].strip().startswith("|"):
            j += 1
    lines.insert(j, "| " + " | ".join(_zelle(werte.get(h, "")) for h in header) + " |")
    _schreiben(name, lines)


def spalten_sicher(name: str, id_spalte: str, spalten: list[str]) -> None:
    """Fehlende Spalten hinten anhängen (Kopf, Trennzeile, alle Zeilen). Bestehende Köpfe bleiben unberührt."""
    lines = text(name).splitlines()
    i, header = _kopf(lines, id_spalte)
    neu = [s for s in spalten if s not in header]
    if not neu:
        return
    n = len(header)
    lines[i] = "| " + " | ".join(header + neu) + " |"
    lines[i + 1] = "|" + "---|" * (n + len(neu))
    j = i + 2
    while j < len(lines) and lines[j].strip().startswith("|"):
        lines[j] = "| " + " | ".join(_zellen(lines[j], n)[:n] + [""] * len(neu)) + " |"
        j += 1
    _schreiben(name, lines)


def zeile_aendern(name: str, id_spalte: str, id_wert: str, werte: dict) -> dict | None:
    spalten_sicher(name, id_spalte, list(werte))
    lines = text(name).splitlines()
    i, header = _kopf(lines, id_spalte)
    k = header.index(id_spalte)
    j = i + 2
    while j < len(lines) and lines[j].strip().startswith("|"):
        c = _zellen(lines[j], len(header))
        if c[k].upper() == id_wert.upper():
            for sp, v in werte.items():
                c[header.index(sp)] = _zelle(v)
            lines[j] = "| " + " | ".join(c) + " |"
            _schreiben(name, lines)
            return dict(zip(header, c))
        j += 1
    return None


def naechste_id(name: str, prefix: str) -> str:
    n = [int(m.group(1)) for r in tab(name, "ID") for m in [re.match(prefix + r"(\d+)$", r["ID"], re.I)] if m]
    return prefix + str(max(n, default=0) + 1)


def zeile_verschieben(name: str, id_spalte: str, id_wert: str, wohin: str, bezug: str | None = None) -> bool:
    """wohin: oben | unten | hoch | runter | vor (mit bezug = andere ID)."""
    lines = text(name).splitlines()
    i, header = _kopf(lines, id_spalte)
    k = header.index(id_spalte)
    a = i + 2
    b = a
    while b < len(lines) and lines[b].strip().startswith("|"):
        b += 1
    rows = lines[a:b]
    ids = [_zellen(r, len(header))[k].upper() for r in rows]
    if id_wert.upper() not in ids:
        return False
    pos = ids.index(id_wert.upper())
    row = rows.pop(pos)
    ids.pop(pos)
    if wohin == "oben":
        ziel = 0
    elif wohin == "unten":
        ziel = len(rows)
    elif wohin == "hoch":
        ziel = max(0, pos - 1)
    elif wohin == "runter":
        ziel = min(len(rows), pos + 1)
    elif wohin == "vor" and bezug and bezug.upper() in ids:
        ziel = ids.index(bezug.upper())
    else:
        return False
    rows.insert(ziel, row)
    _schreiben(name, lines[:a] + rows + lines[b:])
    return True
