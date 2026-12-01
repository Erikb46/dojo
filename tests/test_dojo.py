"""Tests laufen auf einer Kopie der Fixtures in einem temporären Ordner, nie auf echten Daten."""
import shutil
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

VORLAGE = Path(__file__).parent / "fixtures"


class DojoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(VORLAGE, self.tmp / "daten")
        from dojo import config
        self._alt = (config.US, config.AW_URL, config.CACHE)
        config.US, config.AW_URL, config.CACHE = self.tmp / "daten", "http://127.0.0.1:9", self.tmp / "cache.json"

    def tearDown(self):
        from dojo import config
        config.US, config.AW_URL, config.CACHE = self._alt
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_aufgabe_anlegen_schritt_erledigen(self):
        from dojo import chat, service
        heute = date(2026, 11, 13)
        r = chat.antwort("neu: Rohmaterial sichten", heute)
        self.assertIn("A2", r["text"])
        chat.antwort("A2 schritt Ordner öffnen, 3 Dateien markieren", heute)
        a = service.aufgaben(heute, 14)
        self.assertEqual(a["offen"][1]["schritt"], "Ordner öffnen, 3 Dateien markieren")
        self.assertTrue(a["offen"][0]["regal"])          # A1 liegt seit 01.10.
        r = chat.antwort("A1 erledigt", heute)
        self.assertEqual(r["xp"], 90)                    # erledigt 30 + regal 60
        self.assertEqual([x["id"] for x in service.aufgaben(heute, 14)["offen"]], ["A2"])

    def test_zusage_und_wortquote(self):
        from dojo import chat, service
        heute = date(2026, 11, 13)                       # Freitag
        r = chat.antwort("zusage Kapitel 2 fertig bis Montag", heute)
        self.assertIn("16.11.", r["text"])
        self.assertEqual(service.commitments(heute)["offen"][0]["rest_tage"], 3)
        chat.antwort("C1 gehalten", heute)
        c = service.commitments(heute)
        self.assertEqual((c["gehalten"], c["quote"], len(c["offen"]), c["buddy"]["Wer"]), (1, 100, 0, "offen"))

    def test_engpass_dreifach_und_fokus_nur_einmal(self):
        from dojo import chat, service
        heute = date(2026, 11, 13)
        chat.antwort("neu: Kapitel schreiben", heute)                     # A2
        self.assertIn("Engpass", chat.antwort("A2 engpass", heute)["text"])
        self.assertEqual(service.aufgaben(heute, 14)["engpass_ids"], ["A2"])
        self.assertEqual(chat.antwort("fokus A1 Ordner sichten", heute)["xp"], 25)
        r = chat.antwort("fokus A2 Gliederung", heute)
        self.assertEqual((r["xp"], r["konfetti"]), (75, True))            # dreifach am Engpass
        r = chat.antwort("fokus A2 Gliederung", heute)                    # zweiter Tab meldet denselben Block
        self.assertEqual(r["art"], "schon")
        self.assertEqual(chat.antwort("A2 erledigt", heute)["xp"], 90)    # 30 × 3
        sp = service.spiel(service.tagebuch(), ["A2"], 3)
        self.assertEqual(sp["xp"], 25 + 75 + 90)
        self.assertEqual({q["art"] for q in sp["quellen"]}, {"fokus", "fokus am Engpass", "erledigt am Engpass"})
        chat.antwort("A2 engpass nein", heute)                            # Markierung weg → normale Punkte
        self.assertEqual(service.spiel(service.tagebuch(), service.aufgaben(heute, 14)["engpass_ids"], 3)["xp"], 25 + 25 + 30)

    def test_rituale_serie_und_eigene_gewohnheiten(self):
        from dojo import chat, service
        heute = date(2026, 11, 13)                       # Freitag
        for k in range(3):
            self.assertEqual(chat.antwort("morgen: (1) Schreiben (2) Handy weg", heute - timedelta(days=k))["xp"], 10)
        chat.antwort("morgen: nach dem Wochenende", date(2026, 11, 16))
        r = service.rituale(service.tagebuch(), date(2026, 11, 16))
        self.assertEqual((r["serie"], r["morgen"], r["abend"], r["aktiv"], len(r["fragen"]["morgen"])), (4, True, False, True, 2))
        self.assertEqual(chat.antwort("lesen 20 Seiten", heute)["xp"], 15)          # eigene Zeile aus der XP-Tabelle
        self.assertEqual(chat.antwort("sport", heute)["xp"], 20)
        self.assertEqual(chat.antwort("einfach so ein Satz", heute)["art"], "notiz")

    def test_unterstufen_sortieren_ideen(self):
        from dojo import chat, service
        heute = date(2026, 11, 13)
        sp = service.spiel([])
        self.assertEqual([s["name"] for s in sp["stufen"]][:7], ["Weiß", "Weiß-Gelb", "Weiß-Grün", "Weiß-Blau", "Weiß-Rot", "Weiß-Schwarz", "Gelb"])
        self.assertEqual((len(sp["stufen"]), sp["stufen"][1]["ab"], sp["stufen"][6]["ab"]), (21, 250, 1500))
        sp = service.spiel([{"Art": "geschafft"}, {"Art": "geschafft"}])            # 300 XP
        self.assertEqual((sp["guertel"], sp["basis"], sp["streifen"], sp["level"]), ("Weiß-Gelb", "Weiß", "Gelb", 2))
        chat.antwort("neu: Zweite", heute)
        chat.antwort("neu: Dritte", heute)
        chat.antwort("A3 nach oben", heute)
        self.assertEqual([x["id"] for x in service.aufgaben(heute, 14)["offen"]], ["A3", "A1", "A2"])
        chat.antwort("A2 vor A3", heute)
        self.assertEqual([x["id"] for x in service.aufgaben(heute, 14)["offen"]], ["A2", "A3", "A1"])
        self.assertIn("I1", chat.antwort("idee: Podcast starten", heute)["text"])
        self.assertEqual(len(service.aufgaben(heute, 14)["offen"]), 3)               # Idee ist keine Aufgabe
        self.assertEqual(chat.antwort("I1 gestrichen", heute)["xp"], 20)

    def test_doppelt_erledigt_aendert_nichts(self):
        from dojo import chat, service
        heute = date(2026, 11, 13)
        chat.antwort("neu: Zweite", heute)
        r = chat.antwort("A1 erledigt", heute)
        self.assertEqual(r["erledigt"], "A1")
        self.assertIn("Als Nächstes: A2", r["text"])
        xp = service.spiel(service.tagebuch())["xp"]
        self.assertEqual(chat.antwort("A1 erledigt", heute)["art"], "schon")
        self.assertEqual(service.spiel(service.tagebuch())["xp"], xp)            # keine doppelten Punkte

    def test_wochenplan_tag_zeit_dauer(self):
        from dojo import chat, service
        heute = date(2026, 11, 11)                       # Mittwoch
        for t in ("Heute spät", "Heute früh", "Freitag", "Nächste Woche", "Überfällig"):
            chat.antwort("neu: " + t, heute)             # A2 … A6
        chat.antwort("A2 tag heute", heute); chat.antwort("A2 zeit 15:00", heute); chat.antwort("A2 dauer 1,5 h", heute)
        chat.antwort("A3 tag mi", heute); chat.antwort("A3 zeit 9:30", heute); chat.antwort("A3 dauer 45", heute)
        self.assertIn("13.11.", chat.antwort("A4 tag fr", heute)["text"])
        chat.antwort("A5 tag 18.11.", heute)
        chat.antwort("A6 tag 09.11.", heute)
        chat.antwort("A6 engpass", heute)
        self.assertEqual(chat.antwort("A2 tag quatsch", heute)["art"], "frage")
        a = service.aufgaben(heute, 14)
        zeile = {x["id"]: x for x in a["offen"]}
        self.assertEqual((zeile["A2"]["tag"], zeile["A2"]["zeit"], zeile["A2"]["dauer"]), ("2026-11-11", "15:00", 90))
        self.assertTrue(zeile["A6"]["ueberfaellig"])
        self.assertEqual(a["erste"]["id"], "A2")         # oberste Aufgabe, die heute dran ist – nicht das undatierte A1
        self.assertEqual(a["engpass_erste"]["id"], "A6")
        w = service.woche(heute, a["offen"], 2.0, {"tage": []})
        mi = w["tage"][2]
        self.assertEqual((mi["wt"], mi["heute"], mi["ids"]), ("Mi", True, ["A3", "A2", "A6"]))   # nach Uhrzeit, Überfälliges rutscht auf heute
        self.assertEqual((mi["geplant_min"], mi["realistisch_min"], mi["ohne_dauer"], mi["engpass_geplant"]), (135, 270, 1, True))
        self.assertEqual((w["tage"][4]["ids"], w["spaeter"], w["ohne_tag"]), (["A4"], ["A5"], ["A1"]))

    def test_schaetzfaktor(self):
        from dojo import chat, service
        heute = date(2026, 11, 13)
        for i, (dauer, ist) in enumerate(((30, 60), (20, 30), (60, 120)), start=2):
            chat.antwort(f"neu: Aufgabe {i}", heute)
            chat.antwort(f"A{i} dauer {dauer}", heute)
            self.assertIn(f"gebraucht {ist}", chat.antwort(f"A{i} erledigt {ist}", heute)["text"])
        s = service.schaetzung(service.aufgaben(heute, 14)["alle"])
        self.assertEqual((s["anzahl"], s["faktor"], s["belastbar"]), (3, round(210 / 110, 2), True))
        chat.antwort("neu: Mit Uhr", heute)              # ohne Zeitangabe zählt die Zeit aus den Fokusblöcken
        chat.antwort("A5 dauer 25", heute)
        chat.antwort("fokus A5 erster Schritt", heute)
        chat.antwort("A5 erledigt", heute)
        self.assertEqual({a["id"]: a["ist"] for a in service.aufgaben(heute, 14)["alle"]}["A5"], 25)
        self.assertEqual(service.minuten("1:30"), 90)
        self.assertIsNone(service.minuten("bald"))

    def test_monatsziele(self):
        from dojo import chat, service
        heute = date(2026, 11, 2)
        m = service.monatsziele(heute)
        self.assertEqual((m["monat"], m["soll"], m["geschafft"], m["rest_tage"], m["soll_fehlt"]), ("2026-11", 6, 2, 28, ["Ziel B"]))
        r = chat.antwort("geschafft KA 3", heute)
        self.assertEqual(r["xp"], 150)
        self.assertIn("5 von 6", r["text"])
        self.assertEqual(service.monatsziele(heute)["geschafft"], 5)
        self.assertEqual(service.monatsziele(date(2026, 12, 1))["frist"], "2026-12-31")
        self.assertIsNone(service.monatsziele(date(2027, 1, 1))["monat"])

    def test_dashboard_und_bericht_ohne_tracking(self):
        from dojo import chat, service
        heute = date.today()
        chat.antwort("neu: Kapitel schreiben", heute)
        chat.antwort("A2 engpass", heute)
        chat.antwort("A2 tag heute", heute)
        chat.antwort("fokus A2 Gliederung", heute)
        d = service.dashboard(heute)
        self.assertEqual(d["aufgaben"]["erste"]["id"], "A2")
        self.assertEqual((d["engpass_zeit"]["gemessen"], d["engpass_zeit"]["heute_min"], d["engpass_zeit"]["serie"]), (False, 25, 1))
        self.assertEqual([k["name"] for k in d["kennzahlen"]], ["Am Engpass", "Monatsziele", "Fokusblöcke", "Wort gehalten"])
        self.assertEqual((d["bloecke"], d["mentor"]["name"]), ({"A2": 1}, "Sensei"))
        self.assertTrue(d["interventionen"])
        self.assertEqual(service.aufgabe_setzen("A2", {"dauer": "40", "zeit": "10:00"})["geaendert"], ["Dauer", "Zeit"])
        with self.assertRaises(ValueError):
            service.aufgabe_setzen("A2", {"dauer": "bald"})
        b = service.bericht(heute)
        self.assertIn("Zeit am Engpass (Fokusblöcke): 0:25 h", b)
        self.assertIn("Zusagen: 0 gehalten", b)

    def test_beispieldaten_anlegen_und_laden(self):
        from dojo import beispiel, config, service
        heute = date(2026, 3, 4)
        ziel = self.tmp / "neu"
        self.assertEqual(beispiel.anlegen(ziel, heute), 7)
        self.assertNotIn("{{", "".join(f.read_text(encoding="utf-8") for f in ziel.glob("*.md")))
        config.US = ziel
        d = service.dashboard(heute)
        self.assertEqual((d["aufgaben"]["erste"]["id"], d["monatsziele"]["monat"], d["commitments"]["quote"]), ("A7", "2026-03", 100))
        self.assertGreater(d["spiel"]["xp"], 500)
        self.assertEqual(d["schaetzung"]["anzahl"], 4)
        self.assertEqual(beispiel.aufloesen("{{T}} {{T+2}} {{T-5}} {{M}}", heute), "2026-03-04 2026-03-06 2026-02-27 2026-03")

    def test_tracking(self):
        from dojo import service, tracking, vaultio
        regeln = vaultio.tab(service.REGELN, "Muster")
        self.assertEqual(tracking.einordnen("Microsoft Word", "Kapitel 3", regeln), "Schreiben")
        self.assertEqual(tracking.einordnen("Finder", "Dokumente", regeln), "Unklar")
        self.assertEqual(tracking.tag(regeln), {"aktiv": False})
        self.assertEqual(tracking._zeit("2026-11-13T08:00:00.12Z").microsecond, 120000)
        start = datetime(2026, 11, 13).astimezone()
        ende = start + timedelta(days=1)

        def ev(stunde, minuten, **data):
            return {"timestamp": (start + timedelta(hours=stunde)).isoformat(), "duration": minuten * 60, "data": data}
        fenster = [ev(0, 60, app="Microsoft Word", title="Nachtschicht"), ev(1, 480, app="loginwindow", title=""),
                   ev(5, 1, app="Finder", title="kurz aufgewacht"),
                   ev(10.5, 90, app="Microsoft Word", title="Kapitel"), ev(12, 60, app="Claude", title="Chat")]
        afk = [ev(0, 60, status="not-afk"), ev(1, 240, status="afk"), ev(5, 1, status="not-afk"), ev(10.5, 150, status="not-afk")]
        t = tracking.auswerten(fenster, afk, regeln, start, ende, "04:00")
        self.assertEqual(t["erster"], "10:30")                           # weder die Nachtstunde noch das kurze Aufwachen zählen als Start
        self.assertEqual({x["z"]: x["min"] for x in t["summen"]}, {"Schreiben": 150, "Basteln": 60, "Unklar": 1})
        self.assertEqual(t["aktiv_stunden"], 3.52)                       # Sperrbildschirm ist keine Arbeit
        nur_weg = tracking.auswerten(fenster, [ev(0, 1440, status="afk")], regeln, start, ende)
        self.assertEqual(nur_weg["aktiv_stunden"], 0)                    # ganzer Tag abwesend → nichts, nicht 24 h


if __name__ == "__main__":
    unittest.main()
