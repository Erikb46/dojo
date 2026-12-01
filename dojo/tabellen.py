"""Markdown-Tabellen und deutsche Zahlen lesen."""
from __future__ import annotations

import re


def zahl(s: str | None) -> float | None:
    """Deutsche Zahl: '1.500' → 1500, '45,00' → 45, '7,5 h' → 7.5."""
    if s is None:
        return None
    m = re.search(r"-?\d[\d.']*(?:,\d+)?", s.replace(" ", "").replace(" ", ""))
    if not m:
        return None
    t = m.group(0).replace("'", "")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        return None


def clean(s: str) -> str:
    """Markdown-Auszeichnung und Wiki-Links aus einer Zelle entfernen."""
    s = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", s or "")
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    return s.replace("**", "").replace("`", "").strip()


def tabellen(text: str) -> list[tuple[str, list[str], list[dict]]]:
    """Alle Markdown-Tabellen eines Textes: (letzte Überschrift davor, Spaltenköpfe, Zeilen)."""
    out, heading = [], ""
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("#"):
            heading = ln.lstrip("#").strip()
        if ln.strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            header = [c.strip() for c in ln.strip().strip("|").split("|")]
            rows = []
            j = i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                cells = [c.strip() for c in lines[j].strip().strip("|").split("|")]
                cells += [""] * (len(header) - len(cells))
                row = dict(zip(header, cells))
                if any(v for v in row.values()):
                    rows.append(row)
                j += 1
            out.append((heading, header, rows))
            i = j
            continue
        i += 1
    return out
