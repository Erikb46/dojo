"""Tätigkeiten am Rechner aus ActivityWatch (https://activitywatch.net, lokal, nur lesend). Optional: läuft es nicht,
zeigt das Dojo das offen an und rechnet mit den Fokusblöcken."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone

from . import config

# Sperrbildschirm und Bildschirmschoner sind keine Arbeit, auch wenn der Mac sie als aktives Fenster meldet.
KEINE_ARBEIT = {"loginwindow", "screensaverengine"}


def _get(pfad: str):
    with urllib.request.urlopen(config.AW_URL + pfad, timeout=1.5) as r:
        return json.loads(r.read().decode("utf-8"))


def _zeit(s: str) -> datetime:
    s = s.replace("Z", "+00:00")
    m = re.match(r"^(.*?)(\.\d+)?([+-]\d\d:\d\d)$", s)
    if m:
        frac = (m.group(2) or ".0")[1:7].ljust(6, "0")
        s = f"{m.group(1)}.{frac}{m.group(3)}"
    return datetime.fromisoformat(s)


def _ereignisse(bucket: str, start: datetime, ende: datetime) -> list[dict]:
    q = urllib.parse.urlencode({"start": start.isoformat(), "end": ende.isoformat(), "limit": -1})
    return _get(f"/api/0/buckets/{urllib.parse.quote(bucket)}/events?{q}")


def einordnen(app: str, titel: str, regeln: list[dict]) -> str:
    heu = f"{app} {titel}".lower()
    for r in regeln:
        for wort in (w.strip().lower() for w in r.get("Muster", "").split(",")):
            if wort and wort in heu:
                return r.get("Zuordnung") or "Unklar"
    return "Unklar"


def auswerten(fenster: list[dict], afk: list[dict], regeln: list[dict], start: datetime, ende: datetime,
              tag_beginnt: str = "04:00") -> dict:
    """Reine Auswertung eines Tages (ohne Netz, testbar).

    afk = alle Ereignisse des Abwesenheits-Wächters. Gibt es welche, zählt nur Zeit mit Status not-afk;
    war den ganzen Tag niemand am Rechner, zählt nichts. Nur wenn der Wächter gar nichts geliefert hat, zählen alle Fenster.
    """
    wach_iv = [(_zeit(e["timestamp"]), _zeit(e["timestamp"]) + timedelta(seconds=e.get("duration") or 0))
               for e in afk if (e.get("data") or {}).get("status") == "not-afk"]
    roh = []
    for e in fenster:
        d = e.get("data") or {}
        if (d.get("app") or "").lower() in KEINE_ARBEIT:
            continue
        a = _zeit(e["timestamp"])
        b = a + timedelta(seconds=e.get("duration") or 0)
        z = einordnen(d.get("app", ""), d.get("title", ""), regeln)
        stuecke = [(max(a, wa), min(b, wb)) for wa, wb in wach_iv if wa < b and wb > a] if afk else [(a, b)]
        for s, t in stuecke:
            s, t = max(s, start), min(t, ende)
            if (t - s).total_seconds() >= 5:
                roh.append((s, t, z, d.get("app", "")))
    roh.sort(key=lambda x: x[0])
    seg, summe, unklar = [], {}, {}
    for s, t, z, app in roh:
        minuten = (t - s).total_seconds() / 60
        summe[z] = summe.get(z, 0) + minuten
        if z == "Unklar":
            unklar[app] = unklar.get(app, 0) + minuten
        sm = (s - start).total_seconds() / 60
        if seg and seg[-1]["z"] == z and sm - (seg[-1]["s"] + seg[-1]["d"]) < 2:
            seg[-1]["d"] = sm + minuten - seg[-1]["s"]
        else:
            seg.append({"s": round(sm, 1), "d": round(minuten, 1), "z": z})
    seg = [x for x in seg if x["d"] >= 1]
    gesamt = sum(summe.values())
    # Start des Arbeitstags: erste Tätigkeit nach der Tagesgrenze. Was davor liegt, ist die Nacht von gestern.
    try:
        h, m = (int(x) for x in tag_beginnt.split(":")[:2])
    except ValueError:
        h, m = 4, 0
    grenze = start + timedelta(hours=h, minutes=m)
    nach = [r for r in roh if r[0] >= grenze]
    # Ein kurzes Aufwecken des Macs ist kein Arbeitsbeginn: Start ist die erste Tätigkeit, auf die in den
    # folgenden 20 Minuten mindestens 5 Minuten am Rechner kommen.
    erster = None
    for i, r in enumerate(nach):
        fenster_ende = r[0] + timedelta(minutes=20)
        if sum((min(t, fenster_ende) - s_).total_seconds() for s_, t, *_ in nach[i:] if s_ < fenster_ende) >= 300:
            erster = r[0]
            break
    return {
        "aktiv": True, "erster": erster.astimezone().strftime("%H:%M") if erster else None,
        "aktiv_stunden": round(gesamt / 60, 2), "segmente": seg,
        "summen": sorted(({"z": k, "min": round(v)} for k, v in summe.items()), key=lambda r: -r["min"]),
        "unklar": sorted(({"app": k, "min": round(v)} for k, v in unklar.items() if v >= 5), key=lambda r: -r["min"])[:6],
        "stand": datetime.now(timezone.utc).astimezone().strftime("%H:%M"),
    }


def tag(regeln: list[dict], tag_: date | None = None, tag_beginnt: str = "04:00") -> dict:
    tag_ = tag_ or date.today()
    start = datetime(tag_.year, tag_.month, tag_.day).astimezone()
    ende = start + timedelta(days=1)
    try:
        buckets = list(_get("/api/0/buckets/"))
    except Exception:
        return {"aktiv": False}
    try:
        fenster, afk = [], []
        for b in buckets:
            if b.startswith("aw-watcher-window"):
                fenster += _ereignisse(b, start, ende)
            elif b.startswith("aw-watcher-afk"):
                afk += _ereignisse(b, start, ende)
    except Exception as e:  # noqa
        return {"aktiv": False, "fehler": str(e)}
    return auswerten(fenster, afk, regeln, start, ende, tag_beginnt)


def _kurz(t: dict) -> dict:
    return {"aktiv": True, "aktiv_min": round(t["aktiv_stunden"] * 60), "summen": {x["z"]: x["min"] for x in t["summen"]}}


def tage(regeln: list[dict], von: date, bis: date, heute_voll: dict | None = None) -> dict[str, dict]:
    """Tagessummen je Zuordnung für einen Zeitraum. Vergangene Tage ändern sich nicht mehr und liegen im Cache."""
    schluessel = hashlib.sha1(json.dumps(regeln, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:12]
    try:
        cache = json.loads(config.CACHE.read_text(encoding="utf-8"))
        if cache.get("regeln") != schluessel:
            cache = {"regeln": schluessel, "tage": {}}
    except (OSError, ValueError):
        cache = {"regeln": schluessel, "tage": {}}
    out, neu, heute = {}, False, date.today()
    d = von
    while d <= bis:
        k = d.isoformat()
        if d == heute and heute_voll is not None:
            out[k] = _kurz(heute_voll) if heute_voll.get("aktiv") else {"aktiv": False}
        elif d < heute and k in cache["tage"]:
            out[k] = cache["tage"][k]
        else:
            t = tag(regeln, d)
            if t.get("aktiv"):
                out[k] = _kurz(t)
                if d < heute:
                    cache["tage"][k] = out[k]
                    neu = True
            else:
                out[k] = {"aktiv": False}
                if "fehler" not in t:           # ActivityWatch läuft nicht: die übrigen Tage nicht einzeln versuchen
                    while d < bis:
                        d += timedelta(days=1)
                        out.setdefault(d.isoformat(), {"aktiv": False})
                    break
        d += timedelta(days=1)
    if neu:
        try:
            config.CACHE.parent.mkdir(parents=True, exist_ok=True)
            config.CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass
    return out
