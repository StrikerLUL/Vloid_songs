"""Misst, wie verschieden Songs klingen: Melodie, Rhythmus, Instrumente, Spielweisen und Stimme (1.12.0).

    uv run python scripts/vielfalt.py --seeds 6 --output vielfalt.json

Für jeden Stil entstehen Songs mit mehreren Seeds (nur die Noten, ohne Gesang und Audio, ein paar Sekunden pro
Song). Verglichen werden je zwei Songs:
- Melodie: Tonschritte des ersten Refrains (Editierabstand 0 = gleich, 1 = ganz anders), Schrittarten (Unterschied
  der Anteile von Tonwiederholung, Schritt, Terz, Quarte/Quinte und größeren Sprüngen, 0 bis 1), Kontur (Halbtöne
  Abstand der Linie), Kontur-Gleichlauf (Korrelation der Linien: 1 = dieselbe Form; hier ist kleiner vielfältiger),
  Lage (Halbtöne Unterschied der mittleren Tonhöhe) und Rhythmus (Anteil verschiedener Einsätze im Takt).
- Instrumente: Anteil der spielenden Instrumente mit anderem Klang (General-MIDI-Programm oder Synth-Stimme).
- Spielweisen und Grooves von Strophe und Refrain.
Dazu die Stimme: welche Stimme jeder Stil mit den gegebenen Einstellungen bekommt (--einstellungen).
Die Zahlen sagen, ob sich etwas unterscheidet, nicht ob es gut klingt; das entscheidet das Hören.
"""
import argparse
import itertools
import json
import os
import statistics
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("VLOID_DATEN", tempfile.mkdtemp(prefix="vloid-vielfalt-"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vocaloid_generator"))

import logging  # noqa: E402

logging.disable(logging.WARNING)

import orchestrator  # noqa: E402
import pipeline  # noqa: E402
from settings import SongSettings  # noqa: E402

STYLES = {"J-Pop Energy": 160, "Dark Vocaloid": 150, "Kawaii Chiptune": 170, "Rock": 150, "Ballade": 76,
          "City Pop": 112, "Future Bass": 145, "Drum and Bass": 174, "Lo-Fi": 82, "Idol-Pop": 166,
          "Wafuu-Rock": 150, "Electro-Swing": 124, "Hyperpop": 165}
SOUNDED = ("piano", "bass", "guitar", "strings", "synth", "brass", "bells", "choir", "counter", "melody")
SECTIONS = ("Verse", "PreChorus", "Chorus", "Bridge")
STEPS = 4          # Sechzehntel pro Schlag


def _notes(data: list) -> list:
    """[(Einsatz in Schlägen, Tonhöhe, Länge)] aus melody_data [(Tonhöhe oder None, Länge)]."""
    out, at = [], 0.0
    for pitch, dur in data:
        if pitch is not None:
            out.append((at, pitch, dur))
        at += dur
    return out


def _section(tracks: dict, kind: str) -> tuple:
    plan = tracks["plan"]
    sec = next((s for s in plan.sections if s.kind == kind and s.has_vocals), None)
    if sec is None:
        return [], None
    notes = [n for n in _notes(tracks["melody_data"]) if sec.start <= n[0] < sec.end]
    return notes, sec


def song(style: str, bpm: int, seed: int, base: dict, out: str) -> dict:
    """Merkmale eines Songs."""
    captured = {}
    original = orchestrator._styled_band

    def styled(*args, **kwargs):
        band, character = original(*args, **kwargs)
        captured["band"] = band
        return band, character
    settings = SongSettings(**{**base, "style": style, "bpm": bpm, "seed": seed, "output_ordner": out})
    with patch.object(orchestrator, "_styled_band", styled):
        tracks, _ = pipeline.compose(settings)
    band = captured["band"]
    active = [inst for inst in SOUNDED if tracks.get(inst)]
    voices = tracks.get("voices") or band.voices
    sounds = {}
    for inst in active:
        layers = voices.get(inst) or {}
        sounds[inst] = f"{band.program(inst)}" + (f"/{layers['']}" if layers.get("") else "")
        for layer, voice in sorted(layers.items()):
            if layer:
                sounds[f"{inst}:{layer}"] = voice
    if tracks.get("drums"):
        sounds["drums"] = band.drum_machine or f"kit {band.drum_kit}"
    parts = {f"{sec}:{inst}": band.parts.get(sec, {}).get(inst) or "-" for sec in SECTIONS for inst in SOUNDED + ("perc",)}
    grooves = {sec: band.grooves.get(sec) or "-" for sec in SECTIONS}
    melody = {}
    for kind in ("Verse", "Chorus"):
        notes, sec = _section(tracks, kind)
        if not notes:
            continue
        pitches = [p for _, p, _ in notes]
        melody[kind] = {
            "intervals": [max(-12, min(12, b - a)) for a, b in zip(pitches, pitches[1:])][:40],
            "contour": _contour(notes, sec),
            "rhythm": _rhythm(notes, sec),
            "mean_offset": statistics.fmean(pitches) - (60 + sec.tonic),
            "range": max(pitches) - min(pitches),
            "density": len(notes) / max(sec.beats, 1),
        }
    return {"style": style, "seed": seed, "sounds": sounds, "parts": parts, "grooves": grooves, "melody": melody,
            "character": tracks["character"].describe() if tracks.get("character") else ""}


def _contour(notes: list, sec) -> list:
    """Die Linie an 32 Punkten, als Abstand zur mittleren Tonhöhe der Sektion."""
    mean = statistics.fmean(p for _, p, _ in notes)
    points = []
    for k in range(32):
        beat = sec.start + sec.beats * k / 32
        current = [p for at, p, _ in notes if at <= beat]
        points.append((current[-1] if current else notes[0][1]) - mean)
    return points


def _rhythm(notes: list, sec) -> list:
    """Einsätze (Sechzehntel im Takt) je Takt, für die ersten acht Takte."""
    bars = []
    for b in range(min(8, sec.bars)):
        lo = sec.start + b * sec.bar_beats
        bars.append(sorted({round((at - lo) * STEPS) for at, _, _ in notes if lo <= at < lo + sec.bar_beats}))
    return bars


def _edit(a: list, b: list) -> float:
    if not a and not b:
        return 0.0
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return row[-1] / max(len(a), len(b))


def _classes(intervals: list) -> list:
    """Anteile der Schrittarten: gleich, Schritt, Terz, Quarte/Quinte, größer, je auf- und abwärts."""
    bins = [0] * 9
    for x in intervals:
        size = abs(x)
        k = 0 if size == 0 else 1 if size <= 2 else 2 if size <= 4 else 3 if size <= 7 else 4
        bins[k if x >= 0 else k + 4] += 1
    n = sum(bins) or 1
    return [b / n for b in bins]


def _correlation(a: list, b: list) -> float:
    """Gleichlauf zweier Konturen (Pearson): 1 = dieselbe Form, 0 = nichts gemeinsam."""
    ma, mb = statistics.fmean(a), statistics.fmean(b)
    va, vb = sum((x - ma) ** 2 for x in a), sum((y - mb) ** 2 for y in b)
    if not va or not vb:
        return 0.0
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (va * vb) ** 0.5


def _jaccard(a: set, b: set) -> float:
    return 1.0 - len(a & b) / len(a | b) if a | b else 0.0


def distance(x: dict, y: dict) -> dict:
    """Abstände zweier Songs, jeweils 0 = gleich."""
    out = {}
    for kind in ("Chorus", "Verse"):
        mx, my = x["melody"].get(kind), y["melody"].get(kind)
        if not mx or not my:
            continue
        out[f"{kind}_schritte"] = _edit(mx["intervals"], my["intervals"])
        out[f"{kind}_schrittarten"] = sum(abs(a - b) for a, b in zip(_classes(mx["intervals"]),
                                                                     _classes(my["intervals"]))) / 2
        out[f"{kind}_kontur"] = statistics.fmean(abs(a - b) for a, b in zip(mx["contour"], my["contour"]))
        out[f"{kind}_kontur_gleichlauf"] = _correlation(mx["contour"], my["contour"])
        out[f"{kind}_lage"] = abs(mx["mean_offset"] - my["mean_offset"])
        bars = list(zip(mx["rhythm"], my["rhythm"]))
        out[f"{kind}_rhythmus"] = statistics.fmean(_jaccard(set(a), set(b)) for a, b in bars) if bars else 0.0
    keys = set(x["sounds"]) | set(y["sounds"])
    out["instrumente"] = sum(x["sounds"].get(k) != y["sounds"].get(k) for k in keys) / max(len(keys), 1)
    out["spielweisen"] = sum(x["parts"][k] != y["parts"][k] for k in x["parts"]) / max(
        sum(x["parts"][k] != "-" or y["parts"][k] != "-" for k in x["parts"]), 1)
    out["grooves"] = sum(x["grooves"][k] != y["grooves"][k] for k in x["grooves"]) / len(x["grooves"])
    return out


def _mean(rows: list) -> dict:
    keys = sorted({k for r in rows for k in r})
    return {k: round(statistics.fmean(r[k] for r in rows if k in r), 3) for k in keys}


def voices(path: str, installed: list, songs: int, overrides: dict = None) -> dict:
    """{Stil: [Stimme je neuem Song]} mit diesen Einstellungen: erst die Lieblingsstimme beim Wechsel des Stils
    (casting.favorite), dann, wenn eingeschaltet, Stimme je Song (stimmenwahl.rotated) für songs neue Songs
    nacheinander, jeder kennt die Stimmen der Songs davor."""
    import casting
    import stimmenwahl
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    base = SongSettings(**{**data, **(overrides or {}), "seed": None})
    out = {}
    with patch("os.path.isdir", return_value=True), patch.object(stimmenwahl, "installed", lambda _: list(installed)):
        for style in STYLES:
            chosen = casting.favorite(base.with_updates(style=style, bpm=STYLES[style]))
            recent, sung = [], []
            for k in range(songs):
                singer = stimmenwahl.rotated(chosen, 5000 + k * 104729, tuple(reversed(recent))).singer
                sung.append(singer)
                recent.append(singer)
            out[style] = sung
    return out


def report(rows: list, singers: dict) -> dict:
    by_style = {}
    for r in rows:
        by_style.setdefault(r["style"], []).append(r)
    within = {style: _mean([distance(a, b) for a, b in itertools.combinations(group, 2)])
              for style, group in by_style.items()}
    seeds = sorted({r["seed"] for r in rows})
    same_seed = _mean([distance(a, b) for s in seeds
                       for a, b in itertools.combinations([r for r in rows if r["seed"] == s], 2)])
    sets = {style: len({json.dumps(r["sounds"], sort_keys=True) for r in group}) for style, group in by_style.items()}
    rhythms = {style: len({json.dumps(r["melody"].get("Chorus", {}).get("rhythm")) for r in group})
               for style, group in by_style.items()}
    return {"songs": len(rows), "seeds": seeds,
            "innerhalb_stil": within,
            "innerhalb_stil_schnitt": _mean(list(within.values())),
            "gleicher_seed_andere_stile": same_seed,
            "verschiedene_klangsets_je_stil": sets,
            "verschiedene_refrain_rhythmen_je_stil": rhythms,
            "stimmen": singers,
            "verschiedene_stimmen": len({v for sung in singers.values() for v in sung}) if singers else None,
            "stimmenwechsel_je_stil": {style: len(set(sung)) for style, sung in singers.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seeds", type=int, default=6)
    parser.add_argument("--styles", nargs="*", default=list(STYLES))
    parser.add_argument("--einstellungen", help="Einstellungen.json, deren Stimmenwahl gemessen wird")
    parser.add_argument("--stimmen", nargs="*", default=["MERROW", "NAKUMO", "REINA", "RUNO", "SOMA"],
                        help="installierte NEUTRINO-Stimmen für die Messung der Stimmenwahl")
    parser.add_argument("--setze", nargs="*", default=[], help="Schalter für den Lauf, z. B. song_variety=false")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    base = {}
    for item in args.setze:
        name, _, value = item.partition("=")
        base[name] = {"true": True, "false": False}.get(value.lower(), value)
    out = tempfile.mkdtemp(prefix="vloid-vielfalt-songs-")
    rows = [song(style, STYLES[style], 1000 + k * 7919, base, out) for style in args.styles
            for k in range(args.seeds)]
    singers = voices(args.einstellungen, args.stimmen, args.seeds, base) if args.einstellungen else {}
    result = report(rows, singers)
    text = json.dumps({**result, "rows": rows} if args.output else result, ensure_ascii=False, indent=1)
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
