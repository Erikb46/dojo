"""Routen: /api/dashboard, /api/sag, /api/aufgabe, /api/bericht"""
from __future__ import annotations

from . import chat, service


def route(method: str, path: str, body: dict):
    if path == "/api/dashboard":
        return service.dashboard()
    if path == "/api/sag" and method == "POST":
        text = (body.get("text") or "").strip()[:4000]
        if not text:
            raise ValueError("leere Nachricht")
        return chat.antwort(text)
    if path == "/api/aufgabe" and method == "POST":
        return service.aufgabe_setzen(str(body.get("id") or "").strip().upper(), body.get("felder") or {})
    if path == "/api/bericht":
        return {"text": service.bericht()}
    raise KeyError(path)
