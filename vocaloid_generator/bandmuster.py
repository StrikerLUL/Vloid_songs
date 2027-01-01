# bandmuster.py – Bass, Klavier, Gitarre und Bläser aus fertigen Band-Grooves (1.17.0, Schalter tight_band)
#
# Bis 1.16 hatte jedes Instrument sein eigenes Takt-Muster und wusste nichts von den anderen: das Klavier betonte die
# 1+, der Bass die 1e, die Gitarre etwas Drittes, und das Schlagzeug spielte die Phrase eines echten Schlagzeugers
# dazu. bandmuster.json enthält Grooves aus der Sammlung von MMA (Musical MIDI Accompaniment, GPL-2 oder später), in
# denen Musiker Bassdrum, Bass, Tasten und Gitarre füreinander geschrieben haben (gebaut von
# scripts/bandmuster_bauen.py). Zu dem Schlagzeug, das in einer Sektion wirklich spielt, sucht choose() den Groove,
# dessen Bassdrum und Snare am besten passen; alle Instrumente spielen dann ihre Stimme aus diesem einen Groove.
# Die Töne kommen weiter aus den Akkorden des Songs, die Griffe aus parts.py.
import functools
import json
import os
import random
from dataclasses import dataclass

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bandmuster.json")
STEPS = 32                       # die Grooves sind zwei Takte lang, in Sechzehnteln
# Stil → Familien für ruhige Teile und für Refrains; was fehlt, behält seine eigenen Muster
FAMILIES = {
    "J-Pop Energy": (("pop",), ("rock", "pop")), "Rock": (("rock", "pop"), ("rock",)),
    "Dark Vocaloid": (("rock", "metal"), ("metal", "rock")), "Wafuu-Rock": (("rock",), ("rock", "metal")),
    "Idol-Pop": (("pop", "funk"), ("disco", "pop")), "City Pop": (("funk",), ("funk", "disco")),
    "Ballade": (("slow",), ("slow",)), "Kawaii Chiptune": (("pop", "disco"), ("disco",)),
    "Future Bass": (("pop",), ()), "Lo-Fi": (("slow", "pop"), ("slow", "pop")),
    "Drum and Bass": ((), ()),           # kein Groove der Sammlung: Tasten sitzen auf den Akzenten der Bassdrum
    "Hyperpop": (("pop", "disco"), ("disco", "rock")),
}
# Im Drop von Future Bass geben die zerhackten Synth-Akkorde (parts.synth, fb_chords) den Rhythmus vor: alle spielen ihn
CHOPS = {"Future Bass": [[s, n, vel] for b in (0, 16) for s, n, vel in
                         ((b, 3, 110), (b + 3, 3, 95), (b + 6, 4, 100), (b + 10, 2, 105), (b + 12, 2, 85), (b + 14, 2, 95))]}
LOUD = ("Chorus", "Intro", "Outro", "Interlude", "Solo", "Drop")
KICKS, SNARES = (35, 36), (38, 39, 40)
JITTER = 0.12                    # so weit darf der Zufall die Wahl verschieben (Übereinstimmung: 0 bis 1)
FULL_GUITAR = 8                  # Anschläge in zwei Takten; weniger, und die Gitarre spielt die der Tasten mit
# Spielweisen, die aus dem Groove kommen können; Arpeggien, Riffs und Walking Bass bleiben, wie sie sind
BASS = ("sync", "root", "lazy")       # „driving“ und „octaves“ laufen in Achteln durch, volle_band bindet sie an den Kick
PIANO = ("eighths", "stabs", "chords", "jazz_ch")
GUITAR = ("strummed", "palm_mute", "power_chords", "cutting")


@dataclass(frozen=True)
class Score:
    """Der Groove einer Sektion: name und die Stimmen aus bandmuster.json, accents: die Schläge der Bassdrum, auf
    denen Bläser und lange Gitarren-Akkorde gemeinsam sitzen, als [[Sechzehntel, Länge]]."""
    name: str
    groove: dict
    accents: tuple


@functools.lru_cache(maxsize=1)
def library() -> dict:
    with open(FILE, encoding="utf-8") as f:
        return json.load(f)["grooves"]


def pattern_of(drums: list, sec, pitches: tuple) -> dict:
    """{Sechzehntel in zwei Takten: wie oft dort geschlagen wird, 0 bis 1}."""
    rounds = max(1.0, sec.beats / 8)
    found = {}
    for e in drums:
        if e.pitch in pitches and sec.start - 0.1 <= e.start < sec.end - 0.1 and e.vel >= 45:
            step = round((e.start - sec.start) * 4) % STEPS
            found[step] = found.get(step, 0) + 1
    return {step: min(1.0, n / rounds) for step, n in found.items()}


def _match(played: dict, written: list) -> float:
    """Übereinstimmung von 0 bis 1 (F-Maß, häufige Schläge zählen mehr)."""
    if not played or not written:
        return 0.0
    both = sum(played.get(step, 0.0) for step in written)
    return 2 * both / (sum(played.values()) + len(written))


def accents(kicks: dict) -> tuple:
    """Die Eins und höchstens zwei weitere Schläge der Bassdrum je Takt, mit der Länge bis zum nächsten."""
    steps = []
    for bar in (0, 16):
        more = sorted((s for s in range(bar + 5, bar + 16) if kicks.get(s, 0) >= 0.5 and s % 16 != 12),
                      key=lambda s: (s % 16 not in (8, 10, 6), s))
        chosen = []
        for s in more:
            if len(chosen) < 2 and all(abs(s - c) >= 2 for c in chosen):
                chosen.append(s)
        steps += [bar] + sorted(chosen)
    ends = steps[1:] + [STEPS]
    return tuple((s, end - s) for s, end in zip(steps, ends, strict=True))


def choose(sec, drums: list, style: str, label: str):
    """Der passende Groove zu diesem Schlagzeug, oder None (Stil ohne Familie, Sektion ohne Schlagzeug)."""
    families = FAMILIES.get(style)
    kicks = pattern_of(drums, sec, KICKS)
    if not families or not kicks:
        return None
    wanted = families[sec.kind in LOUD]
    snares = pattern_of(drums, sec, SNARES)
    rng = random.Random(f"{label}:band:{sec.kind}")

    def points(item):
        name, g = item
        return (0.6 * _match(kicks, g["kick"]) + 0.4 * _match(snares, g["snare"]) - 0.5 * abs(g["energy"] - sec.energy)
                - 0.1 * wanted.index(g["family"]) + rng.uniform(0, JITTER))
    if not wanted:
        chops = CHOPS.get(style, []) if sec.kind in LOUD else []
        return Score("Akzente", {"keys": chops, "guitar": chops, "bass": [[s, n, 0, vel] for s, n, vel in chops]},
                     accents(kicks))
    found = [(name, g) for name, g in library().items() if g["family"] in wanted]
    name, groove = max([(points(item), item) for item in found], key=lambda x: x[0])[1]
    return Score(name, groove, accents(kicks))


def suits(phrase: dict, style: str) -> float:
    """Wie gut die Phrase eines echten Schlagzeugers (grooves.py) zu einem Band-Groove des Stils passt, 0 bis 1."""
    families = {f for group in FAMILIES.get(style, ()) for f in group}
    bars = phrase["bars"]
    counts = ({}, {})
    for number, bar in enumerate(bars):
        for pos, pitch, vel in bar:
            for found, pitches in zip(counts, (KICKS, SNARES), strict=True):
                if pitch in pitches and vel >= 45:
                    step = (number % 2) * 16 + round(pos * 4) % 16
                    found[step] = min(1.0, found.get(step, 0) + 2 / max(2, len(bars)))
    return max((0.6 * _match(counts[0], g["kick"]) + 0.4 * _match(counts[1], g["snare"])
                for g in library().values() if g["family"] in families), default=0.0)


def _hits(sec, pattern):
    """(Schlag, Zeile) für jede Zeile des Musters, zwei Takte lang wiederholt."""
    at = sec.start
    while at < sec.end - 1e-6:
        for row in pattern:
            t = at + row[0] / 4
            if t < sec.end - 1e-6:
                yield t, row
        at += STEPS / 4


def _loud(vel: int) -> float:
    return 0.55 + 0.45 * min(1.0, vel / 110)


def bass(pattern: str, sec, score: Score, ctx: dict) -> list:
    from parts import Ev, _bass_pitch, _chord_for, _vel
    out, prev = [], ctx.get("bass")
    rows = score.groove["bass"] or [[s, length, 0, 100] for s, length in score.accents]
    for t, (_, length, degree, vel) in _hits(sec, rows):
        chord = _chord_for(sec, t)
        root = _bass_pitch(chord.bass_pc, prev)
        prev = root
        pitch = root
        if degree == 7 and chord.bass_pc == chord.root:
            fifth = _bass_pitch(chord.fifth_pc, root)
            pitch = fifth
        out.append(Ev(t, max(0.2, length / 4 * 0.95), pitch, _vel(sec, 0.9 * _loud(vel))))
    ctx["bass"] = prev
    return out


def piano(pattern: str, sec, score: Score, ctx: dict) -> list:
    from parts import Ev, _bass_pitch, _chord_for, _vel, _voicing
    out = []
    rows = score.groove["keys"] or [[s, length, 90] for s, length in score.accents]
    for t, (_, length, vel) in _hits(sec, rows):
        chord = _chord_for(sec, t)
        v = _voicing(ctx, "piano", chord, 57, 74, 4 if pattern == "jazz_ch" else 3, ext=pattern in ("jazz_ch", "chords"))
        long = length / 4 * (0.95 if length >= 3 else 0.8)
        out += [Ev(t, long, p, _vel(sec, 0.78 * _loud(vel))) for p in v]
    if sec.energy >= 0.6:                # linke Hand: nur der Grundton, den Rhythmus unten spielt der Bass
        out += [Ev(s.start, s.dur * 0.95, _bass_pitch(s.chord.bass_pc, None, 43, 54), _vel(sec, 0.6)) for s in sec.chords]
    return out


def guitar_rows(score: Score) -> list:
    rows = score.groove["guitar"]
    if len(rows) >= FULL_GUITAR:
        return rows
    merged = {s: [s, 2, vel] for s, _, vel in score.groove["keys"]}
    merged.update({s: [s, 2, vel] for s, _, vel in rows})
    return [merged[s] for s in sorted(merged)]


def guitar(pattern: str, sec, score: Score, plan, ctx: dict) -> list:
    from parts import Ev, _chord_for, _guitar_shape, _vel, _voicing
    out, gap = [], 0.007 / plan.seconds_per_beat
    rows = [[s, length, 105] for s, length in score.accents] if pattern == "power_chords" else guitar_rows(score)
    for t, (step, length, vel) in _hits(sec, rows):
        chord = _chord_for(sec, t)
        beat = step % 4 == 0
        if pattern == "power_chords":
            notes, long, accent = _guitar_shape(chord)[:3], length / 4 * 0.95, 0.85
        elif pattern == "palm_mute":
            notes, long, accent = _guitar_shape(chord)[:3 if sec.energy >= 0.7 else 2], min(0.28, length / 4), 0.78
        elif pattern == "cutting":
            notes, long, accent = _voicing(ctx, "guitar", chord, 62, 77, 3, ext=False), 0.14, 0.7
        else:
            shape = _guitar_shape(chord)
            notes, long, accent = shape if beat else list(reversed(shape[2:])), length / 4 * 0.9, 0.72
        accent *= _loud(vel) * (1.0 if beat or pattern == "power_chords" else 0.82)
        out += [Ev(t + k * gap, long, p, _vel(sec, accent)) for k, p in enumerate(notes)]
    return out


def brass(sec, score: Score, ctx: dict) -> list:
    """Bläser-Einwürfe auf den gemeinsamen Akzenten, nur in jedem zweiten Takt; dazwischen ist Platz."""
    from parts import Ev, _chord_for, _vel, _voicing
    out = []
    for t, (step, length) in _hits(sec, score.accents):
        if step >= 16 or step == 0:
            v = _voicing(ctx, "brass", _chord_for(sec, t), 58, 79, 3, ext=False)
            out += [Ev(t, min(0.9, length / 4 * 0.8), p, _vel(sec, 0.74)) for p in v]
    return out


def plays(inst: str, pattern: str) -> bool:
    return pattern in {"bass": BASS, "piano": PIANO, "guitar": GUITAR, "brass": ("stabs",)}.get(inst, ())


def play(inst: str, pattern: str, sec, score: Score, plan, ctx: dict) -> list:
    if inst == "bass":
        return bass(pattern, sec, score, ctx)
    if inst == "piano":
        return piano(pattern, sec, score, ctx)
    if inst == "guitar":
        return guitar(pattern, sec, score, plan, ctx)
    return brass(sec, score, ctx)
