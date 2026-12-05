# refrain_rhythmus.py – Jeder Refrain mit eigenem Rhythmus (1.16.0 Nr. 1, Schalter chorus_rhythm)
#
# Bis 1.15 lief der Rhythmus jedes Refrains nach denselben Regeln: 60 % der Phrasen mit Auftakt, 30 % der Töne auf der
# Eins vorgezogen, die Rhythmen eines Takts gleich wahrscheinlich (oder nach dem Stil gewichtet), der Schlusston der
# Phrase etwa gleich lang. Die Gestalt (gestalt.py, 1.12.0) gab jedem Song eine eigene Linie, aber im Rhythmus klangen
# die Refrains eines Stils ähnlich.
#
# Jetzt würfelt der Seed pro Song einen Refrain-Rhythmus aus fünf Familien, jede leicht verschoben:
# - synkopisch: viele Töne zwischen den Schlägen und vor der Eins, kaum Haltetöne,
# - mit Auftakt: fast jede Phrase beginnt vor dem Taktstrich, oft mit zwei oder drei Silben,
# - gehalten: weniger Silben am Phrasenende, lange Haltetöne, wenig Synkopen,
# - gerade: auf den Schlag, kaum Auftakte, dafür größere Sprünge (hymnisch),
# - fließend: Schritt für Schritt, gleichmäßige Achtel und Sechzehntel, keine langen Töne.
# Er gilt nur im Refrain und nur im 4/4-Takt. „Melodie: nur der Refrain“ würfelt ihn neu.
import math
import random
from dataclasses import dataclass

# Familie: (vorgezogene Töne, Phrasen mit Auftakt, Gewichte der Auftaktlängen 1/2/3, Zug zu Tönen zwischen den
# Schlägen, Zug zu langen Tönen, Anteil der Silben im Schlusstakt, Kosten von Sprüngen ab der kleinen Terz)
FAMILIES = {
    "synkopisch": (0.6, 0.5, (0.4, 0.45, 0.15), 1.0, 0.1, 0.65, 1.0),
    "mit Auftakt": (0.25, 0.9, (0.2, 0.45, 0.35), 0.3, 0.3, 0.6, 1.0),
    "gehalten": (0.1, 0.35, (0.6, 0.35, 0.05), -0.3, 1.0, 0.3, 1.1),
    "gerade": (0.0, 0.15, (0.45, 0.4, 0.15), -1.0, 0.5, 0.55, 0.75),
    "fließend": (0.3, 0.6, (0.35, 0.45, 0.2), 0.4, -0.5, 0.75, 1.5),
}
# Welche Familien ein Stil öfter nimmt (sonst alle gleich oft)
STYLE_WEIGHTS = {
    "Ballade": {"gehalten": 3, "fließend": 2, "mit Auftakt": 2},
    "Lo-Fi": {"fließend": 3, "synkopisch": 2, "gehalten": 2},
    "City Pop": {"synkopisch": 3, "mit Auftakt": 2},
    "Idol-Pop": {"mit Auftakt": 3, "synkopisch": 2, "gerade": 2},
    "J-Pop Energy": {"mit Auftakt": 2, "synkopisch": 2, "gerade": 2},
    "Rock": {"gerade": 3, "synkopisch": 2},
    "Wafuu-Rock": {"gerade": 2, "gehalten": 2},
    "Electro-Swing": {"synkopisch": 3, "mit Auftakt": 2},
}
JITTER = 0.15             # jeder Wert eines Songs liegt bis zu 15 % neben dem seiner Familie
PULL = 2.0                # wie stark Synkopen und Haltetöne die Wahl der Takt-Rhythmen lenken


@dataclass(frozen=True)
class RefrainRhythmus:
    family: str
    push: float           # Anteil der Töne auf der Eins, die eine Sechzehntel früher kommen
    pickup: float         # Anteil der Phrasen mit Auftakt
    pickup_sizes: tuple   # ((1, Gewicht), (2, Gewicht), (3, Gewicht)): wie viele Silben vor dem Taktstrich
    offbeat: float        # > 0: Takt-Rhythmen mit Tönen zwischen den Schlägen bevorzugt, < 0: auf den Schlägen
    hold: float           # > 0: Takt-Rhythmen mit langen Tönen bevorzugt
    end_share: float      # Anteil der Silben einer Phrase im Schlusstakt (bis 1.15: 0,6); weniger = längerer Schluss
    leap: float           # Faktor auf die Kosten von Sprüngen (< 1 sprunghafter, > 1 schrittweise)

    def costs(self, base: list) -> list:
        """Intervall-Kosten mit der Sprungfreude des Refrains (ab der kleinen Terz)."""
        return [cost * self.leap if d >= 3 else cost for d, cost in enumerate(base)]

    def pull(self, onsets: tuple, bar_steps: int) -> float:
        """Wie gut ein Takt-Rhythmus (Einsätze in Sechzehnteln) zu diesem Refrain passt, als Exponent."""
        if not onsets:
            return 0.0
        return PULL * (self.offbeat * offbeat_share(onsets) + self.hold * long_share(onsets, bar_steps))

    def describe(self) -> str:
        return (f"{self.family} (Auftakte {self.pickup:.0%}, Synkopen {self.push:.0%}, "
                f"{'lange Töne' if self.hold > 0.6 else 'kurze Töne' if self.hold < 0 else 'gemischte Töne'}, "
                f"{'schrittweise' if self.leap > 1.2 else 'sprunghaft' if self.leap < 0.9 else 'Schritte und Sprünge'})")


def offbeat_share(onsets: tuple) -> float:
    """Anteil der Einsätze zwischen den Schlägen; Sechzehntel zählen mehr als Achtel."""
    weight = {0: 0.0, 2: 1.0}
    return sum(weight.get(int(s) % 4, 1.5) for s in onsets) / len(onsets)


def long_share(onsets: tuple, bar_steps: int) -> float:
    """Anteil der Töne, die mindestens einen Schlag lang sind (der letzte reicht bis zum Taktende)."""
    ends = list(onsets[1:]) + [bar_steps]
    return sum(1 for s, e in zip(onsets, ends) if e - s >= 4) / len(onsets)


def choose(style: str, seed: str, again: int = 0) -> RefrainRhythmus:
    """Der Refrain-Rhythmus eines Songs: derselbe Seed gibt denselben. again: so oft wurde die Melodie des Refrains
    einzeln neu gewürfelt (variations "melody:Chorus")."""
    rng = random.Random(f"{seed}:refrain_rhythmus:{style}:{int(again)}")
    weights = STYLE_WEIGHTS.get(style, {})
    names = sorted(FAMILIES)
    family = rng.choices(names, [weights.get(name, 1) for name in names])[0]
    push, pickup, sizes, offbeat, hold, end, leap = FAMILIES[family]

    def near(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
        return min(hi, max(lo, value * (1 + rng.uniform(-JITTER, JITTER))))
    return RefrainRhythmus(family=family, push=near(push), pickup=near(pickup),
                           pickup_sizes=tuple((k + 1, near(w, 0.01)) for k, w in enumerate(sizes)),
                           offbeat=near(offbeat, -1.5, 1.5), hold=near(hold, -1.0, 1.5),
                           end_share=near(end, 0.3, 0.9), leap=near(leap, 0.5, 2.0))


def weighted(rng: random.Random, options: list, score) -> tuple:
    """Ein Rhythmus aus options, gewichtet mit exp(score(Rhythmus))."""
    return rng.choices(options, [math.exp(score(o)) for o in options])[0]
