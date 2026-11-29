# stimmenwahl.py – Jeder neue Song mit einer passenden Stimme und eigener Stimmfarbe (1.12.0)
#
# Bis 1.11 sang jeder Song die Stimme aus den Einstellungen; beim Wechsel des Stils kam die Lieblingsstimme aus dem
# Stimmen-Casting oder dem Produzenten-Profil. Bei Striker stand dort MERROW, also sang MERROW in 12 von 13 Stilen, und
# NAKUMO, SOMA und RUNO waren installiert, sangen aber nie (Verlauf: 27 Songs, nur MERROW und REINA).
#
# Stimme je Song abwechseln (voice_rotation): Ein neuer Song (ohne festen Seed) wählt unter den installierten
# NEUTRINO-Stimmen, die zum Stil (Genres laut studio-neutrino.com) und zum Tempo (Wohlfühlbereich) passen. Die gewählte
# Stimme der Einstellungen (also auch die Lieblingsstimme) zählt doppelt, die Stimmen der letzten Songs im Verlauf
# seltener. Männerstimmen (eine Oktave tiefer) singen in hohen Stilen (Kawaii, Idol-Pop, Future Bass, Hyperpop) nur,
# wenn der Stil zu ihren Genres gehört. Derselbe Seed, neu gewürfelte Teile und Songs aus dem Verlauf behalten ihre
# Stimme, weil sie in den Einstellungen des Songs steht.
#
# Stimmfarbe je Song (voice_color): der Seed verschiebt StyleShift, Vibrato und Hauch ein wenig, passend zum Stil. Die
# Werte aus den Einstellungen bleiben die Mitte; voice_color_base merkt sie sich, damit dieselbe Farbe nicht zweimal
# aufgeschlagen wird (Wieder-Öffnen, Remix).
import json
import logging
import os
import random
from typing import Optional

log = logging.getLogger(__name__)

ACTIVE = True                  # die Tests schalten es aus (conftest.py), test_vielfalt_1120.py wieder an
HIGH_CENTER = 68               # ab dieser mittleren Gesangslage (styles.vocal_center) ist ein Stil hoch
FAVORITE = 2.0                 # so viel mehr zählt die Stimme der Einstellungen
GENRE = 2.5                    # so viel mehr zählt eine Stimme, zu deren Genres der Stil gehört
OFF_TEMPO = 0.35               # so viel zählt eine Stimme außerhalb ihres Wohlfühltempos
RECENT = (0.3, 0.3, 0.6, 0.6)  # so viel zählt eine Stimme, die im letzten, vorletzten … Song sang
# Stimmfarbe je Stil: (StyleShift-Verschiebungen zur Auswahl, Vibrato-Faktor von–bis, Hauch-Faktor von–bis)
COLORS = {
    "Ballade": ((-1, 0, 0, 1), (0.9, 1.25), (1.0, 1.6)),
    "Lo-Fi": ((-1, -1, 0), (0.8, 1.1), (1.1, 1.7)),
    "City Pop": ((-1, 0, 1), (0.85, 1.15), (0.9, 1.4)),
    "Rock": ((0, 1, 1, -1), (0.8, 1.15), (0.6, 1.0)),
    "Dark Vocaloid": ((-1, -1, 0, 1), (0.85, 1.2), (0.7, 1.2)),
    "Wafuu-Rock": ((-1, 0, 1), (0.9, 1.3), (0.7, 1.1)),
    "Kawaii Chiptune": ((0, 1, 1), (0.7, 1.05), (0.7, 1.1)),
    "Idol-Pop": ((0, 1, 1, -1), (0.75, 1.1), (0.8, 1.2)),
    "Hyperpop": ((0, 1, -1), (0.6, 1.0), (0.6, 1.0)),
}
DEFAULT_COLOR = ((-1, 0, 1), (0.8, 1.2), (0.75, 1.35))
SHIFT_NAMES = {-1: "dunkler", 0: "wie eingestellt", 1: "heller"}


def installed(neutrino_dir: str) -> list:
    """Die wirklich installierten NEUTRINO-Stimmen (Ordner model); leer ohne NEUTRINO (keine Annahmen)."""
    model = os.path.join(neutrino_dir or "", "model")
    try:
        return sorted(d for d in os.listdir(model) if os.path.isdir(os.path.join(model, d)))
    except OSError:
        return []


def male(singer: str) -> bool:
    from vocal_synthesizer import OKTAVE_TIEFER
    return (singer or "").upper() in OKTAVE_TIEFER


def fit(singer: str, style: str, bpm: float) -> dict:
    """Wie gut eine Stimme passt: {"genre": bool, "tempo": bool, "male": bool, "range": (tief, hoch)}."""
    from vocal_synthesizer import KOMFORT, KOMFORT_SPIELRAUM, STIMMEN
    name = (singer or "").upper()
    (lo, hi), genres = KOMFORT.get(name, ((0, 999), ()))
    return {"genre": style in genres, "tempo": lo - KOMFORT_SPIELRAUM <= bpm <= hi + KOMFORT_SPIELRAUM,
            "male": male(name), "range": STIMMEN.get(name), "comfort": (lo, hi) if name in KOMFORT else None,
            "genres": tuple(genres)}


def weights(singers: list, style: str, bpm: float, favorite: str = "", recent: tuple = ()) -> dict:
    """{Stimme: Gewicht} der Stimmen, die für den Song in Frage kommen (Gewicht > 0)."""
    from styles import get_style
    high = get_style(style).vocal_center >= HIGH_CENTER
    out = {}
    for singer in singers:
        f = fit(singer, style, bpm)
        if f["male"] and high and not f["genre"]:
            continue
        w = (GENRE if f["genre"] else 1.0) * (1.0 if f["tempo"] else OFF_TEMPO)
        if singer.upper() == (favorite or "").upper():
            w *= FAVORITE
        for k, name in enumerate(recent[:len(RECENT)]):
            if singer.upper() == (name or "").upper():
                w *= RECENT[k]
        out[singer] = round(w, 4)
    return out


def recent_singers(output_dir: str, count: int = 4) -> tuple:
    """Die Stimmen der letzten Songs im Verlauf, der neueste zuerst."""
    import history
    target = history.folder(output_dir)
    try:
        files = sorted((f for f in os.listdir(target) if f.endswith(".json")), reverse=True)[:count]
    except OSError:
        return ()
    found = []
    for name in files:
        try:
            with open(os.path.join(target, name), encoding="utf-8") as f:
                found.append(str(json.load(f).get("singer") or ""))
        except (OSError, ValueError):
            continue
    return tuple(found)


def rotated(settings, seed: int, recent: Optional[tuple] = None):
    """Die Einstellungen mit der Stimme für diesen neuen Song (oder unverändert). recent: die Stimmen der letzten
    Songs; None = aus dem Verlauf."""
    if not ACTIVE or not settings.voice_rotation or settings.vocal_engine != "NEUTRINO" or settings.own_vocal \
            or settings.duet_singer or settings.group_vocals:
        return settings
    singers = installed(settings.neutrino_dir())
    if len(singers) < 2:
        return settings
    if recent is None:
        recent = recent_singers(settings.output_dir())
    options = weights(singers, settings.style, settings.bpm, settings.singer, recent)
    if not options:
        return settings
    names = sorted(options)
    chosen = random.Random(f"{seed}:stimme:{settings.style}").choices(names, [options[n] for n in names])[0]
    if chosen == settings.singer:
        log.info("Stimme je Song: %s (wie eingestellt; zur Wahl: %s)", chosen, _listed(options))
        return settings
    changes = {"singer": chosen}
    support = (settings.support_singer or "").strip()
    if support and (male(support) != male(chosen) or support.upper() == chosen.upper()):
        changes["support_singer"] = ""          # eine Frauenstimme färbt keine Männerstimme und umgekehrt
    log.info("Stimme je Song: %s statt %s (zur Wahl: %s)%s", chosen, settings.singer, _listed(options),
             ", ohne Support-Stimme" if "support_singer" in changes else "")
    return settings.with_updates(**changes)


def _listed(options: dict) -> str:
    return ", ".join(f"{n} {w:g}" for n, w in sorted(options.items(), key=lambda kv: -kv[1]))


COLOR_FIELDS = ("style_shift", "vibrato", "breathiness")


def colored(settings, seed: int):
    """Die Einstellungen mit der Stimmfarbe dieses Songs (StyleShift, Vibrato, Hauch), oder unverändert."""
    if not ACTIVE or not settings.voice_color or settings.vocal_engine not in ("NEUTRINO", "DiffSinger"):
        return settings
    base = dict(settings.voice_color_base or {})
    if base.get("seed") == seed:
        return settings                          # schon gefärbt (Song aus dem Verlauf, Remix)
    mid = {name: base.get(name, getattr(settings, name)) for name in COLOR_FIELDS}
    shifts, vibrato, breath = COLORS.get(settings.style, DEFAULT_COLOR)
    rng = random.Random(f"{seed}:stimmfarbe:{settings.style}")
    shift = rng.choice(shifts)
    v = rng.uniform(*vibrato)
    b = rng.uniform(*breath)
    changes = {"style_shift": int(max(-6, min(6, round(mid["style_shift"]) + shift))),
               "vibrato": round(max(0.0, min(2.0, mid["vibrato"] * v)), 3),
               "breathiness": round(max(0.0, min(0.2, mid["breathiness"] * b)), 4),
               "voice_color_base": {**mid, "seed": seed}}
    log.info("Stimmfarbe je Song: StyleShift %+d (%s), Vibrato ×%.2f, Hauch ×%.2f", shift,
             SHIFT_NAMES.get(shift, f"{shift:+d}"), v, b)
    return settings.with_updates(**changes)


def describe(settings) -> str:
    """Für den Steckbrief: Stimme und Stimmfarbe eines Songs."""
    bits = [f"Stimme {settings.singer}" + (" (Männerstimme, eine Oktave tiefer)" if male(settings.singer) else "")]
    base = settings.voice_color_base or {}
    if base:
        shift = settings.style_shift - round(base.get("style_shift", settings.style_shift))
        bits.append(f"Stimmfarbe {SHIFT_NAMES.get(shift, f'{shift:+d}')}, Vibrato {settings.vibrato:.2f}, "
                    f"Hauch {settings.breathiness:.3f}")
    return ", ".join(bits)
