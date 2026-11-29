# gestalt.py – Jede Melodie bekommt ihre eigene Gestalt (1.12.0, Schalter melody_shape)
#
# Bis 1.11 sang jeder Refrain dieselbe Phrasenfolge (H H2 H END) mit derselben Kontur: oben anfangen, wellig fallen.
# Jede Strophe war ein Bogen, die Mittellage hing nur am Stil, und Sprünge kosteten in jedem Song gleich viel. Der
# Seed wählte Rhythmen und Gesten, aber die Linie darüber war in allen Songs eines Stils dieselbe (Messung mit
# scripts/vielfalt.py: zwei Ballade-Refrains korrelierten in der Kontur mit 0,6).
#
# Jetzt würfelt der Seed pro Song eine Gestalt:
# - je Sektionsart eine Konturfamilie (Refrain fallend, steigend, Bogen, Welle oder hoch und ruhig, Strophe Bogen,
#   steigend, fallend, erzählend oder Welle …) und eine Phrasenfolge (AA'AB, AAA'B, ABA'C …),
# - eine Lage (bis zwei Halbtöne höher oder tiefer) und wie weit der Refrain über der Strophe liegt,
# - eine Sprungfreude (schrittweise bis sprunghaft) mit einem Lieblingsintervall,
# - einen zweiten Rhythmus, der neben dem des Stils gern genommen wird,
# - und was die Bewertung der besten Melodie für gut hält (Umfang, Schritte, Sprünge), passend zu dieser Gestalt.
# „Melodie neu würfeln“ würfelt die Gestalt mit, „Melodie: nur der Refrain“ nur die Konturfamilie des Refrains.
import math
import random
from dataclasses import dataclass, field

# Konturfamilien: {Sektionsart: {Familie: {Phase: Kurve über t = 0 … 1, Abweichung von der Mittellage}}}
# Phasen: first (erste Phrase, z. B. H), answer (die Antwort, H2), contrast (B), end (die letzte Phrase)
FAMILIES = {
    "Chorus": {
        "fallend": {"first": lambda t: 3.0 + 1.5 * math.sin(2 * math.pi * t) - 2.0 * t,
                    "answer": lambda t: 3.0 + 1.5 * math.sin(2 * math.pi * t) - 2.0 * t,
                    "end": lambda t: 4.0 - 5.0 * t},
        "steigend": {"first": lambda t: -1.0 + 4.5 * t,
                     "answer": lambda t: 0.0 + 3.5 * t + 0.8 * math.sin(math.pi * t),
                     "end": lambda t: 1.0 + 4.0 * math.sin(math.pi * min(1.0, 0.6 + t * 0.8)) - 1.5 * t},
        "bogen": {"first": lambda t: -0.5 + 3.5 * math.sin(math.pi * t),
                  "answer": lambda t: -0.5 + 3.0 * math.sin(math.pi * t),
                  "end": lambda t: 0.5 + 3.5 * math.sin(math.pi * t) - 1.5 * t},
        "welle": {"first": lambda t: 1.5 + 2.5 * math.sin(2 * math.pi * t),
                  "answer": lambda t: 1.5 - 2.0 * math.sin(2 * math.pi * t),
                  "end": lambda t: 2.0 + 2.0 * math.sin(2 * math.pi * t) - 3.0 * t},
        "hoch_ruhig": {"first": lambda t: 2.5 + 0.6 * math.sin(2 * math.pi * t),
                       "answer": lambda t: 1.5 + 0.8 * math.sin(math.pi * t),
                       "end": lambda t: 3.0 - 3.5 * t * t},
        "sprung": {"first": lambda t: -1.5 + 6.0 * min(1.0, t * 3.0) - 2.0 * t,
                   "answer": lambda t: -1.0 + 5.0 * min(1.0, t * 3.0) - 2.5 * t,
                   "end": lambda t: 3.0 - 4.0 * t},
    },
    "Verse": {
        "bogen": {"first": lambda t: 3.0 * math.sin(math.pi * t) - 1.0,
                  "answer": lambda t: 3.0 * math.sin(math.pi * t) - 1.0,
                  "contrast": lambda t: -1.0 + 5.0 * t, "end": lambda t: 2.0 - 4.0 * t},
        "steigend": {"first": lambda t: -2.5 + 3.0 * t, "answer": lambda t: -1.5 + 3.0 * t,
                     "contrast": lambda t: -0.5 + 3.5 * t, "end": lambda t: 1.5 - 2.5 * t},
        "fallend": {"first": lambda t: 2.0 - 3.5 * t, "answer": lambda t: 1.0 - 3.0 * t,
                    "contrast": lambda t: 2.5 - 2.0 * t, "end": lambda t: 0.5 - 2.5 * t},
        "erzaehlend": {"first": lambda t: -0.5 + 0.8 * math.sin(4 * math.pi * t),
                       "answer": lambda t: 0.0 + 0.8 * math.sin(4 * math.pi * t),
                       "contrast": lambda t: 0.5 + 2.0 * t, "end": lambda t: 0.5 - 2.0 * t},
        "welle": {"first": lambda t: 2.0 * math.sin(2 * math.pi * t), "answer": lambda t: -2.0 * math.sin(2 * math.pi * t),
                  "contrast": lambda t: 1.0 + 2.0 * math.sin(math.pi * t), "end": lambda t: 1.0 - 3.0 * t},
        "tief_auf": {"first": lambda t: -3.0 + 2.0 * math.sin(math.pi * t), "answer": lambda t: -2.5 + 2.0 * math.sin(math.pi * t),
                     "contrast": lambda t: -1.5 + 4.5 * t, "end": lambda t: 1.0 - 3.0 * t},
    },
    "PreChorus": {
        "steigend": {"first": lambda t: -2.0 + 4.0 * t, "answer": lambda t: -1.0 + 4.0 * t,
                     "end": lambda t: 1.0 + 5.0 * t},
        "treppe": {"first": lambda t: -2.0 + math.floor(t * 4), "answer": lambda t: -1.0 + math.floor(t * 4),
                   "end": lambda t: 0.0 + 1.5 * math.floor(t * 4)},
        "bogen_dann_auf": {"first": lambda t: 2.5 * math.sin(math.pi * t) - 1.0,
                           "answer": lambda t: 2.0 * math.sin(math.pi * t) - 0.5,
                           "end": lambda t: 0.0 + 5.5 * t * t},
        "anlauf_tief": {"first": lambda t: -3.0 + 2.0 * t, "answer": lambda t: -3.0 + 2.5 * t,
                        "end": lambda t: -2.0 + 8.0 * t},
    },
    "Bridge": {
        "bogen": {"first": lambda t: 3.0 * math.sin(math.pi * t) - 1.0, "answer": lambda t: 3.0 * math.sin(math.pi * t) - 1.0,
                  "contrast": lambda t: -1.0 + 5.0 * t, "end": lambda t: 1.0 + 2.0 * math.sin(math.pi * t)},
        "ruhig": {"first": lambda t: -1.0 + 1.0 * math.sin(math.pi * t), "answer": lambda t: -0.5 + 1.0 * math.sin(math.pi * t),
                  "contrast": lambda t: 0.0 + 2.0 * t, "end": lambda t: 1.0 + 3.0 * t},
        "fallend": {"first": lambda t: 3.0 - 4.0 * t, "answer": lambda t: 2.0 - 4.0 * t,
                    "contrast": lambda t: 1.0 + 2.0 * math.sin(math.pi * t), "end": lambda t: 0.0 + 4.0 * t},
    },
}
# Welche Rolle (melody_writer.ROLE_SEQUENCES) zu welcher Phase gehört
PHASES = {"H": "first", "A": "first", "P": "first", "H2": "answer", "A2": "answer", "P2": "answer",
          "B": "contrast", "END": "end", "C": "end", "PUP": "end", "OPEN": "end"}
# Phrasenfolgen je Sektionsart; die letzte Rolle beendet die Sektion. Nur Rollen, die melody_writer kennt
SEQUENCES = {
    "Chorus": (("H", "H2", "H", "END"), ("H", "H", "H2", "END"), ("H", "H2", "H2", "END")),
    "Verse": (("A", "A2", "B", "C"), ("A", "B", "A2", "C"), ("A", "A2", "A", "C"), ("A", "A", "B", "C")),
    "PreChorus": (("P", "P2", "P", "PUP"), ("P", "P", "P2", "PUP"), ("P", "P2", "P2", "PUP")),
}
# Gewichte der Konturfamilien je Stil (fehlt ein Stil oder eine Familie: 1); ruhige Stile seltener sprunghaft
FAMILY_WEIGHTS = {
    "Ballade": {"sprung": 0.3, "welle": 0.7, "hoch_ruhig": 1.3},
    "Lo-Fi": {"sprung": 0.2, "steigend": 0.6, "erzaehlend": 1.6, "ruhig": 1.5},
    "City Pop": {"sprung": 0.5, "welle": 1.4, "erzaehlend": 1.3},
    "Dark Vocaloid": {"sprung": 1.6, "fallend": 1.3, "anlauf_tief": 1.4},
    "Hyperpop": {"sprung": 1.8, "welle": 1.3, "hoch_ruhig": 0.6},
    "Kawaii Chiptune": {"welle": 1.5, "sprung": 1.3, "erzaehlend": 0.6},
    "Idol-Pop": {"welle": 1.3, "hoch_ruhig": 1.2},
    "Rock": {"hoch_ruhig": 1.5, "sprung": 1.3},
}
# Sprungfreude: (Name, Faktor auf die Kosten von Sprüngen, Ziel-Anteile Schritte und Sprünge für die Bewertung)
LEAPS = (("schrittweise", 1.8, (0.55, 0.85), (0.04, 0.2)),
         ("ausgewogen", 1.0, (0.45, 0.75), (0.1, 0.3)),
         ("sprungfreudig", 0.5, (0.35, 0.65), (0.18, 0.4)))
LEAP_WEIGHTS = {"Ballade": (3, 2, 1), "Lo-Fi": (3, 2, 0.5), "Drum and Bass": (2, 2, 1), "Hyperpop": (1, 2, 3),
                "Dark Vocaloid": (1, 2, 3), "Kawaii Chiptune": (1, 2, 2)}
FAVORITES = (3, 4, 5, 7)            # ein Lieblingsintervall je Song, es kostet wenig
FAVORITE_SHARE = 0.55
SHIFTS = (-2, -1, 0, 0, 1, 2)       # Halbtöne: die ganze Melodie liegt so viel höher oder tiefer
LIFTS = (2, 3, 3, 4, 5)             # so viel höher als die Mitte liegt der Refrain (1.11: immer 3)
CHORUS_TOP = 4                      # Lage und Abstand zusammen höchstens so viel über der Mitte des Stils: sonst klebt
#                                     der Refrain am oberen Rand der Stimme, und die Harmonie darüber hat keinen Platz
VERSE_DROPS = (-6, -5, -4, -4, -3)  # so viel tiefer liegt die Strophe (1.11: immer -4)
RHYTHMS = ("even", "syncopated", "laid_back", "driving", "long")
# zweite Rhythmen, die im Stil nicht stören (fehlt ein Stil: alle)
STYLE_RHYTHMS = {"Ballade": ("long", "even", "laid_back"), "Lo-Fi": ("laid_back", "long", "even"),
                 "Drum and Bass": ("long", "even", "syncopated"), "City Pop": ("laid_back", "syncopated", "even")}
SECOND_PULL = 1.0                   # so stark zieht der zweite Rhythmus (der des Stils: style_dna.rhythm_pull)
RANGES = {"eng": {"Chorus": (7, 10), "Verse": (5, 8), "PreChorus": (6, 9), "Bridge": (6, 9)},
          "mittel": {"Chorus": (9, 13), "Verse": (6, 10), "PreChorus": (7, 11), "Bridge": (7, 12)},
          "weit": {"Chorus": (11, 15), "Verse": (8, 12), "PreChorus": (9, 13), "Bridge": (9, 14)}}
RANGE_WEIGHTS = {"Ballade": (1, 2, 2), "Lo-Fi": (3, 2, 0.3), "Hyperpop": (0.5, 2, 3), "Dark Vocaloid": (0.5, 2, 3)}
NOISE = 0.6                         # Zufall in der Phrasensuche (musicality.phrase_path), wie bis 1.8 in _choose
NAMES = {"fallend": "fallend", "steigend": "steigend", "bogen": "Bogen", "welle": "Welle", "hoch_ruhig": "hoch und ruhig",
         "sprung": "Sprung nach oben", "erzaehlend": "erzählend", "tief_auf": "tief, dann auf", "treppe": "Treppe",
         "bogen_dann_auf": "Bogen, dann auf", "anlauf_tief": "Anlauf von unten", "ruhig": "ruhig"}
KIND_NAMES = {"Chorus": "Refrain", "Verse": "Strophe", "PreChorus": "Pre-Chorus", "Bridge": "Bridge"}
RHYTHM_NAMES = {"even": "gerade", "syncopated": "synkopiert", "laid_back": "zurückgelehnt", "driving": "treibend",
                "long": "lange Töne"}


@dataclass(frozen=True)
class Gestalt:
    families: dict = field(default_factory=dict)     # Sektionsart → Konturfamilie
    sequences: dict = field(default_factory=dict)    # Sektionsart → Phrasenfolge
    shift: int = 0
    lift: int = 3
    verse_drop: int = -4
    leap: str = "ausgewogen"
    favorite: int = 5
    rhythm: str = "even"
    range: str = "mittel"

    def contour(self, kind: str, role: str):
        """Die Kurve einer Rolle, oder None (dann die von melody_writer.CONTOURS)."""
        family = FAMILIES.get(kind, {}).get(self.families.get(kind, ""))
        if not family:
            return None
        phase = PHASES.get(role.rstrip("3"), "first")
        return family.get(phase) or family.get("first")

    def roles(self, kind: str):
        return self.sequences.get(kind)

    def leap_factor(self) -> float:
        return next(f for name, f, _, _ in LEAPS if name == self.leap)

    def costs(self, base: list) -> list:
        """Intervall-Kosten des Stils (melody_writer.INTERVAL_COST oder _interval_costs) mit der Sprungfreude."""
        factor = self.leap_factor()
        out = []
        for d, cost in enumerate(base):
            if d >= 3:
                cost *= factor
            if d == self.favorite:
                cost *= FAVORITE_SHARE
            out.append(cost)
        return out

    def score_targets(self, own: dict = None) -> dict:
        """Ziele für melody_score: Umfang und Anteile nach der Gestalt; was der Stil eigens will, wiegt mit."""
        _, _, steps, leaps = next(entry for entry in LEAPS if entry[0] == self.leap)
        targets = dict(own or {})
        style_range = targets.get("range") or {}
        targets["range"] = {kind: _blend(style_range.get(kind), span) for kind, span in RANGES[self.range].items()}
        targets["steps"] = _blend(targets.get("steps"), steps)
        targets["leaps"] = _blend(targets.get("leaps"), leaps)
        return targets

    def describe(self) -> str:
        parts = [f"{KIND_NAMES.get(k, k)} {NAMES.get(f, f)}" for k, f in sorted(self.families.items())]
        lage = "Lage wie der Stil" if not self.shift else f"Lage {self.shift:+d}"
        parts += [lage, f"Refrain +{self.lift} über der Mitte", self.leap, f"Lieblingsintervall {self.favorite}",
                  f"Rhythmus {RHYTHM_NAMES.get(self.rhythm, self.rhythm)}", f"Umfang {self.range}"]
        return ", ".join(parts)


def _blend(style: tuple, own: tuple) -> tuple:
    """Mitte zwischen dem, was der Stil will, und der Gestalt (ohne Stil: die Gestalt)."""
    if not style:
        return tuple(own)
    return tuple(round((a + b) / 2, 3) if isinstance(a, float) or isinstance(b, float) else int(round((a + b) / 2))
                 for a, b in zip(style, own))


def _weighted(rng: random.Random, options, weights: dict) -> str:
    names = list(options)
    return rng.choices(names, [weights.get(n, 1.0) for n in names])[0]


def choose(style: str, seed: str, again: dict = None) -> Gestalt:
    """Die Gestalt eines Songs: derselbe Seed gibt dieselbe. again {Sektionsart: Zähler}: Sektionsarten, deren
    Melodie einzeln neu gewürfelt wurde (variations "melody:Chorus"), bekommen eine eigene Konturfamilie."""
    again = again or {}
    rng = random.Random(f"{seed}:gestalt:{style}")
    weights = FAMILY_WEIGHTS.get(style, {})
    families, sequences = {}, {}
    for kind in sorted(FAMILIES):
        own = random.Random(f"{seed}:gestalt:{style}:{kind}:{int(again.get(kind, 0))}")
        families[kind] = _weighted(own, FAMILIES[kind], weights)
        if kind in SEQUENCES:
            sequences[kind] = own.choice(SEQUENCES[kind])
    leap = rng.choices([name for name, *_ in LEAPS], LEAP_WEIGHTS.get(style, (1, 2, 1)))[0]
    import style_dna
    own_rhythm = style_dna.character(style).rhythm      # der zweite Rhythmus ist ein anderer als der des Stils
    rhythm = rng.choice([r for r in STYLE_RHYTHMS.get(style, RHYTHMS) if r != own_rhythm] or list(RHYTHMS))
    span = rng.choices(list(RANGES), RANGE_WEIGHTS.get(style, (1, 2, 1)))[0]
    shift, lift = rng.choice(SHIFTS), rng.choice(LIFTS)
    lift = min(lift, CHORUS_TOP - max(shift, 0))
    return Gestalt(families=families, sequences=sequences, shift=shift, lift=lift,
                   verse_drop=rng.choice(VERSE_DROPS), leap=leap, favorite=rng.choice(FAVORITES), rhythm=rhythm,
                   range=span)
