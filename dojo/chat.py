"""Eingabe per Satz. Hier wird nur festgehalten, mit kurzen IDs – kein Sprachmodell, alles regelbasiert."""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from . import service, vaultio

WOCHENTAGE = ["montag", "dienstag", "mittwoch", "donnerstag", "freitag", "samstag", "sonntag"]
KURZ = ["mo", "di", "mi", "do", "fr", "sa", "so"]
# Arten, die eigene Befehle haben oder nur vom System geschrieben werden
RESERVIERT = {"fokus", "erledigt", "regal", "gehalten", "gebrochen", "geschafft", "gestrichen", "morgen", "abend", "journal", "woche", "notiz"}


def _tag(s: str, heute: date, heute_erlaubt: bool = False) -> date | None:
    """„Freitag“, „fr“, „morgen“, „20.11.“ → Datum. Bei Zusagen meint der heutige Wochentag die nächste Woche,
    beim Planen (heute_erlaubt) den heutigen Tag."""
    s = s.strip().lower().rstrip(".")
    if s == "heute":
        return heute
    if s == "morgen":
        return heute + timedelta(days=1)
    if s == "übermorgen":
        return heute + timedelta(days=2)
    wt = WOCHENTAGE.index(s) if s in WOCHENTAGE else KURZ.index(s) if s in KURZ else None
    if wt is not None:
        diff = (wt - heute.weekday()) % 7
        return heute + timedelta(days=diff if (diff or heute_erlaubt) else 7)
    m = re.match(r"^(\d{1,2})\.(\d{1,2})\.?(\d{2,4})?$", s)
    if m:
        j = int(m.group(3) or heute.year)
        try:
            d = date(j + 2000 if j < 100 else j, int(m.group(2)), int(m.group(1)))
        except ValueError:
            return None
        return d.replace(year=d.year + 1) if not m.group(3) and d < heute - timedelta(days=60) else d
    try:
        return date.fromisoformat(s)
    except ValueError:
        return None


def _spiel_kontext() -> tuple[list[str], float]:
    ids = [r["ID"].upper() for r in vaultio.tab("Aufgaben.md", "ID") if service._ja(r.get("Engpass"))]
    return ids, service._zahl(service.einstellungen().get("engpass_faktor"), 3)


def notiere(art: str, eintrag: str, heute: date | None = None) -> int:
    jetzt = datetime.now()
    vaultio.zeile_neu("Tagebuch.md", "Art", {"Datum": (heute or jetzt.date()).isoformat(), "Zeit": jetzt.strftime("%H:%M"),
                                             "Art": art, "Eintrag": eintrag}, oben=True)
    ids, faktor = _spiel_kontext()
    return service.spiel([{"Art": art, "Eintrag": eintrag}], ids, faktor)["xp"]


def _fokus_doppelt(eintrag: str, heute: date, minuten: float) -> bool:
    """Derselbe Block kommt doppelt an, wenn das Dojo in mehreren Tabs offen ist. Ein Block je Aufgabe und Blocklänge."""
    jetzt = datetime.now()
    for r in service.tagebuch()[:40]:
        if (r.get("Art") or "").lower() != "fokus" or r.get("Datum") != heute.isoformat() or r.get("Eintrag", "").strip() != eintrag:
            continue
        try:
            h, m = (int(x) for x in r.get("Zeit", "").split(":")[:2])
        except ValueError:
            continue
        if abs((jetzt.hour * 60 + jetzt.minute) - (h * 60 + m)) < max(2, minuten - 2):
            return True
    return False


def _erledigen(aid: str, rest: str, heute: date) -> dict:
    e = service.einstellungen()
    schiebe = int(service._zahl(e.get("schiebe_tage"), 14))
    alt = next((a for a in service.aufgaben(heute, schiebe)["offen"] if a["id"].upper() == aid), None)
    if not alt:
        gibt_es = any(r["ID"].upper() == aid for r in vaultio.tab("Aufgaben.md", "ID"))
        return {"art": "schon", "text": f"{aid} ist schon erledigt. Nichts geändert." if gibt_es else f"{aid} finde ich nicht."}
    # Gebrauchte Zeit: ausdrücklich genannt („A2 erledigt 45“), sonst aus den Fokusblöcken dieser Aufgabe.
    m = re.match(r"^\w+\s*[,:]?\s*(?:in\s+)?(\S.*)$", rest)
    ist = service.minuten(m.group(1)) if m else None
    if ist is None and not alt["ist"]:
        bloecke = sum(1 for r in service.tagebuch() if (r.get("Art") or "").lower() == "fokus" and service._id(r.get("Eintrag", "")) == aid)
        ist = int(bloecke * service._zahl(e.get("fokus_minuten"), 25)) or None
    werte = {"Status": "erledigt"}
    if ist:
        werte["Ist"] = str(ist)
    vaultio.zeile_aendern("Aufgaben.md", "ID", aid, werte)
    xp = notiere("erledigt", f"{aid} {alt['aufgabe']}".strip(), heute)
    if alt["regal"]:
        xp += notiere("regal", f"{aid} nach {alt['tage']} Tagen aus dem Regal", heute)
    nxt = service.aufgaben(heute, schiebe)["erste"]
    weiter = f" Als Nächstes: {nxt['id']} {(nxt['schritt'] or nxt['aufgabe']).split('[')[0].strip()}." if nxt else " Die Liste ist leer."
    zeit = ""
    ist = ist or alt["ist"]
    if ist and alt["dauer"]:
        q = ist / alt["dauer"]
        zeit = (f" Geschätzt {alt['dauer']}, gebraucht {ist} Minuten"
                + (". Gut geschätzt." if 0.8 <= q <= 1.25 else f": das {str(round(q, 1)).replace('.', ',')}-Fache. Merk dir das fürs nächste Mal."
                   if q > 1.25 else ". Schneller als gedacht."))
    return {"art": "erledigt", "xp": xp, "konfetti": alt["regal"] or alt["engpass"], "erledigt": aid,
            "text": f"{aid} ist erledigt." + (" Das war Arbeit am Engpass." if alt["engpass"] else "")
            + (f" {alt['tage']} Tage hat das gelegen." if alt["regal"] else "") + zeit + weiter}


def antwort(text: str, heute: date | None = None) -> dict:
    heute = heute or date.today()
    t = text.strip()
    tl = t.lower()

    m = re.match(r"^([ac]\d+)\s+(.*)$", t, re.I)
    if m and m.group(1)[0].upper() == "A":
        aid, rest = m.group(1).upper(), m.group(2).strip()
        if re.match(r"^(erledigt|fertig|done|erl)\b", rest, re.I):
            return _erledigen(aid, rest, heute)
        mv = re.match(r"^(?:ganz\s+)?(?:nach\s+)?(oben|unten|hoch|runter|vor)\b\s*(a\d+)?", rest, re.I)
        if mv:
            ok = vaultio.zeile_verschieben("Aufgaben.md", "ID", aid, mv.group(1).lower(), mv.group(2))
            if not ok:
                return {"art": "fehler", "text": f"Das ging nicht. „{aid} nach oben“, „{aid} nach unten“, „{aid} hoch“, „{aid} runter“ oder „{aid} vor A1“."}
            erste = service.aufgaben(heute, 14)["erste"]
            return {"art": "sortiert", "text": f"{aid} verschoben. Der eine Schritt ist jetzt {erste['id']}: {erste['aufgabe'].split('[')[0].strip()}. Löst das deinen Engpass, oder macht es nur mehr Spaß?"}
        plan = re.match(r"^(tag|zeit|dauer|ist|engpass)\b\s*:?\s*(.*)$", rest, re.I)
        if plan:
            feld, wert = plan.group(1).lower(), plan.group(2).strip()
            leer = wert.lower() in ("", "-", "–", "kein", "keiner", "keine", "nein", "weg", "leer")
            if feld == "tag":
                d = None if leer else _tag(wert, heute, heute_erlaubt=True)
                if not leer and not d:
                    return {"art": "frage", "text": f"Welcher Tag? „{aid} tag di“, „{aid} tag morgen“, „{aid} tag 04.12.“ oder „{aid} tag -“."}
                felder = {"tag": d.isoformat() if d else ""}
                satz = f"{aid} steht am {service.WT[d.weekday()]} {d.strftime('%d.%m.')}." if d else f"{aid} hat keinen Tag mehr."
            elif feld == "engpass":
                felder = {"engpass": not (leer and wert != "")}
                satz = (f"{aid} ist Arbeit am Engpass. Dafür gibt es dreifache Punkte, und ich frage nach." if felder["engpass"]
                        else f"{aid} zählt nicht mehr als Engpass.")
            else:
                if not leer and service.minuten(wert) is None and feld != "zeit":
                    return {"art": "frage", "text": f"Wie viele Minuten? „{aid} {feld} 45“ oder „{aid} {feld} 1,5 h“."}
                felder = {feld: "" if leer else wert}
                satz = {"zeit": f"{aid} beginnt um {wert}.", "dauer": f"{aid}: {service.minuten(wert)} Minuten geschätzt.",
                        "ist": f"{aid}: {service.minuten(wert)} Minuten gebraucht."}[feld] if not leer else f"{aid}: {feld} gelöscht."
            try:
                service.aufgabe_setzen(aid, felder, heute)
            except ValueError as e:
                return {"art": "fehler", "text": str(e) + "."}
            return {"art": "aufgabe", "text": satz}
        feld = re.match(r"^(schritt|motiv|bereich|aufgabe)\s*:?\s+(.*)$", rest, re.I)
        if feld:
            sp = {"schritt": "Erster Schritt", "motiv": "Motiv", "bereich": "Bereich", "aufgabe": "Aufgabe"}[feld.group(1).lower()]
            ok = vaultio.zeile_aendern("Aufgaben.md", "ID", aid, {sp: feld.group(2).strip()})
            return {"art": "aufgabe", "text": f"{aid}: {sp} notiert." if ok else f"{aid} finde ich nicht."}
        return {"art": "frage", "text": f"Was soll mit {aid} passieren? „{aid} erledigt“, „{aid} schritt …“, „{aid} tag di“, „{aid} dauer 45“, „{aid} engpass“."}
    if m and m.group(1)[0].upper() == "C":
        cid, rest = m.group(1).upper(), m.group(2).strip().lower()
        st = "gehalten" if rest.startswith("gehalten") else "gebrochen" if rest.startswith("gebrochen") else None
        if not st:
            return {"art": "frage", "text": f"„{cid} gehalten“ oder „{cid} gebrochen“?"}
        row = vaultio.zeile_aendern("Zusagen.md", "ID", cid, {"Status": st})
        if not row:
            return {"art": "fehler", "text": f"{cid} finde ich nicht."}
        xp = notiere(st, f"{cid} {row.get('Zusage', '')}", heute)
        return {"art": st, "xp": xp, "konfetti": st == "gehalten",
                "text": "Gehalten. So entsteht Vertrauen in dein eigenes Wort." if st == "gehalten"
                else "Gebrochen, und du sagst es. Gut. Was war der echte Grund, und wann ist der neue Termin?"}

    m = re.match(r"^(i\d+)\s+(.*)$", t, re.I)
    if m:
        iid, rest = m.group(1).upper(), m.group(2).strip().lower()
        if rest.startswith("gestrichen") or rest.startswith("streichen"):
            row = vaultio.zeile_aendern("Ideen.md", "ID", iid, {"Status": "gestrichen"})
            if not row:
                return {"art": "fehler", "text": f"{iid} finde ich nicht."}
            xp = notiere("gestrichen", f"{iid} {row.get('Idee', '')}", heute)
            return {"art": "gestrichen", "xp": xp, "text": "Gestrichen. Jede nicht umgesetzte Idee bindet Energie. Diese nicht mehr."}
        if "aufgabe" in rest:
            row = vaultio.zeile_aendern("Ideen.md", "ID", iid, {"Status": "aufgabe"})
            if not row:
                return {"art": "fehler", "text": f"{iid} finde ich nicht."}
            aid = vaultio.naechste_id("Aufgaben.md", "A")
            vaultio.zeile_neu("Aufgaben.md", "ID", {"ID": aid, "Aufgabe": row.get("Idee", ""), "Seit": heute.isoformat(), "Status": "offen"})
            return {"art": "aufgabe", "text": f"Aus {iid} wird {aid}, sie steht unten in der Liste. Auf welche Priorität aus deinen Zielen zahlt sie ein? Und der erste Schritt: „{aid} schritt …“"}
        return {"art": "frage", "text": f"„{iid} gestrichen“ oder „{iid} wird aufgabe“?"}

    m = re.match(r"^idee\s*:\s*(.+)$", t, re.I | re.S)
    if m:
        iid = vaultio.naechste_id("Ideen.md", "I")
        vaultio.zeile_neu("Ideen.md", "ID", {"ID": iid, "Idee": m.group(1).strip(), "Seit": heute.isoformat(), "Status": "offen"})
        return {"art": "idee", "text": f"{iid} liegt in der Ideensammlung, nicht in deinen Aufgaben. Dort bleibt sie bis Freitag."}

    m = re.match(r"^(neu|aufgabe|todo)\s*:?\s+(.+)$", t, re.I)
    if m:
        aid = vaultio.naechste_id("Aufgaben.md", "A")
        vaultio.zeile_neu("Aufgaben.md", "ID", {"ID": aid, "Aufgabe": m.group(2).strip(), "Seit": heute.isoformat(), "Status": "offen"})
        return {"art": "aufgabe", "neu": aid, "text": f"{aid} steht. Wann, und wie lange schätzt du? „{aid} tag di“, „{aid} dauer 45“. Engpass? „{aid} engpass“."}

    m = re.match(r"^(zusage|commitment|ich sage zu)\s*:?\s+(.+?)\s+bis\s+(.+)$", t, re.I)
    if m:
        bis = _tag(m.group(3), heute)
        if not bis:
            return {"art": "frage", "text": "Bis wann genau? Zum Beispiel „bis Freitag“ oder „bis 20.11.“"}
        cid = vaultio.naechste_id("Zusagen.md", "C")
        vaultio.zeile_neu("Zusagen.md", "ID", {"ID": cid, "Zusage": m.group(2).strip(), "Bis": bis.isoformat(), "Status": "offen"})
        return {"art": "zusage", "text": f"{cid} gilt bis {bis.strftime('%d.%m.')}. Wer außer mir erfährt davon?"}

    for wort, art, satz in (("morgen", "morgen", "Notiert. Dann fang an: ein Block am ersten Schritt."), ("abend", "abend", "Notiert. Feierabend ist auch eine Entscheidung."),
                            ("journal", "journal", "Im Tagebuch."), ("woche", "woche", "Wochenritual notiert."), ("notiz", "notiz", "Notiert.")):
        m = re.match(rf"^{wort}\s*:\s*(.+)$", t, re.I | re.S)
        if m:
            xp = notiere(art, m.group(1).strip(), heute)
            return {"art": art, "xp": xp, "text": satz}

    m = re.match(r"^fokus\b\s*(.*)$", t, re.I)
    if m:
        eintrag = m.group(1).strip() or "fokus"
        if _fokus_doppelt(eintrag, heute, service._zahl(service.einstellungen().get("fokus_minuten"), 25)):
            return {"art": "schon", "text": "Diesen Block habe ich schon notiert."}
        xp = notiere("fokus", eintrag, heute)
        am_engpass = service._id(eintrag) in _spiel_kontext()[0]
        return {"art": "fokus", "xp": xp, "konfetti": am_engpass,
                "text": "Ein Block am Engpass. Das ist die Arbeit, die dein Unternehmen bewegt. Noch einer?" if am_engpass
                else "Ein Block. Gut. Der nächste am Engpass?"}

    m = re.match(r"^geschafft\b\s*(.*)$", t, re.I)
    if m:
        rest = m.group(1).strip()
        zusatz = ""
        mz = service.monatsziele(heute)
        mk = re.match(r"^(\S+)(?:\s+(\d+))?\b", rest)
        zeile = next((z for z in mz["zeilen"] if mk and mk.group(1).lower() in (z["kuerzel"].lower(), z["ziel"].lower())), None) if mz.get("monat") else None
        if zeile:
            n = int(mk.group(2) or 1)
            neu = zeile["geschafft"] + n
            _monatsziel_setzen(mz["monat"], zeile["ziel"], neu)
            zusatz = f" {zeile['ziel']}: {neu}" + (f" von {zeile['soll']}" if zeile["soll"] is not None else "") + f" im {mz['monat_name']}."
        xp = notiere("geschafft", rest or "geschafft", heute)
        return {"art": "geschafft", "xp": xp, "konfetti": True, "text": "Geschafft. Dafür machst du das alles." + zusatz}

    m = re.match(r"^(?:idee\s+)?gestrichen\b\s*(.*)$", t, re.I)
    if m:
        xp = notiere("gestrichen", m.group(1).strip() or "gestrichen", heute)
        return {"art": "gestrichen", "xp": xp, "text": "Gestrichen. Jede nicht umgesetzte Idee bindet Energie."}

    # Eigene Gewohnheiten: jede weitere Art aus der XP-Tabelle in Regeln.md gilt als Befehl („sport“, „lesen 20 Seiten“).
    erstes = tl.split()[0].rstrip(":") if tl.split() else ""
    eigene = {r["Art"].lower() for r in vaultio.tab(service.REGELN, "XP")} - RESERVIERT
    if erstes in eigene:
        rest = t.split(None, 1)[1].strip() if len(t.split(None, 1)) > 1 else erstes
        xp = notiere(erstes, rest, heute)
        return {"art": erstes, "xp": xp, "text": f"{erstes.capitalize()} notiert. Dranbleiben zählt."}

    if tl in ("was steht an?", "was steht an", "status", "lage"):
        d = service.dashboard_leicht(heute)
        return {"art": "lage", "text": d}
    notiere("notiz", t, heute)
    return {"art": "notiz", "text": "Ich habe es notiert. "
            "Hier verstehe ich: „neu: …“, „idee: …“, „A1 schritt …“, „A1 tag di“, „A1 zeit 14:00“, „A1 dauer 45“, „A1 engpass“, „A1 nach oben“, "
            "„A1 erledigt“ oder „A1 erledigt 40“, „zusage … bis Freitag“, „C1 gehalten“, „geschafft BA 2“, „sport“."}


def _monatsziel_setzen(monat: str, ziel: str, geschafft: int) -> None:
    """Zeile in Monatsziele.md ist durch Monat + Ziel bestimmt, deshalb hier eigenes Suchen statt zeile_aendern."""
    lines = vaultio.text("Monatsziele.md").splitlines()
    i, header = vaultio._kopf(lines, "Soll")
    j = i + 2
    while j < len(lines) and lines[j].strip().startswith("|"):
        c = vaultio._zellen(lines[j], len(header))
        if c[header.index("Monat")] == monat and c[header.index("Ziel")] == ziel:
            c[header.index("Geschafft")] = str(geschafft)
            lines[j] = "| " + " | ".join(c) + " |"
            vaultio._schreiben("Monatsziele.md", lines)
            return
        j += 1
