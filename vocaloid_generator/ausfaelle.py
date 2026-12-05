# ausfaelle.py – Stille Ausfälle sichtbar machen (1.16.0, Nr. 23)
#
# Ein Baustein, der nicht lädt, hält keinen Song an: der Mix läuft ohne Airwindows, die eigenen Synths spielen statt
# Surge XT, der Hör-Check fällt weg, NEUTRINO singt ohne Support-Stimme. Bis 1.15 stand das nur im Protokoll, und auf
# Strikers PC fielen so vier Bausteine wochenlang bei jedem Song aus, ohne dass er es sah.
#
# Jetzt meldet jeder dieser Bausteine hier, wenn er ausfällt (report) und wenn er wieder geht (working). Unter dem
# Player steht nach dem Song je Baustein EINE Zeile „… geht gerade nicht“ mit dem Grund und einem Knopf, der hilft
# (neu einrichten oder ausschalten). „System prüfen“ zeigt dieselben Zeilen. Was ausfällt, bleibt in ausfaelle.json im
# Datenordner, bis der Baustein wieder geht: so sieht man auch nach einem Neustart, seit wann und wie oft.
import json
import logging
import os
import threading
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

import config

log = logging.getLogger(__name__)

FILE = "ausfaelle.json"         # im Datenordner


@dataclass(frozen=True)
class Part:
    key: str
    name: str                   # „Airwindows“: steht vorn in der Zeile („Airwindows geht gerade nicht“)
    loses: str                  # was dem Song dann fehlt, ein Satz
    component: str = ""         # Baustein aus einrichten.COMPONENTS: Reparieren richtet ihn neu ein
    setting: str = ""           # oder diese Einstellung: Reparieren schaltet sie aus
    fix: str = ""               # was der Knopf macht, für die Beschriftung
    fresh: bool = False         # vor dem Einrichten den Ordner löschen (das Setup-Skript lädt sonst nichts neu)


PARTS = {
    "airwindows": Part("airwindows", "Airwindows", "Der Mix läuft ohne Bandsättigung und analoges Mischpult.",
                       component="airwindows", fix="Neu einrichten"),
    "surge": Part("surge", "Surge XT", "Supersaw, Pluck, Chip-Lead, Akkorde und Reese-Bass spielen die eigenen "
                  "Synths.", component="surge", fix="Neu einrichten", fresh=True),
    "hoercheck": Part("hoercheck", "Der Hör-Check", "Niemand prüft, ob man den Text versteht.",
                      component="hoercheck", fix="Neu einrichten"),
    "support": Part("support", "Die Support-Stimme", "NEUTRINO singt ohne sie.", setting="support_singer",
                    fix="Ausschalten"),
}

_lock = threading.Lock()
_now: dict = {}                 # key → Grund: was im laufenden Song ausgefallen ist


@dataclass(frozen=True)
class Failure:
    part: Part
    detail: str                 # der Grund, so wie ihn der Baustein meldet
    since: str = ""             # erster Ausfall (ISO-Zeit)
    count: int = 1              # bei so vielen Songs fiel er aus

    def line(self) -> str:
        return f"{self.part.name} geht gerade nicht: {self.part.loses}"

    def describe(self) -> str:
        times = f"seit {self.since[:16].replace('T', ' ')}, bei {self.count} Song{'s' if self.count != 1 else ''}" \
            if self.since else ""
        return f"{self.detail}" + (f" ({times})" if times else "")


def path() -> str:
    return os.path.join(config.DATA_DIR, FILE)


def _load() -> dict:
    try:
        with open(path(), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(data: dict) -> None:
    try:
        os.makedirs(config.DATA_DIR, exist_ok=True)
        with open(path(), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    except OSError as e:
        log.debug("%s nicht gespeichert: %s", FILE, e)


def start() -> None:
    """Ein neuer Song beginnt: was der letzte meldete, gilt nicht mehr für ihn."""
    with _lock:
        _now.clear()


def report(key: str, detail: str) -> None:
    """Ein Baustein fällt aus. Pro Song zählt jeder einmal; der erste Grund bleibt."""
    if key not in PARTS:
        raise KeyError(key)
    detail = " ".join(str(detail).split())[:600] or "ohne Meldung"
    with _lock:
        if key in _now:
            return
        _now[key] = detail
        data = _load()
        entry = data.get(key) or {"since": datetime.now().isoformat(timespec="seconds"), "count": 0}
        entry.update(detail=detail, last=datetime.now().isoformat(timespec="seconds"),
                     count=int(entry.get("count", 0)) + 1)
        data[key] = entry
        _save(data)
    log.warning("%s fällt aus: %s", PARTS[key].name, detail)


def working(key: str) -> None:
    """Der Baustein ging wieder: seine Zeile verschwindet."""
    with _lock:
        _now.pop(key, None)
        data = _load()
        if key in data:
            data.pop(key)
            _save(data)
            log.info("%s geht wieder", PARTS[key].name)


def current() -> list:
    """[Failure] der Bausteine, die im laufenden (oder letzten) Song ausgefallen sind."""
    with _lock:
        now = dict(_now)
    data = _load()
    return [Failure(PARTS[k], detail, data.get(k, {}).get("since", ""), int(data.get(k, {}).get("count", 1)))
            for k, detail in now.items()]


def known() -> list:
    """[Failure] aller Bausteine, die beim letzten Mal ausfielen und seitdem nicht wieder gingen (auch nach einem
    Neustart; für „System prüfen“ und den Fehlerbericht)."""
    out = []
    for key, entry in _load().items():
        if key in PARTS and isinstance(entry, dict):
            out.append(Failure(PARTS[key], str(entry.get("detail", "")), str(entry.get("since", "")),
                               int(entry.get("count", 1))))
    return out


def repair(key: str, settings=None, say=log.info) -> str:
    """Was der Knopf „Reparieren“ macht: den Baustein neu einrichten oder die Einstellung ausschalten. Rückgabe: ein
    Satz fürs Fenster. Die Meldung ist danach vergessen; fällt der Baustein beim nächsten Song wieder aus, kommt sie
    wieder."""
    part = PARTS[key]
    if part.setting:
        if settings is None:
            raise ValueError("ohne Einstellungen lässt sich nichts ausschalten")
        current = getattr(settings, part.setting)
        setattr(settings, part.setting, "" if isinstance(current, str) else False)
        forget(key)
        return f"{part.name} ist ausgeschaltet."
    import einrichten
    import speicher
    if part.fresh:
        speicher.remove(part.component)
    done = einrichten.install([part.component], say).get(part.component, False)
    forget(key)
    if not done:
        return f"{part.name} ließ sich nicht neu einrichten (Ausgabe in {einrichten.log_path()})."
    return f"{part.name} ist neu eingerichtet. Ob es jetzt geht, zeigt der nächste Song oder „System prüfen“."


def forget(key: Optional[str] = None) -> None:
    """Eine Meldung (oder alle) vergessen, z. B. nachdem Reparieren lief; geht es noch nicht, kommt sie wieder."""
    with _lock:
        data = _load()
        for k in ([key] if key else list(data)):
            data.pop(k, None)
            _now.pop(k, None)
        _save(data)
