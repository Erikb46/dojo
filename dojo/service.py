"""Das Dojo: ein Engpass, ein Schritt, ehrliche Zahlen. Alles aus den Markdown-Dateien im Datenordner und (optional) ActivityWatch."""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from . import tracking, vaultio
from .tabellen import zahl

REGELN = "Regeln.md"
WT = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]


def einstellungen() -> dict:
    return {r["Schlüssel"]: r["Wert"] for r in vaultio.tab(REGELN, "Schlüssel")}


def _datum(s: str) -> date | None:
    try:
        return date.fromisoformat((s or "").strip()[:10])
    except ValueError:
        return None


def _zahl(s, standard: float = 0.0) -> float:
    v = zahl(str(s)) if s not in (None, "") else None
    return standard if v is None else v


def minuten(s) -> int | None:
    """„90“, „90 min“, „1,5 h“, „1:30“ → Minuten. Leer oder unlesbar → None."""
    t = str(s or "").strip().lower()
    if not t:
        return None
    m = re.match(r"^(\d{1,2}):(\d{2})$", t)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    m = re.match(r"^(\d+(?:[.,]\d+)?)\s*(h|std|stunden?|min|minuten|m)?\.?$", t)
    if not m:
        return None
    v = float(m.group(1).replace(",", "."))
    return int(round(v * 60 if (m.group(2) or "").startswith(("h", "s")) else v))


def _uhr(s) -> str:
    m = re.match(r"^(\d{1,2})[:.](\d{2})", str(s or "").strip())
    return f"{int(m.group(1)):02d}:{m.group(2)}" if m else ""


def _ja(s) -> bool:
    return str(s or "").strip().lower() in ("ja", "j", "x", "1", "true")


def _id(eintrag: str) -> str:
    m = re.match(r"^\s*(A\d+)\b", eintrag or "", re.I)
    return m.group(1).upper() if m else ""


def _art(r: dict) -> str:
    return (r.get("Art") or "").lower()


def aufgaben(heute: date, schiebe: int) -> dict:
    """Reihenfolge der Zeilen = Priorität. Der eine Schritt = oberste offene Aufgabe, die heute dran ist."""
    offen, alle = [], []
    for r in vaultio.tab("Aufgaben.md", "ID"):
        seit = _datum(r.get("Seit", ""))
        tage = (heute - seit).days if seit else 0
        tag = _datum(r.get("Tag", ""))
        a = {"id": r["ID"], "aufgabe": r.get("Aufgabe", ""), "bereich": r.get("Bereich", ""),
             "motiv": r.get("Motiv", ""), "schritt": r.get("Erster Schritt", ""), "seit": r.get("Seit", ""), "tage": tage,
             "tag": tag.isoformat() if tag else "", "zeit": _uhr(r.get("Zeit")), "dauer": minuten(r.get("Dauer")),
             "ist": minuten(r.get("Ist")), "engpass": _ja(r.get("Engpass")),
             "erledigt": (r.get("Status") or "offen").lower().startswith("erl")}
        a["regal"] = (not a["erledigt"]) and tage >= schiebe
        a["ueberfaellig"] = bool(tag and tag < heute and not a["erledigt"])
        alle.append(a)
        if not a["erledigt"]:
            offen.append(a)
    dran = [a for a in offen if a["tag"] and a["tag"] <= heute.isoformat()]
    erste = dran[0] if dran else next((a for a in offen if not a["tag"]), offen[0] if offen else None)
    eng = [a for a in offen if a["engpass"]]
    eng_erste = next((a for a in dran if a["engpass"]), eng[0] if eng else None)
    return {"offen": offen, "alle": alle, "erste": erste, "regal": [a for a in offen if a["regal"]],
            "engpass_erste": eng_erste, "engpass_ids": sorted(a["id"].upper() for a in alle if a["engpass"])}


def schaetzung(alle: list[dict]) -> dict:
    """Wie gut wird geschätzt? Faktor = gebrauchte Zeit ÷ geschätzte Zeit über alle Aufgaben, die beides haben."""
    paare = [a for a in alle if a["dauer"] and a["ist"]]
    gesch, gebr = sum(a["dauer"] for a in paare), sum(a["ist"] for a in paare)
    faktor = round(gebr / gesch, 2) if gesch else None
    return {"anzahl": len(paare), "faktor": faktor, "belastbar": len(paare) >= 3,
            # Zum Hochrechnen erst ab drei Messungen, vorher wäre es geraten.
            "rechen_faktor": faktor if (faktor and len(paare) >= 3) else 1.0,
            "geschaetzt_min": gesch, "gebraucht_min": gebr,
            "liste": [{"id": a["id"], "aufgabe": a["aufgabe"], "dauer": a["dauer"], "ist": a["ist"]} for a in paare][:8]}


def commitments(heute: date) -> dict:
    rows = vaultio.tab("Zusagen.md", "ID")
    offen, gehalten, gebrochen = [], 0, 0
    for r in rows:
        st = (r.get("Status") or "offen").lower()
        if st.startswith("gehalten"):
            gehalten += 1
        elif st.startswith("gebrochen"):
            gebrochen += 1
        else:
            bis = _datum(r.get("Bis", ""))
            offen.append({"id": r["ID"], "zusage": r.get("Zusage", ""), "bis": r.get("Bis", ""),
                          "rest_tage": (bis - heute).days if bis else None})
    bewertet = gehalten + gebrochen
    buddy = {r["Punkt"]: r["Stand"] for r in vaultio.tab("Zusagen.md", "Punkt")}
    return {"offen": offen, "gehalten": gehalten, "gebrochen": gebrochen,
            "quote": round(gehalten / bewertet * 100) if bewertet else None, "buddy": buddy}


def tagebuch() -> list[dict]:
    return vaultio.tab("Tagebuch.md", "Art")


def spiel(tb: list[dict], engpass_ids=(), faktor: float = 1) -> dict:
    """XP aus dem Tagebuch. Fokusblöcke und Erledigtes an einer Engpass-Aufgabe zählen mit dem Engpass-Faktor."""
    regeln = {r["Art"]: int(_zahl(r["XP"])) for r in vaultio.tab(REGELN, "XP")}
    eng = {str(i).upper() for i in engpass_ids}
    je_art: dict[str, dict] = {}
    for r in tb:
        art = _art(r)
        if not regeln.get(art):
            continue
        am_engpass = art in ("fokus", "erledigt") and _id(r.get("Eintrag", "")) in eng
        name = art + " am Engpass" if am_engpass else art
        x = je_art.setdefault(name, {"art": name, "anzahl": 0, "xp": 0, "engpass": am_engpass})
        x["anzahl"] += 1
        x["xp"] += int(round(regeln[art] * (faktor if am_engpass else 1)))
    xp = sum(x["xp"] for x in je_art.values())
    gurte = sorted(({"name": r["Gürtel"], "ab": int(_zahl(r["Ab XP"])), "text": r.get("Bedeutung", "")}
                    for r in vaultio.tab(REGELN, "Gürtel")), key=lambda s: s["ab"]) or [{"name": "Weiß", "ab": 0, "text": ""}]
    # Unterstufen: jeder Gürtel bekommt nacheinander einen Streifen in der Farbe jedes höheren Gürtels.
    # Weiß → Weiß-Gelb → Weiß-Grün → … → Weiß-Schwarz → Gelb → Gelb-Grün → …; die XP dazwischen werden gleichmäßig geteilt.
    stufen = []
    for g, gurt in enumerate(gurte):
        hoehere = gurte[g + 1:]
        ende = hoehere[0]["ab"] if hoehere else None
        schritt = (ende - gurt["ab"]) / (len(hoehere) + 1) if hoehere else 0
        stufen.append({"name": gurt["name"], "basis": gurt["name"], "streifen": None, "ab": gurt["ab"], "text": gurt["text"], "gurt": g})
        for n, h in enumerate(hoehere, start=1):
            stufen.append({"name": f"{gurt['name']}-{h['name']}", "basis": gurt["name"], "streifen": h["name"],
                           "ab": int(round(gurt["ab"] + schritt * n)), "text": gurt["text"], "gurt": g})
    i = max(k for k, s in enumerate(stufen) if xp >= s["ab"])
    nxt = stufen[i + 1] if i + 1 < len(stufen) else None
    akt = stufen[i]
    return {"xp": xp, "guertel": akt["name"], "basis": akt["basis"], "streifen": akt["streifen"], "bedeutung": akt["text"],
            "index": i, "level": i + 1, "level_max": len(stufen), "stufen": stufen, "gurt_index": akt["gurt"], "gurte": [g["name"] for g in gurte],
            "naechster": nxt["name"] if nxt else None, "von": akt["ab"], "bis": nxt["ab"] if nxt else None,
            "quellen": sorted(je_art.values(), key=lambda x: -x["xp"]), "regeln": regeln, "faktor": faktor}


def rituale(tb: list[dict], heute: date) -> dict:
    """Morgen- und Abendritual: kurze Leitfragen aus Regeln.md. Ohne Fragen in der Tabelle gibt es kein Ritual."""
    fragen: dict[str, list[str]] = {"morgen": [], "abend": []}
    for r in vaultio.tab(REGELN, "Frage"):
        fragen.setdefault((r.get("Wann") or "").lower(), []).append(r["Frage"])
    tage: dict[str, set] = {}
    for r in tb:
        tage.setdefault(r.get("Datum", ""), set()).add(_art(r))
    serie, d = 0, heute
    if "morgen" not in tage.get(d.isoformat(), set()):
        d -= timedelta(days=1)                    # heute läuft noch
    while (heute - d).days < 400:
        hat = "morgen" in tage.get(d.isoformat(), set())
        if hat:
            serie += 1
        elif d.weekday() < 5:                     # ein ausgelassenes Wochenende bricht die Serie nicht
            break
        d -= timedelta(days=1)
    h = tage.get(heute.isoformat(), set())
    return {"fragen": fragen, "morgen": "morgen" in h, "abend": "abend" in h, "serie": serie,
            "aktiv": bool(fragen["morgen"] or fragen["abend"])}


def _liste(s: str) -> set[str]:
    return {x.strip().lower() for x in (s or "").split(",") if x.strip()}


def engpass_zeit(heute: date, e: dict, tr_heute: dict, muster: list[dict], tb: list[dict], engpass_ids) -> dict:
    """Gemessene Zeit am Engpass: 14 Tage, diese Woche, heute. Quelle ist das Tracking; ohne Tracking die Fokusblöcke
    an Engpass-Aufgaben. Daneben die Zeit der „Ausweich“-Tätigkeit (frei wählbar), damit sichtbar wird, wohin die
    Stunden stattdessen gehen."""
    am_engpass, ausweich = _liste(e.get("engpass_zuordnung")), _liste(e.get("ausweich_zuordnung"))
    block = _zahl(e.get("fokus_minuten"), 25)
    eng = {str(i).upper() for i in engpass_ids}
    von = heute - timedelta(days=13)
    tg = tracking.tage(muster, von, heute, tr_heute)
    tage = []
    for k in range(13, -1, -1):
        d = heute - timedelta(days=k)
        t = tg.get(d.isoformat(), {"aktiv": False})
        bloecke = sum(1 for r in tb if r.get("Datum") == d.isoformat() and _art(r) == "fokus" and _id(r.get("Eintrag", "")) in eng)
        if t.get("aktiv"):
            s = {z.lower(): m for z, m in t["summen"].items()}
            tage.append({"tag": d.isoformat(), "wt": WT[d.weekday()], "gemessen": True, "aktiv_min": t.get("aktiv_min", 0),
                         "engpass_min": sum(m for z, m in s.items() if z in am_engpass),
                         "ausweich_min": sum(m for z, m in s.items() if z in ausweich), "bloecke": bloecke})
        else:
            tage.append({"tag": d.isoformat(), "wt": WT[d.weekday()], "gemessen": False, "aktiv_min": 0,
                         "engpass_min": int(bloecke * block), "ausweich_min": 0, "bloecke": bloecke})
    montag = heute - timedelta(days=heute.weekday())
    woche = [t for t in tage if t["tag"] >= montag.isoformat()]
    vorwoche = [t for t in tage if (montag - timedelta(days=7)).isoformat() <= t["tag"] < montag.isoformat()]
    serie = 0
    for t in reversed(tage):
        wochenende = date.fromisoformat(t["tag"]).weekday() >= 5
        if t["engpass_min"] >= block:
            serie += 1
        elif t["tag"] == heute.isoformat() or wochenende:
            continue                      # heute läuft noch, das Wochenende bricht keine Serie
        else:
            break
    return {"tage": tage, "heute_min": tage[-1]["engpass_min"], "ausweich_heute_min": tage[-1]["ausweich_min"],
            "woche_min": sum(t["engpass_min"] for t in woche), "ausweich_woche_min": sum(t["ausweich_min"] for t in woche),
            "vorwoche_min": sum(t["engpass_min"] for t in vorwoche), "ausweich_vorwoche_min": sum(t["ausweich_min"] for t in vorwoche),
            "ziel_min": int(_zahl(e.get("engpass_ziel_woche_stunden"), 10) * 60), "serie": serie,
            "gemessen": any(t["gemessen"] for t in tage), "ausweich_name": (e.get("ausweich_zuordnung") or "").strip(),
            "zuordnung": [x.strip() for x in (e.get("engpass_zuordnung") or "").split(",") if x.strip()]}


def woche(heute: date, offen: list[dict], faktor: float, eng: dict) -> dict:
    """Wochenplan: Mo bis So mit geplanter und realistischer Zeit. Überfälliges rutscht auf heute."""
    montag = heute - timedelta(days=heute.weekday())
    sonntag = montag + timedelta(days=6)
    gemessen = {t["tag"]: t for t in eng["tage"]}
    tage = []
    for k in range(7):
        d = montag + timedelta(days=k)
        iso = d.isoformat()
        if d == heute:
            auf = [a for a in offen if a["tag"] and a["tag"] <= iso]
        elif d > heute:
            auf = [a for a in offen if a["tag"] == iso]
        else:
            auf = []
        auf = sorted(auf, key=lambda a: (a["zeit"] or "99:99"))  # stabil: ohne Uhrzeit bleibt die Listenreihenfolge
        geplant = sum(a["dauer"] or 0 for a in auf)
        tage.append({"tag": iso, "wt": WT[k], "heute": d == heute, "vorbei": d < heute, "ids": [a["id"] for a in auf],
                     "geplant_min": geplant, "realistisch_min": int(round(geplant * faktor)),
                     "ohne_dauer": sum(1 for a in auf if not a["dauer"]),
                     "engpass_geplant": any(a["engpass"] for a in auf),
                     "engpass_min": gemessen.get(iso, {}).get("engpass_min") if d <= heute else None})
    return {"tage": tage, "spaeter": [a["id"] for a in offen if a["tag"] and a["tag"] > sonntag.isoformat()],
            "ohne_tag": [a["id"] for a in offen if not a["tag"]], "montag": montag.isoformat()}


def monatsziele(heute: date) -> dict:
    """Zählbare Ziele des Monats: Soll und geschafft. Ohne Plan für den laufenden Monat gilt der nächste eingetragene."""
    rows = vaultio.tab("Monatsziele.md", "Soll")
    monate = sorted({r.get("Monat", "") for r in rows if r.get("Monat", "") >= heute.isoformat()[:7]})
    if not monate:
        return {"monat": None, "zeilen": [], "soll": 0, "geschafft": 0}
    m = monate[0]
    zeilen = []
    for r in rows:
        if r.get("Monat") != m:
            continue
        soll = r.get("Soll", "").strip()
        zeilen.append({"ziel": r.get("Ziel", ""), "kuerzel": r.get("Kürzel", ""), "soll": int(_zahl(soll)) if soll != "" else None,
                       "geschafft": int(_zahl(r.get("Geschafft"))), "was": r.get("Was", "")})
    j, mo = int(m[:4]), int(m[5:7])
    ende = date(j + (mo == 12), mo % 12 + 1, 1) - timedelta(days=1)
    return {"monat": m, "monat_name": f"{MONATE[mo - 1]} {j}", "zeilen": zeilen, "frist": ende.isoformat(), "rest_tage": (ende - heute).days,
            "soll": sum(z["soll"] or 0 for z in zeilen), "geschafft": sum(z["geschafft"] for z in zeilen),
            "soll_fehlt": [z["ziel"] for z in zeilen if z["soll"] is None]}


def _h(minuten_: float) -> str:
    return f"{int(minuten_) // 60}:{int(minuten_) % 60:02d} h"


def _titel(a: dict) -> str:
    return re.sub(r"\s*\[[^\]]*\]", "", a["aufgabe"]).strip()


def interventionen(d: dict, e: dict, jetzt: datetime) -> list[dict]:
    """Echte Signale → Reaktion des Mentors. Reihenfolge = Gewicht: das eigene Wort, dann der Engpass, dann der Rest."""
    out = []
    a, c, t, eng, wo, lf, rit = d["aufgaben"], d["commitments"], d["tracking"], d["engpass_zeit"], d["woche"], d["monatsziele"], d["rituale"]
    werktag = jetzt.weekday() < 5
    for x in c["offen"]:
        if x["rest_tage"] is not None and x["rest_tage"] < 0:
            out.append({"signal": "zusage", "text": f"Deine Zusage <b>{x['id']}</b> war am {x['bis']} fällig. Gehalten oder gebrochen? Beides darfst du sagen. Schweigen nicht."})
            break
    ee = a["engpass_erste"]
    wohin = f" Fang an mit {ee['id']}: {ee['schritt'] or _titel(ee)}." if ee else " Leg eine Engpass-Aufgabe an: „neu: …“, dann „A… engpass“."
    if eng["gemessen"] and eng["ausweich_heute_min"] >= 120 and eng["heute_min"] < 25:
        out.append({"signal": "ausweichen", "text": f"Heute <b>{_h(eng['ausweich_heute_min'])}</b> mit {eng['ausweich_name']} verbracht und {eng['heute_min']} Minuten am Engpass. "
                    "Bringt dich das weiter, oder macht es nur mehr Spaß?" + wohin})
    elif werktag and jetzt.hour >= 12 and eng["heute_min"] < 25:
        out.append({"signal": "engpass_heute", "text": f"Es ist {jetzt.strftime('%H:%M')} und am Engpass steht heute <b>{eng['heute_min']} Minuten</b>. "
                    "Ein Block reicht, um den Tag zu drehen." + wohin})
    soll_bisher = eng["ziel_min"] * min(jetzt.weekday() + 1, 5) / 5
    if werktag and jetzt.weekday() >= 1 and eng["woche_min"] < soll_bisher * 0.5:
        out.append({"signal": "engpass_woche", "text": f"Diese Woche <b>{_h(eng['woche_min'])}</b> am Engpass, Ziel sind {_h(eng['ziel_min'])}. "
                    + (f"{eng['ausweich_name']}: {_h(eng['ausweich_woche_min'])}. " if eng["ausweich_woche_min"] > eng["woche_min"] else "") + "Was streichst du dafür?"})
    heute_plan = next((x for x in wo["tage"] if x["heute"]), None)
    if heute_plan and werktag and heute_plan["ids"] and not heute_plan["engpass_geplant"] and eng["heute_min"] < 25:
        out.append({"signal": "plan_ohne_engpass", "text": "In deinem Plan für heute steht <b>keine einzige Engpass-Aufgabe</b>. Welche kommt rein, und was fliegt dafür raus?"})
    if heute_plan and heute_plan["realistisch_min"] > 9 * 60:
        out.append({"signal": "ueberplant", "text": f"Für heute sind <b>{_h(heute_plan['geplant_min'])}</b> geplant"
                    + (f", bei deinem Schätzfaktor werden das {_h(heute_plan['realistisch_min'])}" if heute_plan["realistisch_min"] != heute_plan["geplant_min"] else "")
                    + ". Das schaffst du nicht. Was verschiebst du jetzt, statt es heute Abend zu merken?"})
    if lf.get("monat") and lf["soll"] and lf["rest_tage"] is not None and lf["rest_tage"] <= 7 and lf["geschafft"] < lf["soll"]:
        wann = f"noch {lf['rest_tage']} Tage" if lf["rest_tage"] > 0 else "heute ist der letzte Tag"
        out.append({"signal": "monatsziele", "text": f"Monatsziele {lf['monat_name']}: <b>{lf['geschafft']} von {lf['soll']}</b> geschafft, {wann}."})
    if a["regal"]:
        x = max(a["regal"], key=lambda y: (y["engpass"], y["tage"]))
        out.append({"signal": "regal", "text": f"<b>{_titel(x)}</b> liegt seit {x['tage']} Tagen" + (" und ist dein Engpass. " if x["engpass"] else ". ")
                    + (f"Ich will nur das: {x['schritt']}. Wann?" if x["schritt"] else f"Nenn mir den ersten Schritt unter 25 Minuten: „{x['id']} schritt …“")})
    soll = (e.get("soll_start") or "09:30")[:5]
    if t.get("aktiv") and t.get("erster") and t["erster"] > soll and werktag:
        out.append({"signal": "start", "text": f"Start heute um <b>{t['erster']}</b>, geplant war {soll}. Was hat der Wecker gestern Abend von dir gebraucht?"})
    if not c["offen"]:
        out.append({"signal": "zusage_fehlt", "text": "Du hast gerade keine offene Zusage. Was schaffst du bis Freitag, und wer außer mir fragt nach? „zusage … bis Freitag“"})
    if rit["aktiv"] and rit["fragen"]["morgen"] and not rit["morgen"] and werktag and jetzt.hour < 12:
        out.append({"signal": "ritual", "text": "Zwei Fragen, zwei Minuten: Klick auf „Morgenfragen“, dann fang an."})
    if rit["aktiv"] and rit["fragen"]["abend"] and not rit["abend"] and jetzt.hour >= 18:
        out.append({"signal": "abend", "text": "Bevor du zumachst: kurz die Abendfragen. Was hat heute geklappt?"})
    if not a["erste"]:
        out.append({"signal": "leer", "text": "Deine Liste ist leer. Entweder bist du fertig oder du hast nichts aufgeschrieben. Was ist es?"})
    if not out:
        out.append({"signal": "ruhe", "text": "Nichts brennt. Dann arbeite heute eine Stunde am Engpass statt an dem, was Spaß macht."})
    return out


def dashboard(heute: date | None = None) -> dict:
    jetzt = datetime.now()
    heute = heute or jetzt.date()
    e = einstellungen()
    tb = tagebuch()
    eng_tab = vaultio.tab("Engpass.md", "Engpass")
    muster = vaultio.tab(REGELN, "Muster")
    auf = aufgaben(heute, int(_zahl(e.get("schiebe_tage"), 14)))
    faktor = _zahl(e.get("engpass_faktor"), 3)
    sch = schaetzung(auf["alle"])
    tr = tracking.tag(muster, heute, (e.get("tag_beginnt") or "04:00")[:5])
    eng = engpass_zeit(heute, e, tr, muster, tb, auf["engpass_ids"])
    montag = heute - timedelta(days=heute.weekday())
    d = {
        "stand": jetzt.isoformat(timespec="seconds"), "heute": heute.isoformat(), "einstellungen": e,
        "mentor": {"name": e.get("mentor_name") or "Sensei", "rolle": e.get("mentor_rolle") or "Mentor"},
        "engpass": {"text": eng_tab[0]["Engpass"], "seit": eng_tab[0].get("Seit", ""), "geloest": eng_tab[0].get("Gelöst, wenn", "")} if eng_tab else None,
        "aufgaben": {k: v for k, v in auf.items() if k != "alle"}, "schaetzung": sch,
        "commitments": commitments(heute), "spiel": spiel(tb, auf["engpass_ids"], faktor), "rituale": rituale(tb, heute),
        "engpass_zeit": eng, "woche": woche(heute, auf["offen"], sch["rechen_faktor"], eng), "monatsziele": monatsziele(heute),
        "ideen": [{"id": r["ID"], "idee": r.get("Idee", ""), "seit": r.get("Seit", "")} for r in vaultio.tab("Ideen.md", "Idee")
                  if (r.get("Status") or "offen").lower().startswith("offen")],
        "tracking": tr, "tagebuch": tb[:12],
        "fokus_heute": sum(1 for r in tb if r.get("Datum") == heute.isoformat() and _art(r) == "fokus"),
        "bloecke": {i: sum(1 for r in tb if _art(r) == "fokus" and _id(r.get("Eintrag", "")) == i)
                    for i in {_id(r.get("Eintrag", "")) for r in tb if _art(r) == "fokus"} if i},
    }
    fokus_woche = sum(1 for r in tb if _art(r) == "fokus" and r.get("Datum", "") >= montag.isoformat())
    lf, c = d["monatsziele"], d["commitments"]
    d["kennzahlen"] = [
        {"name": "Am Engpass", "wert": round(eng["woche_min"] / 60, 1), "ziel": round(eng["ziel_min"] / 60, 1), "einheit": "h",
         "quelle": "Tracking, diese Woche" if eng["gemessen"] else "Fokusblöcke an Engpass-Aufgaben, diese Woche"},
        {"name": "Monatsziele", "wert": lf["geschafft"] if lf.get("soll") else None, "ziel": lf.get("soll") or 1, "einheit": "geschafft",
         "quelle": f"Monatsziele {lf['monat_name']}" if lf.get("monat") else "Monatsziele fehlen"},
        {"name": "Fokusblöcke", "wert": fokus_woche, "ziel": _zahl(e.get("fokus_ziel_woche"), 15), "einheit": "Blöcke", "quelle": "Tagebuch, diese Woche"},
        {"name": "Wort gehalten", "wert": c["quote"], "ziel": 100, "einheit": "%", "quelle": "Zusagen: gehalten von bewertet"},
    ]
    d["interventionen"] = interventionen(d, e, jetzt)
    return d


def bericht(heute: date | None = None) -> str:
    """Wochenbeleg für den Buddy (Rechenschaftspartner): nur Zahlen aus den Daten, nichts Geschöntes."""
    d = dashboard(heute)
    heute = date.fromisoformat(d["heute"])
    montag = date.fromisoformat(d["woche"]["montag"])
    eng, c, lf, sch = d["engpass_zeit"], d["commitments"], d["monatsziele"], d["schaetzung"]
    tb = [r for r in tagebuch() if r.get("Datum", "") >= montag.isoformat()]
    erledigt = [r.get("Eintrag", "") for r in tb if _art(r) == "erledigt"]
    eng_ids = set(d["aufgaben"]["engpass_ids"])
    am_eng = [x for x in erledigt if _id(x) in eng_ids]
    z = [f"Wochenbericht KW {heute.isocalendar()[1]} (Stand {heute.strftime('%d.%m.%Y')})", "",
         "Engpass: " + (re.sub(r"\s*\[[^\]]*\]", "", d["engpass"]["text"]) if d["engpass"] else "–"),
         f"Zeit am Engpass ({'gemessen am Rechner' if eng['gemessen'] else 'Fokusblöcke'}): {_h(eng['woche_min'])} von {_h(eng['ziel_min'])} Ziel"
         f" (Vorwoche {_h(eng['vorwoche_min'])})"]
    if eng["ausweich_name"]:
        z.append(f"Zeit für {eng['ausweich_name']}: {_h(eng['ausweich_woche_min'])}")
    if lf.get("monat"):
        z.append(f"Monatsziele {lf['monat_name']}: {lf['geschafft']} von {lf['soll']}")
        z += [f"  {x['ziel']}: {x['geschafft']} von {x['soll'] if x['soll'] is not None else '?'}" for x in lf["zeilen"]]
    z.append(f"Erledigt: {len(erledigt)} Aufgaben, davon {len(am_eng)} am Engpass")
    z += [f"  {x}" for x in am_eng]
    z.append(f"Zusagen: {c['gehalten']} gehalten, {c['gebrochen']} gebrochen, {len(c['offen'])} offen")
    z += [f"  offen: {x['id']} {x['zusage']} (bis {x['bis']})" for x in c["offen"]]
    if sch["faktor"]:
        z.append(f"Zeitschätzung: braucht im Schnitt {str(sch['faktor']).replace('.', ',')}× so lange wie geschätzt ({sch['anzahl']} Aufgaben)")
    liegt = [a for a in d["aufgaben"]["regal"] if a["engpass"]]
    if liegt:
        z.append("Liegt am Engpass: " + "; ".join(f"{a['id']} {_titel(a)} ({a['tage']} Tage)" for a in liegt))
    return "\n".join(z)


def aufgabe_setzen(aid: str, felder: dict, heute: date | None = None) -> dict:
    """Planfelder einer Aufgabe aus der Oberfläche setzen. Leerer Wert löscht das Feld."""
    werte = {}
    if "tag" in felder:
        t = str(felder["tag"] or "").strip()
        if t and not _datum(t):
            raise ValueError("Tag bitte als Datum")
        werte["Tag"] = t[:10]
    if "zeit" in felder:
        t = str(felder["zeit"] or "").strip()
        if t and not _uhr(t):
            raise ValueError("Uhrzeit bitte als 14:00")
        werte["Zeit"] = _uhr(t)
    for schluessel, spalte in (("dauer", "Dauer"), ("ist", "Ist")):
        if schluessel in felder:
            t = str(felder[schluessel] or "").strip()
            m = minuten(t)
            if t and m is None:
                raise ValueError(f"{spalte} bitte in Minuten, z. B. 45 oder 1,5 h")
            werte[spalte] = str(m) if m is not None else ""
    if "engpass" in felder:
        werte["Engpass"] = "ja" if felder["engpass"] in (True, "ja", "true", 1, "1") else ""
    if "schritt" in felder:
        werte["Erster Schritt"] = str(felder["schritt"] or "").strip()
    if not werte:
        raise ValueError("nichts zu ändern")
    if not vaultio.zeile_aendern("Aufgaben.md", "ID", aid, werte):
        raise ValueError(f"{aid} finde ich nicht")
    return {"ok": True, "id": aid.upper(), "geaendert": sorted(werte)}


def dashboard_leicht(heute: date) -> str:
    e = einstellungen()
    a = aufgaben(heute, int(_zahl(e.get("schiebe_tage"), 14)))
    c = commitments(heute)
    z = []
    if a["erste"]:
        z.append(f"Der eine Schritt: {a['erste']['id']} {a['erste']['schritt'] or a['erste']['aufgabe']}")
    if a["engpass_erste"]:
        z.append(f"Am Engpass: {a['engpass_erste']['id']} {a['engpass_erste']['schritt'] or a['engpass_erste']['aufgabe']}")
    z.append(f"{len(a['offen'])} offene Aufgaben, {len(a['regal'])} im Schieberegal.")
    z.append(f"{len(c['offen'])} offene Zusagen." if c["offen"] else "Keine offene Zusage.")
    return "\n".join(z)
