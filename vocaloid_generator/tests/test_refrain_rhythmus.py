# test_refrain_rhythmus.py – 1.16.0 Nr. 1: jeder Refrain mit eigenem Rhythmus
import random
from dataclasses import replace

import pytest

import melody_writer
import pipeline
import refrain_rhythmus
from settings import SongSettings

LYRICS = ("[Verse]\nよるのまちをあるくきみのこえがきこえる\nひかりのなかでわらうきみ\n[Chorus]\n"
          "あいしてるよずっとこのままでいたい\nきらきらひかるほしのしたでうたう\nもういちどだけきみにあいたい\n")


def _melody(tracks: dict, kind: str) -> list:
    sec = next(s for s in tracks["plan"].sections if s.kind == kind and s.has_vocals)
    out, at = [], 0.0
    for pitch, dur in tracks["melody_data"]:
        if pitch is not None and sec.start <= at < sec.end:
            out.append((round(at, 4), pitch, round(dur, 4)))
        at += dur
    return out


def test_each_song_has_its_own_chorus_rhythm_and_the_switch_turns_it_off(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "COMPOSITION_EXTRAS", pipeline.NEW_1160)
    base = SongSettings().with_updates(style="J-Pop Energy", bpm=160, lyrics=LYRICS, output_ordner=str(tmp_path))
    songs = {seed: pipeline.compose(base.with_updates(seed=seed))[0] for seed in range(1, 9)}
    # jeder Song würfelt seinen Refrain-Rhythmus, derselbe Seed denselben
    families = {tracks["chorus_rhythm"].family for tracks in songs.values()}
    assert len(families) >= 3
    again, _ = pipeline.compose(base.with_updates(seed=1))
    assert again["chorus_rhythm"] == songs[1]["chorus_rhythm"]
    assert _melody(again, "Chorus") == _melody(songs[1], "Chorus")
    # aus: der Refrain läuft wie bis 1.15, die Strophe ist in beiden Fällen dieselbe
    changed = 0
    for seed, tracks in songs.items():
        off, _ = pipeline.compose(base.with_updates(seed=seed, chorus_rhythm=False))
        assert off["chorus_rhythm"] is None
        assert _melody(off, "Verse") == _melody(tracks, "Verse")
        changed += _melody(off, "Chorus") != _melody(tracks, "Chorus")
    assert changed >= 6
    # der Steckbrief nennt ihn
    assert songs[1]["chorus_rhythm"].family in pipeline.song_character(songs[1])["chorus_rhythm"]


@pytest.fixture(scope="module")
def chorus(tmp_path_factory):
    s = SongSettings().with_updates(style="J-Pop Energy", bpm=160, seed=4, lyrics=LYRICS,
                                    output_ordner=str(tmp_path_factory.mktemp("refrain")))
    tracks, _ = pipeline.compose(s)
    plan = tracks["plan"]
    return plan, next(sec for sec in plan.sections if sec.kind == "Chorus" and sec.has_vocals)


def _write(chorus, groove, seed=7) -> list:
    plan, sec = chorus
    words = list("あいしてるよずっとこのままでいたいきらきらひかるほしのしたでうたうもういちどだけきみにあいたい")
    extras = {"chorus_rhythm": groove} if groove else {}
    return melody_writer.SectionMelodyWriter(plan, sec, random.Random(seed), None, extras).write(words)


EXTREME = refrain_rhythmus.RefrainRhythmus("synkopisch", push=1.0, pickup=1.0, pickup_sizes=((1, 1), (2, 1), (3, 1)),
                                           offbeat=1.5, hold=0.0, end_share=0.6, leap=1.0)
STRAIGHT = replace(EXTREME, family="gerade", push=0.0, pickup=0.0, offbeat=-1.5, hold=1.0, end_share=0.3, leap=0.5)


def test_syncopes_pickups_holds_and_leaps_follow_the_chorus_rhythm(chorus):
    plan, sec = chorus
    bar = sec.bar_beats
    for seed in range(5):
        free, tight = _write(chorus, EXTREME, seed), _write(chorus, STRAIGHT, seed)
        # synkopisch: vorgezogene Töne und Auftakte vor dem Taktstrich; gerade: keine
        assert any(n.pushed for n in free) and not any(n.pushed for n in tight)
        before_bar = [n for n in free if (n.start - sec.start) % bar > bar - 1.01]
        assert before_bar
        assert sum(1 for n in tight if round((n.start - sec.start) * 4) % 4) < \
            sum(1 for n in free if round((n.start - sec.start) * 4) % 4)
    # gerade mit langen Schlusstönen und billigen Sprüngen: längere Töne, größere Schritte als ohne
    plain = [_write(chorus, None, seed) for seed in range(6)]
    held = [_write(chorus, STRAIGHT, seed) for seed in range(6)]

    def longest(notes):
        return sum(max(n.dur for n in ns) for ns in notes) / len(notes)

    def leaps(notes):
        steps = [abs(b.pitch - a.pitch) for ns in notes for a, b in zip(ns, ns[1:])]
        return sum(1 for s in steps if s >= 3) / len(steps)
    assert longest(held) > longest(plain)
    assert leaps(held) > leaps(plain)


def test_the_chorus_rhythm_is_for_the_chorus_only_and_not_in_three_four(chorus):
    plan, sec = chorus
    verse = next(s for s in plan.sections if s.kind == "Verse" and s.has_vocals)
    writer = melody_writer.SectionMelodyWriter(plan, verse, random.Random(1), None, {"chorus_rhythm": EXTREME})
    assert writer.groove is None
    writer = melody_writer.SectionMelodyWriter(plan, sec, random.Random(1), None, {"chorus_rhythm": EXTREME})
    assert writer.groove is EXTREME
    assert refrain_rhythmus.choose("Ballade", "x") == refrain_rhythmus.choose("Ballade", "x")
    assert len({refrain_rhythmus.choose("Ballade", "x", again=k) for k in range(6)}) > 1     # Refrain neu würfeln
    # die Gewichte des Stils: Balladen halten öfter, Rock geht öfter gerade
    ballads = [refrain_rhythmus.choose("Ballade", str(k)).family for k in range(300)]
    rock = [refrain_rhythmus.choose("Rock", str(k)).family for k in range(300)]
    assert ballads.count("gehalten") > rock.count("gehalten")
    assert rock.count("gerade") > ballads.count("gerade")
