# teilsingen.py – 1.16.0 Nr. 4: nur die geänderten Phrasen neu singen
"""Ändert sich am Text oder an der Melodie nur ein Teil des Songs, singt NEUTRINO nur die Phrasen neu, die anders
sind. Der Rest kommt aus der letzten Aufnahme derselben Stimme mit demselben StyleShift (singing.TAKE_CACHE).

So geht es:
- Zu jeder gesungenen Aufnahme merkt sich INDEX (im Ordner _gesungen) ihre Phrasen: Start, Ende und eine Signatur
  aus Tönen, Silben und den Pausen davor und danach. Gemerkt wird je „Familie“: gleiches Tempo, gleiche Tonart der
  Stimme, gleiche Notations-Optionen, gleiche Stimme, gleicher StyleShift, gleiche Fassung (singing._neutrino).
- Fehlt die neue Aufnahme im Zwischenspeicher, vergleicht sing_changed die Phrasen mit der letzten Aufnahme der
  Familie. Gleich lange Songs mit wenigen geänderten Phrasen: NEUTRINO singt nur Stellen um sie herum (ab einem
  Taktanfang, wie die Reparatur einer Phrase in vocal_repair), geschnitten wird in der Mitte der Pausen zu den
  unveränderten Phrasen, mit kurzer Blende. Verschwundene Phrasen werden still.
- Sonst (anderes Tempo, andere Länge, mehr als MAX_SHARE neu, zu viele Stellen) singt NEUTRINO alles wie bisher.
"""

import hashlib
import json
import logging
import math
import os
import tempfile
from dataclasses import dataclass
from typing import Callable, Optional

import numpy as np

import cancel

log = logging.getLogger(__name__)

ACTIVE = True             # die Tests der alten Teile schalten es aus (conftest), test_teilsingen.py holt es zurück
INDEX = "teile.json"      # im Ordner _gesungen
JOIN_GAP = 6.0            # Sekunden: so nahe Stellen singt NEUTRINO in einem Lauf
MAX_SHARE = 0.6           # ist mehr als dieser Anteil des Gesangs neu, singt NEUTRINO alles
MAX_REGIONS = 8           # jeder Lauf lädt die Stimme neu; mehr Stellen lohnen sich nicht
PREROLL = 0.2             # Sekunden Vorlauf vor der ersten neuen Note
EDGE = 0.5                # höchstens so weit vor und nach einer Stelle wird die alte Aufnahme ersetzt
FADE = 0.015              # Sekunden Blende an den Schnitten


@dataclass(frozen=True)
class Lines:
    """Woraus die MusicXML einer Aufnahme entstand: die Noten und Silben, wie erstelle_musicxml sie bekam."""
    data: list
    silben: list
    transpose: int = 0


@dataclass(frozen=True)
class Phrase:
    start: float          # Sekunden ab Songanfang
    end: float
    sig: str
    notes: tuple          # Nummern der Töne (0 = erster gesungener Ton)


def family(settings, lines: Lines, voice: str) -> str:
    """Schlüssel der Aufnahmen, die sich Phrase für Phrase vergleichen lassen. voice: Stimme, StyleShift, NEUTRINO
    und Fassung (von singing._neutrino)."""
    import neutrino_score
    text = f"{float(settings.bpm):.4f}|{lines.transpose}|{neutrino_score.options(settings)!r}|{voice}"
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def _syllable(silben: list, i: int) -> tuple:
    s = silben[i] if i < len(silben) else "ら"
    return (str(s), bool(getattr(s, "word_start", False)), bool(getattr(s, "melisma", False)),
            bool(getattr(s, "long", False)))


def phrases(settings, lines: Lines) -> list:
    """Die Phrasen der Noten als [Phrase]. Die Signatur enthält die Pausen davor und danach: Atemzeichen und gebundene
    Pausen hängen an ihnen."""
    import voice_fx
    notes = voice_fx.timeline(lines.data, settings.bpm)
    groups = voice_fx.phrases(notes)
    out, i = [], 0
    for g, group in enumerate(groups):
        idx = tuple(range(i, i + len(group)))
        i += len(group)
        before = round(groups[g - 1][-1].end, 3) if g else None
        after = round(groups[g + 1][0].start, 3) if g + 1 < len(groups) else None
        items = [(round(n.start, 3), round(n.end, 3), int(n.pitch), _syllable(lines.silben, k))
                 for k, n in zip(idx, group)]
        sig = hashlib.sha1(repr((before, after, items)).encode("utf-8")).hexdigest()[:16]
        out.append(Phrase(group[0].start, group[-1].end, sig, idx))
    return out


def total(settings, lines: Lines) -> float:
    return sum(float(dur) for _, dur in lines.data) * 60.0 / settings.bpm


def _load(folder: str) -> dict:
    try:
        with open(os.path.join(folder, INDEX), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(folder: str, index: dict) -> None:
    path = os.path.join(folder, INDEX)
    try:
        if not index:
            if os.path.exists(path):
                os.remove(path)
            return
        os.makedirs(folder, exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(index, f)
        os.replace(path + ".tmp", path)
    except OSError as e:
        log.debug("Phrasen der Aufnahmen nicht gemerkt: %s", e)


def remember(folder: str, fam: str, key: str, settings, lines: Lines) -> None:
    """Diese Aufnahme (key im Zwischenspeicher) ist jetzt die letzte ihrer Familie."""
    index = _load(folder)
    index[fam] = {"key": key, "total": round(total(settings, lines), 4),
                  "phrases": [[round(p.start, 4), round(p.end, 4), p.sig] for p in phrases(settings, lines)]}
    _save(folder, index)


SPLICED = "_teil"          # im INDEX: Schlüssel der Aufnahmen, die aus Teilen zusammengesetzt sind


def spliced(folder: str, key: str) -> bool:
    """Ist die Aufnahme key aus Teilen zusammengesetzt? Ohne den Schalter partial_resing gilt sie dann nicht."""
    return key in _load(folder).get(SPLICED, [])


def mark(folder: str, key: str, pieces: bool) -> None:
    """Merken, ob die Aufnahme key aus Teilen zusammengesetzt (pieces) oder ganz gesungen ist."""
    index = _load(folder)
    keys = [k for k in index.get(SPLICED, []) if k != key] + ([key] if pieces else [])
    if keys != index.get(SPLICED, []):
        if keys:
            index[SPLICED] = keys
        else:
            index.pop(SPLICED, None)
        _save(folder, index)


def prune(folder: str, kept: set) -> None:
    """Nur Einträge behalten, deren Aufnahme noch im Zwischenspeicher liegt (kept: deren Schlüssel)."""
    index = _load(folder)
    if not index:
        return
    left = {fam: entry for fam, entry in index.items() if isinstance(entry, dict) and entry.get("key") in kept}
    pieces = [k for k in index.get(SPLICED, []) if k in kept]
    if pieces:
        left[SPLICED] = pieces
    if left != index:
        _save(folder, left)


@dataclass
class Region:
    start: float          # erste geänderte Stelle (Sekunden)
    end: float
    keep: set             # Nummern der Töne, die hier neu gesungen werden
    cut_a: float = 0.0    # ab hier ersetzt
    cut_b: float = 0.0    # bis hier


def plan(old: list, new: list, length: float) -> Optional[list]:
    """Die Stellen, die neu gesungen werden müssen, oder None, wenn sich Teilsingen nicht lohnt (oder nichts anders
    ist: dann stimmt etwas anderes nicht, und NEUTRINO singt sicherheitshalber alles). old: [(Start, Ende,
    Signatur)] der letzten Aufnahme; new: [Phrase]; length: Länge der alten Aufnahme in Sekunden."""
    old_sigs = {sig for _, _, sig in old}
    new_sigs = {p.sig for p in new}
    changed = [p for p in new if p.sig not in old_sigs]
    removed = [(s, e) for s, e, sig in old if sig not in new_sigs]
    spans = sorted([(p.start, p.end) for p in changed] + removed)
    if not spans:
        return None
    merged = [list(spans[0])]
    for s, e in spans[1:]:
        if s - merged[-1][1] < JOIN_GAP:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    if len(merged) > MAX_REGIONS:
        return None
    unchanged = [p for p in new if p.sig in old_sigs]
    regions = []
    for a, b in merged:
        inside = [p for p in new if p.end > a - 1e-6 and p.start < b + 1e-6]
        keep = {i for p in inside for i in p.notes}
        a = min([a] + [p.start for p in inside])
        b = max([b] + [p.end for p in inside])
        before = max((p.end for p in unchanged if p.end <= a + 1e-6), default=0.0)
        after = min((p.start for p in unchanged if p.start >= b - 1e-6), default=length)
        cut_a = max((before + a) / 2, a - EDGE, 0.0)
        cut_b = min((b + after) / 2, b + EDGE, length)
        regions.append(Region(a, b, keep, cut_a, cut_b))
    sung = sum(p.end - p.start for p in new) or 1.0
    again = sum(p.end - p.start for p in new if any(p.notes and p.notes[0] in r.keep for r in regions))
    if again / sung > MAX_SHARE:
        return None
    return regions


def _patch(audio: np.ndarray, rate: int, fresh: Optional[np.ndarray], offset: float, cut_a: float,
           cut_b: float) -> None:
    """audio[cut_a:cut_b] durch fresh (beginnt bei offset Sekunden) ersetzen, mit kurzer Blende an beiden Enden."""
    a, b = max(0, round(cut_a * rate)), min(len(audio), round(cut_b * rate))
    if a >= b:
        return
    patch = np.zeros_like(audio[a:b])
    if fresh is not None:
        idx = np.arange(a, b) - round(offset * rate)
        valid = (idx >= 0) & (idx < len(fresh))
        patch[valid] = fresh[idx[valid]]
    fade = min(round(FADE * rate), (b - a) // 2)
    weights = np.ones((b - a, 1), dtype=audio.dtype)
    if fade:
        weights[:fade, 0] = np.linspace(0, 1, fade)
        weights[-fade:, 0] = np.linspace(1, 0, fade)
    audio[a:b] = audio[a:b] * (1 - weights) + patch * weights


def _fit(fresh: np.ndarray, fresh_rate: int, rate: int, channels: int) -> np.ndarray:
    if fresh_rate != rate:
        from scipy.signal import resample_poly
        d = math.gcd(rate, fresh_rate)
        fresh = resample_poly(fresh, rate // d, fresh_rate // d, axis=0).astype(np.float32)
    if fresh.shape[1] != channels:
        fresh = np.repeat(fresh.mean(axis=1, keepdims=True), channels, axis=1)
    return fresh


def _bar_beats(settings) -> float:
    import meter
    m = meter.get(getattr(settings, "meter", "4/4"))
    return m.bar_beats / max(1, m.bars_per_bar)


def sing_changed(settings, lines: Lines, wav: str, folder: str, fam: str,
                 synth: Callable[[str, str], None]) -> bool:
    """Nur die geänderten Phrasen neu singen und mit der letzten Aufnahme der Familie nach wav schreiben.
    synth(xml, wav): NEUTRINO singt eine MusicXML (mit StyleShift und Support-Stimme der Aufnahme).
    Rückgabe False: es ging nicht oder lohnt sich nicht, dann singt NEUTRINO alles."""
    import soundfile as sf

    import neutrino_score
    import voice_fx
    from vocal_synthesizer import erstelle_musicxml
    entry = _load(folder).get(fam)
    if not isinstance(entry, dict):
        return False
    source = os.path.join(folder, f"{entry.get('key')}.flac")
    if not os.path.exists(source) or abs(float(entry.get("total", -1)) - total(settings, lines)) > 1e-3:
        return False
    try:
        old = [(float(s), float(e), str(sig)) for s, e, sig in entry.get("phrases", [])]
        audio, rate = sf.read(source, dtype="float32", always_2d=True)
    except (OSError, RuntimeError, ValueError, TypeError) as e:
        log.debug("Letzte Aufnahme %s nicht lesbar: %s", source, e)
        return False
    new = phrases(settings, lines)
    regions = plan(old, new, len(audio) / rate)
    if not regions:
        return False
    spb = 60.0 / settings.bpm
    bar = _bar_beats(settings)
    options = neutrino_score.options(settings)
    try:
        with tempfile.TemporaryDirectory(prefix="teilsingen-") as td:
            for n, r in enumerate(regions):
                if not r.keep:
                    _patch(audio, rate, None, 0.0, r.cut_a, r.cut_b)
                    continue
                cancel.check()
                start = min(r.cut_a, r.start - PREROLL)
                offset = max(0.0, math.floor(start / spb / bar + 1e-9) * bar)
                data, syllables = voice_fx.only_notes(lines.data, lines.silben, r.keep)
                data, syllables = voice_fx.excerpt(data, syllables, offset, r.end / spb + 1e-6)
                if not syllables:
                    return False
                tail = r.cut_b / spb - offset - sum(float(d) for _, d in data)
                data = data + [(None, round(max(0.0, tail) + 1.0, 4))]     # Platz zum Ausklingen
                xml = erstelle_musicxml(data, syllables, settings.bpm, os.path.join(td, f"stelle_{n + 1}.xml"),
                                        lines.transpose, options)
                if not xml:
                    return False
                part = os.path.join(td, f"stelle_{n + 1}.wav")
                synth(xml, part)
                fresh, fresh_rate = sf.read(part, dtype="float32", always_2d=True)
                if not len(fresh) or not np.isfinite(fresh).all() or not np.any(fresh):
                    raise RuntimeError("die neue Stelle ist stumm")
                _patch(audio, rate, _fit(fresh, fresh_rate, rate, audio.shape[1]), offset * spb, r.cut_a, r.cut_b)
    except cancel.Cancelled:
        raise
    except Exception as e:  # noqa: BLE001 – dann eben alles neu singen
        log.info("Nur die geänderten Phrasen zu singen ging nicht (%s); NEUTRINO singt alles", e)
        return False
    sf.write(wav, audio, rate, subtype="FLOAT")
    count = sum(1 for p in new if p.notes and any(p.notes[0] in r.keep for r in regions))
    where = ", ".join(f"{_clock(r.cut_a)}–{_clock(r.cut_b)}" for r in regions)
    log.info("Nur Geändertes neu gesungen: %d von %d Phrasen (%s), der Rest aus der letzten Aufnahme",
             count, len(new), where)
    LAST.update(phrases=count, total=len(new), regions=len(regions))
    return True


LAST: dict = {}           # was der letzte Teil-Lauf neu gesungen hat (für die Tests und das Protokoll)


def _clock(seconds: float) -> str:
    return f"{int(seconds // 60)}:{int(seconds % 60):02d}"
