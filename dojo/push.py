"""Mitteilungen auf dem Mac, solange der Server läuft. Höchstens eine je Abstand, nur bei echtem Signal."""
from __future__ import annotations

import re
import subprocess
import sys
import threading
import time

RUHE = {"ruhe", "leer"}


def _senden(text: str, titel: str) -> None:
    sauber = re.sub(r"<[^>]+>", "", text).replace('"', "'").replace("\\", "")
    titel = re.sub(r'["\\\\]', "", titel)
    subprocess.run(["osascript", "-e", f'display notification "{sauber}" with title "{titel}" sound name "Glass"'],
                   timeout=10, check=False)


def _schleife() -> None:
    from . import service
    letzter, letztes_signal = 0.0, ""
    time.sleep(90)
    while True:
        try:
            e = service.einstellungen()
            if (e.get("mac_push") or "nein").lower().startswith("j"):
                d = service.dashboard()
                i = d["interventionen"][0]
                abstand = service._zahl(e.get("mac_push_abstand_min"), 120) * 60
                faellig = time.time() - letzter >= abstand or (i["signal"] != letztes_signal and time.time() - letzter >= 900)
                if i["signal"] not in RUHE and faellig:
                    _senden(i["text"], d["mentor"]["name"])
                    letzter, letztes_signal = time.time(), i["signal"]
        except Exception:  # noqa – eine Mitteilung darf nie den Server stören
            pass
        time.sleep(600)


def starten() -> None:
    if sys.platform == "darwin":
        threading.Thread(target=_schleife, daemon=True, name="dojo-push").start()
