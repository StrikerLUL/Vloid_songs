# hook_melodie.py – Melodien aus einem Motiv (1.17.0, Schalter hook_melody)
#
# Bis 1.16 sucht die Melodie Ton für Ton (musicality.phrase_path): jeder Ton passt zum Akkord und zum Ton davor, aber
# über den Takt hinaus entsteht kein Gedanke. Viele Refrains pendelten deshalb zwischen zwei, drei Tönen. Jetzt steht
# das Motiv zuerst: eine Figur aus Tonleiterstufen über einen Takt (Sprung hinauf und zurück, Treppe, Bogen ...). Die
# Phrase setzt sie nach einem Bauplan zusammen, zum Beispiel Motiv, Motiv verschoben, Antwort, Schluss, und sucht für
# jeden Takt die Höhe, auf der die Figur zum Akkord passt. Gleicher Rhythmus ergibt so dieselbe Figur, eine Stufe höher
# oder tiefer: die Sequenz, an der man einen Refrain wiedererkennt.
from bisect import bisect_left
from types import SimpleNamespace

from theory import scale_pcs

KINDS = ("Chorus", "Verse", "PreChorus")
# Figuren: (Schlag im Takt, Tonleiterstufen über dem Anfang). Zwischen den Punkten wird gerade verbunden.
SHAPES = {
    "Bogen": ((0, 0), (1, 1), (2, 2), (3, 1), (4, 0)),
    "Sprung und zurück": ((0, 0), (0.5, 4), (1.5, 3), (2.5, 2), (3.5, 1)),
    "Anlauf": ((0, 0), (1.25, 0), (2, 3), (3, 2), (3.5, 1)),
    "Abstieg": ((0, 4), (1, 3), (2, 1), (3, 0), (4, 0)),
    "Aufstieg": ((0, 0), (1, 1), (2, 2), (3, 4), (4, 4)),
    "Umspielen": ((0, 0), (0.5, 1), (1, 0), (2, 2), (3, 1), (4, 0)),
    "Pendel": ((0, 2), (0.5, 0), (1, 2), (2, 3), (3, 2), (3.5, 0)),
    "Treppe": ((0, 2), (0.5, 3), (1, 1), (1.5, 2), (2, 0), (3, 1), (4, 0)),
    "Senke": ((0, 0), (1, -2), (2, -1), (3, 1), (4, 2)),
    "Weiter Sprung": ((0, 0), (1, 5), (2, 4), (3, 2), (4, 2)),
    "Ruf": ((0, 0), (0.5, 0), (1, 2), (2, 4), (3, 2), (4, 2)),
    "Halt oben": ((0, 2), (1, 2), (1.5, 1), (2, 3), (4, 3)),
}
ENDS = {
    "heim": ((0, 2), (1, 1), (2, 0), (4, 0)),
    "Frage": ((0, 0), (1, 1), (2, 2), (4, 2)),
    "hinauf": ((0, -1), (0.5, 0), (1, 2), (4, 2)),
    "Wende": ((0, 1), (1, 0), (1.5, -1), (2, 0), (4, 0)),
}
WEIGHTS = {
    "Chorus": {"Sprung und zurück": 3, "Weiter Sprung": 2, "Ruf": 3, "Anlauf": 2, "Pendel": 2, "Halt oben": 2,
               "Bogen": 2, "Treppe": 2, "Abstieg": 2, "Aufstieg": 1},
    "Verse": {"Umspielen": 3, "Senke": 2, "Treppe": 3, "Bogen": 3, "Anlauf": 2, "Pendel": 1, "Abstieg": 1},
    "PreChorus": {"Aufstieg": 4, "Anlauf": 3, "Ruf": 2, "Umspielen": 2, "Senke": 2},
}
# Baupläne je Phrasenlänge: x und y sind die zwei Motive, z ist der Schlusstakt
PLANS = {2: ("xz",), 3: ("xxz",), 4: ("xxyz", "xyxz", "xxxz")}
REACH = {"Chorus": 1.0, "PreChorus": 0.85, "Verse": 0.7}     # so weit holt die Figur aus
SNAP_COST = 1.0              # je betontem Ton, der die Figur für den Akkord verlässt
FOREIGN_COST = 1.5           # leiterfremder Ton, auch wenn er zum Akkord gehört
SAME_SPOT_COST = 1.2         # dieselbe Figur auf derselben Höhe über einem anderen Akkord klingt stehengeblieben
SEQUENCE_BONUS = 0.8         # Figur ein oder zwei Stufen verschoben
ACCENT_COST = 0.35
FLAT_COST = 1.2              # zwei gleiche Töne, wo die Figur sich bewegen soll
REGISTER_COST = 0.3
NOISE = 1.0
BEAM = 8


def wanted(writer) -> bool:
    return "hook_melody" in writer.extras and writer.kind in KINDS


def offset(points: tuple, beat: float) -> float:
    for (a, x), (b, y) in zip(points, points[1:]):
        if beat <= b:
            return x + (y - x) * max(beat - a, 0) / (b - a)
    return points[-1][1]


def figure(writer, role: str, letter: str) -> tuple:
    """Die Figur eines Buchstabens im Bauplan; je Fassung einmal gewürfelt, damit sie in der Sektion wiederkehrt.
    Motive gelten je Phrasenfamilie (H und H2 singen dasselbe), der Schluss je Rolle."""
    family = role if letter == "z" else role.rstrip("2")
    key = ("hook", family, letter)
    if key not in writer.gestures:
        if letter == "z":
            names = ["heim", "Wende"] if role in ("H2", "A2", "P2", "END", "C") else ["Frage", "hinauf", "heim"]
            writer.gestures[key] = ENDS[writer.rng.choice(names)]
        else:
            other = writer.gestures.get(("hook", family, "x" if letter == "y" else "y"))
            weights = {n: w for n, w in WEIGHTS[writer.kind].items() if SHAPES[n] is not other}
            writer.gestures[key] = SHAPES[writer.rng.choices(list(weights), list(weights.values()))[0]]
    return writer.gestures[key]


def rhythm_variant(writer, role: str, bar: int, bars: int) -> int:
    """Takte mit demselben Motiv teilen sich auch den Rhythmus (0 = erstes, 1 = zweites Motiv)."""
    return int(_plan(writer, role, bars)[bar] == "y")


def _plan(writer, role: str, bars: int) -> str:
    key = ("hook-plan", role.rstrip("2"), bars)
    if key not in writer.gestures:
        options = PLANS.get(bars)
        writer.gestures[key] = writer.rng.choice(options) if options else "x" * (bars - 1) + "z"
    return writer.gestures[key]


def _fit(pitch: int, pcs, lo: int, hi: int, diatonic: set):
    """Der nächste Ton mit einem der pcs, leitereigene zuerst; None, wenn keiner nah genug liegt."""
    near = [p for p in range(max(lo, pitch - 3), min(hi, pitch + 3) + 1) if p % 12 in pcs]
    return min(near, key=lambda p: (abs(p - pitch) + (0 if p % 12 in diatonic else 1.5), p), default=None)


def phrase(writer, slots: list, phrase_start: float, role: str, previous, words=None) -> list:
    """Tonhöhen der Phrase oder [], wenn keine Lage passt (dann sucht phrase_path wie bisher)."""
    from melody_writer import STEPS_PER_BEAT, _local_scale, accent_moves
    from musicality import _crossing_cost, slices, tone_cost
    size = writer.bar_steps
    bars = {}
    for i, s in enumerate(slots):
        bars.setdefault(max(int(s.step // size), 0), []).append(i)
    count = max(bars) + 1
    letters = _plan(writer, role, count)
    diatonic = set(scale_pcs(writer.sec.tonic, writer.sec.mode))
    scale = [p for p in range(writer.lo - 14, writer.hi + 15) if p % 12 in diatonic]
    accents = accent_moves(words or []) + [0] * len(slots)
    chords = [writer._chord_at_step(phrase_start, s.step) for s in slots]
    locals_ = [_local_scale(writer.sec.tonic, writer.sec.mode, c) for c in chords]
    ending = writer._ending_pcs(role, chords[-1])
    contour, total = writer.contour(role), max(float(slots[-1].step + slots[-1].dur), 1.0)
    reach = REACH[writer.kind]
    first = bisect_left(scale, writer.lo)
    homes = range(first, bisect_left(scale, writer.hi) + 1)
    remembered = writer.gestures.setdefault(("hook-home", role.rstrip("2")), {})
    beams = [(0.0, [], previous, None, None)]       # Kosten, Töne, letzter Ton, Figur davor, Stufe davor
    for b in sorted(bars):
        idx = bars[b]
        shape = figure(writer, role, letters[b])
        steps = [round(offset(shape, float(slots[i].step - b * size) / STEPS_PER_BEAT) * reach) for i in idx]
        target = writer.center + contour(min(1.0, (b + 0.5) * size / total)) * \
            (writer.char.contour if writer.char else 1.0)
        options = []
        for home in homes:
            pitches, cost = [], 0.0
            for i, step in zip(idx, steps):
                slot, chord = slots[i], chords[i]
                at = home + step
                if not 0 <= at < len(scale):
                    break
                pitch = scale[at]
                if slot.last:
                    fitted = _fit(pitch, ending, writer.lo, writer.hi, diatonic)
                elif slot.strong:
                    fitted = _fit(pitch, chord.pcs, writer.lo, writer.hi, diatonic)
                else:
                    fitted = _fit(pitch, locals_[i], writer.lo, writer.hi, diatonic)
                if fitted is None:
                    break
                cost += SNAP_COST * min(abs(fitted - pitch), 2) * 0.6
                cost += FOREIGN_COST * (fitted % 12 not in diatonic)
                cost += tone_cost(fitted, writer.sec, chord) * min(float(slot.dur) / 4, 1.5)
                if writer.avoid and (fitted - writer.sec.tonic) % 12 in writer.avoid:
                    cost += 0.6
                if slot.dur >= 2:                    # der Akkord wechselt unter dem Ton: dann passt er zu beiden
                    probe = SimpleNamespace(start=phrase_start + float(slot.step) / STEPS_PER_BEAT,
                                            dur=float(slot.dur) / STEPS_PER_BEAT, pushed=False)
                    cost += _crossing_cost(fitted, list(slices(writer.plan, probe)))
                if pitches:
                    move = fitted - pitches[-1]
                    if move == 0 and step != steps[len(pitches) - 1]:      # der Akkord hat die Figur plattgedrückt
                        cost += FLAT_COST
                    if accents[i] and move * accents[i] < 0:
                        cost += ACCENT_COST
                    cost += 0.15 * writer.costs[min(abs(move), len(writer.costs) - 1)]
                pitches.append(fitted)
            else:
                cost += REGISTER_COST * abs(sum(pitches) / len(pitches) - target)
                if b in remembered:                  # die Antwort singt das Motiv auf derselben Höhe
                    cost += 0.5 * abs(home - remembered[b])
                options.append((cost + writer.rng.random() * NOISE, home, pitches))
        expanded = []
        for cost, path, prev, shape_before, home_before in beams:
            for own, home, pitches in options:
                value = cost + own
                if prev is not None:
                    jump = abs(pitches[0] - prev)
                    value += writer.costs[min(jump, len(writer.costs) - 1)] + (2.0 if jump > 7 else 0.0)
                if shape_before is shape and home_before is not None:
                    moved = abs(home - home_before)
                    value += SAME_SPOT_COST if moved == 0 else -SEQUENCE_BONUS if moved <= 2 else 0.0
                expanded.append((value, path + [(b, home, pitches)], pitches[-1], shape, home))
        beams = sorted(expanded, key=lambda e: (e[0], [x[1] for x in e[1]]))[:BEAM]
        if not beams:
            return []
    best = beams[0][1]
    for b, home, _ in best:
        remembered.setdefault(b, home)
    return [p for _, _, pitches in best for p in pitches]
