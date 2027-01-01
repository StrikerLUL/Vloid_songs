# test_zusammenspiel.py – alle Instrumente aus einem Band-Groove, und sie weichen einander aus (1.17.0)
import types

import pytest

import bandmuster
import pipeline
import zusammenspiel
from parts import Ev
from settings import SongSettings
from styles import STYLES


def compose(seed=2, style="Ballade", **kw):
    return pipeline.compose(SongSettings(style=style, seed=seed, **kw), seed)[0]


def rubbing(tracks) -> float:
    """Anteil der Klangzeit, in der zwei Instrumente einen Halbton oder eine kleine None auseinander liegen."""
    notes = sorted(((n.start, n.end, n.pitch, inst) for inst in zusammenspiel.LEADERS for n in tracks.get(inst) or ()),
                   key=lambda n: n[0])
    active, bad, total = [], 0.0, 0.0
    for start, end, pitch, inst in notes:
        active = [a for a in active if a[1] > start]
        total += end - start
        bad += sum(min(end, a[1]) - start for a in active if a[3] != inst and abs(a[2] - pitch) in (1, 13))
        active.append((start, end, pitch, inst))
    return bad / total


@pytest.fixture
def chorus(new_1170):
    return next(s for s in compose()["plan"].sections if s.kind == "Chorus")


def test_the_instruments_share_one_groove_only_with_the_switch(new_1170, monkeypatch):
    chosen = []
    original = bandmuster.choose
    monkeypatch.setattr(bandmuster, "choose", lambda *a: chosen.append(original(*a)) or chosen[-1])
    compose(tight_band=False)
    assert not chosen
    compose()
    assert any(chosen)


@pytest.mark.parametrize("style", ["Ballade", "City Pop", "Drum and Bass"])
def test_instruments_rub_less(new_1170, style):
    assert rubbing(compose(style=style)) < rubbing(compose(style=style, tight_band=False)) / 2


def test_the_groove_fits_the_drums(chorus):
    def drums(groove):
        return [Ev(chorus.start + two * 8 + step / 4, 0.2, pitch, 100) for two in range(chorus.bars // 2)
                for pitch, steps in ((36, groove["kick"]), (38, groove["snare"])) for step in steps]
    for name in ("16beat1B", "slowrockB", "BoneyM"):
        groove = bandmuster.library()[name]
        style = {"funk": "City Pop", "slow": "Ballade", "disco": "Kawaii Chiptune"}[groove["family"]]
        found = bandmuster.choose(chorus, drums(groove), style, "x").groove
        assert found["kick"] == groove["kick"]
    assert bandmuster.choose(chorus, [], "Ballade", "x") is None          # ohne Schlagzeug kein Groove


def test_accents_sit_on_the_kick():
    hits = bandmuster.accents({0: 1, 7: 1, 10: 1, 16: 1, 26: 1, 27: 0.2})
    assert hits == ((0, 7), (7, 3), (10, 6), (16, 10), (26, 6))


def test_every_style_has_known_families():
    known = {g["family"] for g in bandmuster.library().values()}
    for style, groups in bandmuster.FAMILIES.items():
        assert style in STYLES and {f for group in groups for f in group} <= known


def test_a_chosen_way_of_playing_stays(new_1170, monkeypatch):
    played = []
    original = bandmuster.play
    monkeypatch.setattr(bandmuster, "play", lambda inst, *a: played.append(inst) or original(inst, *a))
    compose(style="Rock")
    assert "guitar" in played
    played.clear()
    settings = SongSettings(style="Rock", seed=2)
    settings.channels["guitar"].style = "strummed"
    pipeline.compose(settings, 2)
    assert "guitar" not in played


def _plan(chorus):
    return types.SimpleNamespace(sections=[chorus])


def test_a_lonely_sixteenth_moves_to_the_band(chorus):
    lonely = Ev(chorus.start + 1.75, 0.5, 60, 80)
    with_kick = Ev(chorus.start + 2.75, 0.5, 60, 80)
    drums = [Ev(chorus.start + 2, 0.2, 36, 100), Ev(chorus.start + 2.75, 0.2, 36, 100)]
    done = zusammenspiel.apply(_plan(chorus), {"piano": [lonely, with_kick], "drums": drums})
    assert done["locked"] == 1
    assert lonely.start == chorus.start + 2 and with_kick.start == chorus.start + 2.75


def test_only_one_instrument_runs_and_pads_share_the_chord(chorus):
    def run(pitch):
        return [Ev(chorus.start + k / 4, 0.2, pitch, 80) for k in range(int(chorus.beats * 4))]

    def pad(layer):
        return [Ev(s.start, s.dur, p, 70, layer=layer) for s in chorus.chords if s.dur >= 2
                for p in sorted(60 + (pc - 60) % 12 for pc in s.chord.triad_pcs)]
    events = {"piano": run(72), "bells": run(84), "strings": pad(""), "choir": pad("")}
    full = len(events["strings"])
    zusammenspiel.apply(_plan(chorus), events)
    assert len(events["bells"]) == len(events["piano"]) / 2
    assert len(events["strings"]) == full and len(events["choir"]) == full * 2 // 3


def test_the_less_important_instrument_gives_way(chorus):
    chord = chorus.chord_at(chorus.start)
    tone = 60 + chord.root % 12
    solo, piano = Ev(chorus.start, 2, tone + 1, 90), Ev(chorus.start, 2, tone, 80)
    zusammenspiel.apply(_plan(chorus), {"counter": [solo], "piano": [piano]})
    assert solo.pitch == tone + 1
    assert piano.pitch != tone and piano.pitch % 12 in chord.triad_pcs
