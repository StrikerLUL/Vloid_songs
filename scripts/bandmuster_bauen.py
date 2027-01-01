"""Baut vocaloid_generator/bandmuster.json: was Bassdrum, Snare, Bass, Tasten und Gitarre in fertigen Band-Grooves
zusammen spielen. Quelle ist die Groove-Sammlung von MMA (Musical MIDI Accompaniment, Bob van der Poel und
Mitwirkende, GPL-2 oder später). MMA selbst braucht nur, wer die Datei neu baut:

    python scripts/bandmuster_bauen.py /usr/share/mma     (Ordner mit MMA/, lib/ und includes/, dort mma.py)

Genommen werden nur Grooves, die für MMA selbst geschrieben wurden, keine umgewandelten Keyboard-Begleitungen.
"""
import json
import os
import subprocess
import sys
import tempfile

import pretty_midi

# Groove → (Name in der App, Familie, Energie von 0 bis 1). Familien: siehe bandmuster.FAMILIES
GROOVES = {
    "8beat1A": ("pop", 0.5), "8beat1B": ("pop", 0.85), "8beat2A": ("pop", 0.45), "8beat2B": ("pop", 0.8),
    "BasicRock": ("pop", 0.6), "BubbleRock": ("pop", 0.5), "8Beat": ("pop", 0.55), "Strut": ("pop", 0.4),
    "rock1A": ("rock", 0.6), "rock1B": ("rock", 0.95), "highfiveA": ("rock", 0.6), "highfiveB": ("rock", 0.9),
    "metal1A": ("metal", 0.7), "metal1B": ("metal", 1.0), "metal2A": ("metal", 0.7), "metal2B": ("metal", 0.95),
    "16beat1A": ("funk", 0.5), "16beat1B": ("funk", 0.85), "16beat2A": ("funk", 0.5), "16beat2B": ("funk", 0.85),
    "BoneyM": ("disco", 0.8), "Trance": ("disco", 0.9), "60sRock": ("disco", 0.7),
    "slowrockA": ("slow", 0.6), "slowrockB": ("slow", 0.9), "PopBallad": ("slow", 0.5),
    "GuitarBallad1": ("slow", 0.4),
}
BARS = 2
KICKS, SNARES = (35, 36), (37, 38, 39, 40)


def play(home: str, groove: str) -> pretty_midi.PrettyMIDI:
    with tempfile.TemporaryDirectory() as folder:
        song, midi = os.path.join(folder, "g.mma"), os.path.join(folder, "g.mid")
        with open(song, "w", encoding="ascii") as f:
            f.write(f"RndSeed 7\nTempo 60\nGroove {groove}\n" + "".join(f"{b + 1} C\n" for b in range(4)))
        subprocess.run([sys.executable, os.path.join(home, "mma.py"), song, "-f", midi], check=True, cwd=home,
                       stdout=subprocess.DEVNULL)
        return pretty_midi.PrettyMIDI(midi)


def hits(notes: list) -> dict:
    """{Sechzehntel: Töne, die dort zusammen anschlagen}, in den ersten BARS Takten."""
    out = {}
    for n in notes:
        step = round(n.start * 4)
        if step < BARS * 16:
            out.setdefault(step, []).append(n)
    return dict(sorted(out.items()))


def rhythm(notes: list) -> list:
    """[[Sechzehntel, Länge in Sechzehnteln, Anschlag]]: nie länger als bis zum nächsten Anschlag."""
    found = hits(notes)
    steps = list(found) + [BARS * 16]
    return [[s, round(min(max(n.end - n.start for n in ns) * 4, steps[i + 1] - s), 2), max(n.velocity for n in ns)]
            for i, (s, ns) in enumerate(found.items())]


def extract(midi: pretty_midi.PrettyMIDI) -> dict:
    out = {"kick": [], "snare": [], "bass": [], "keys": [], "guitar": [], "drive": False}
    for inst in midi.instruments:
        if inst.is_drum:
            out["kick"] += hits([n for n in inst.notes if n.pitch in KICKS])
            out["snare"] += hits([n for n in inst.notes if n.pitch in SNARES])
        elif 32 <= inst.program <= 39:
            out["bass"] += [[s, length, (min(n.pitch for n in hits(inst.notes)[s]) - 36) % 12, vel]
                            for s, length, vel in rhythm(inst.notes)]
        elif 24 <= inst.program <= 31:
            found = rhythm(inst.notes)
            if len(found) > len(out["guitar"]):
                out["guitar"], out["drive"] = found, inst.program in (29, 30)
        elif inst.program < 24 or 88 <= inst.program <= 103:
            found = rhythm(inst.notes)
            if len(found) > len(out["keys"]):
                out["keys"] = found
    out["bass"].sort()
    return {**out, "kick": sorted(set(out["kick"])), "snare": sorted(set(out["snare"]))}


def main(home: str) -> None:
    grooves = {}
    for name, (family, energy) in GROOVES.items():
        grooves[name] = {"family": family, "energy": energy, **extract(play(home, name))}
        print(name, {k: len(v) for k, v in grooves[name].items() if isinstance(v, list)})
    target = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vocaloid_generator",
                          "bandmuster.json")
    source = "Musical MIDI Accompaniment (MMA) 21.09, Bob van der Poel, Peter Falk und Mitwirkende, GPL-2 oder später"
    with open(target, "w", encoding="utf-8") as f:
        f.write('{"quelle": ' + json.dumps(source, ensure_ascii=False) + ',\n"grooves": {\n')
        f.write(",\n".join(f"{json.dumps(name)}: {json.dumps(g)}" for name, g in grooves.items()))
        f.write("\n}}\n")


if __name__ == "__main__":
    main(sys.argv[1])
