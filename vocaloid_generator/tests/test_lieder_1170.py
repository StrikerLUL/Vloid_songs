# test_lieder_1170.py – Motiv-Melodie, volle Band, Bass-Muster und Klangpolitur (1.17.0)
import json
import random

import numpy as np
import pytest

import ensemble
import klangpolitur
import mixdown
import mixer
import pipeline
import volle_band
from parts import Ev
from settings import SongSettings
from theory import scale_pcs

RATE = mixer.SAMPLE_RATE


def compose(seed=3, style="J-Pop Energy", **kw):
    tracks, _ = pipeline.compose(SongSettings(style=style, seed=seed, **kw), seed)
    return tracks


def sung(tracks):
    beat, out = 0.0, []
    for pitch, dur in tracks["melody_data"]:
        if pitch is not None:
            out.append((beat, dur, pitch))
        beat += dur
    return out


def bar_figures(tracks, kind="Chorus"):
    """Je Takt (Einsätze, Bewegung in Tonleiterstufen)."""
    sec = next(s for s in tracks["plan"].sections if s.kind == kind)
    scale = set(scale_pcs(sec.tonic, sec.mode))
    bars = {}
    for start, _, pitch in sung(tracks):
        if sec.start <= start + 0.01 < sec.end:
            bars.setdefault(int((start + 0.01 - sec.start) // 4), []).append((start, pitch))

    def degree(p):
        return sum(1 for q in range(p) if q % 12 in scale)
    return [tuple(degree(b[1]) - degree(a[1]) for a, b in zip(n, n[1:])) for n in bars.values() if len(n) > 2]


def returning(tracks):
    figures = bar_figures(tracks)
    return sum(figures.count(f) > 1 for f in figures) / max(len(figures), 1)


def test_the_chorus_grows_from_a_motif_only_with_the_switch(new_1170):
    seeds = range(1, 6)
    new = [compose(seed) for seed in seeds]
    old = [compose(seed, hook_melody=False) for seed in seeds]
    assert all(a["melody_data"] != b["melody_data"] for a, b in zip(new, old))
    assert np.mean([returning(t) for t in new]) > np.mean([returning(t) for t in old])
    assert compose(1)["melody_data"] == new[0]["melody_data"]          # gleicher Seed, gleicher Song


def test_the_motif_melody_stays_in_range_and_sings_every_syllable(new_1170):
    for seed in (1, 2):
        for style in ("Ballade", "City Pop"):
            tracks = compose(seed, style)
            lo, hi = tracks["plan"].vocal_range           # dazu höchstens die Rückung des letzten Refrains
            notes = sung(tracks)
            assert all(lo <= pitch <= hi + 2 for _, _, pitch in notes)
            assert len(notes) == len(tracks["silben"])


def test_the_band_keeps_playing_under_the_voice_only_with_the_switch(new_1170, monkeypatch):
    counts = {}
    for name, module in (("neu", volle_band), ("alt", ensemble)):
        original = module.arrange

        def spy(plan, events, vocal, original=original, name=name):
            before = sum(len(v) for k, v in events.items() if k != "drums")
            report = original(plan, events, vocal)
            counts[name] = (before, sum(len(v) for k, v in events.items() if k != "drums"))
            return report
        monkeypatch.setattr(module, "arrange", spy)
    compose()
    compose(full_band=False)
    assert counts["neu"][1] >= counts["neu"][0]                        # nichts verschwindet
    assert counts["alt"][1] < counts["alt"][0]


def test_clashing_tones_move_to_a_free_chord_tone(new_1170):
    tracks = compose()
    plan = tracks["plan"]
    sec = next(s for s in plan.sections if s.kind == "Chorus")
    chord = sec.chord_at(sec.start)
    tone = next(p for p in range(60, 72) if p % 12 in chord.pcs)

    class Sung:
        start, dur, pitch = sec.start, 2.0, tone + 1
    event = Ev(sec.start, 2.0, tone, 80)
    report = volle_band.arrange(plan, {"piano": [event]}, [Sung])
    assert report["moved"] >= 1
    assert event.pitch % 12 in chord.pcs and abs(event.pitch - Sung.pitch) not in (1, 2)


def test_the_bass_plays_its_pattern_only_with_the_switch(new_1170):
    new, old = (sum(len(compose(seed, bass_pattern=on)["bass"]) for seed in (1, 2, 3)) for on in (True, False))
    assert new > old * 1.15


def test_the_bass_lands_on_the_kick_and_stays_one_voice(new_1170):
    plan = compose(1)["plan"]
    sec = next(s for s in plan.sections if s.kind == "Chorus")
    kicks = [(sec.start + bar * 4 + at, 100) for bar in range(sec.bars) for at in (0.03, 1.25, 2.02)]
    context = {"rhythm": {"kicks": kicks, "anchors": []}, "own_pattern": True}
    notes = volle_band.bass("driving", sec, plan, random.Random(1), context)
    starts = {round(n.start, 3) for n in notes}
    assert all(round(t, 3) in starts for t, _ in kicks)
    assert len(notes) > len(kicks) * 2                                  # dazwischen laufen die Achtel weiter
    assert all(a.start + a.dur <= b.start + 1e-6 for a, b in zip(notes, notes[1:]))
    assert context["rhythm"]["kicks"] is kicks


def _mix(seconds=6.0):
    """Ein dumpfer Mix mit einzelnen hohen Spitzen."""
    t = np.arange(int(seconds * RATE)) / RATE
    tone = 0.08 * np.sin(2 * np.pi * 110 * t) + 0.06 * np.sin(2 * np.pi * 440 * t) + 0.002 * np.sin(2 * np.pi * 6000 * t)
    tone[::RATE // 2] += 0.9
    return np.vstack([tone, tone]).astype(np.float32)


def test_the_limiter_reaches_the_target_without_passing_the_ceiling():
    out, gain = klangpolitur.limit(_mix(), RATE, -12.0, -1.0, mixer._loudness, mixer.true_peak_db)
    assert mixer._loudness(out) == pytest.approx(-12.0, abs=0.4)
    assert mixer.true_peak_db(out) <= -0.95
    again, same = klangpolitur.limit(_mix(), RATE, -12.0, -1.0, mixer._loudness, mixer.true_peak_db, gain_db=gain - 6)
    assert same == gain - 6 and mixer._loudness(again) < -15             # ein Teil des Songs behält dessen Pegel


def test_missing_highs_are_filled_up_and_bright_mixes_stay():
    dull = _mix()
    gains = klangpolitur.balance_gains(dull, RATE)
    assert gains[0] > 0
    before = klangpolitur.share_db(dull, RATE, 4000, 8000)
    assert klangpolitur.share_db(klangpolitur.balance(dull, RATE, gains), RATE, 4000, 8000) > before + 1
    noise = np.random.default_rng(1).normal(0, 0.1, (2, RATE * 2)).astype(np.float32)
    assert klangpolitur.balance_gains(noise, RATE) == (0.0, 0.0)


def test_sparkle_adds_quiet_overtones_to_dull_instruments_only():
    t = np.arange(RATE * 3) / RATE
    dull = np.vstack([0.2 * np.sin(2 * np.pi * 300 * t) + 0.02 * np.sin(2 * np.pi * 2000 * t)
                      + 0.0005 * np.sin(2 * np.pi * 5000 * t)] * 2).astype(np.float32)
    out = klangpolitur.sparkle(dull, RATE)
    now = klangpolitur.share_db(out, RATE, 4000, 16000)
    assert klangpolitur.share_db(dull, RATE, 4000, 16000) + 3 < now < klangpolitur.SPARKLE_TARGET_DB + 3
    bright = np.random.default_rng(1).normal(0, 0.1, (2, RATE * 2)).astype(np.float32)
    assert klangpolitur.sparkle(bright, RATE) is bright


def test_the_mix_is_polished_only_with_the_switch(new_1170, tmp_path):
    tracks = compose()
    on, off = (mixdown.mix_arguments(SongSettings(modern_master=m), tracks, str(tmp_path), has_vocals=False)
               for m in (True, False))
    assert on["modern"] and not off["modern"]
    assert len(on["tension"]) > len(off["tension"])                      # die Strophe tritt zurück


def test_old_songs_keep_their_sound_when_reopened(tmp_path):
    path = tmp_path / "einstellungen.json"
    data = SongSettings().model_dump()
    for name in ("hook_melody", "full_band", "bass_pattern", "tight_band", "modern_master"):
        data.pop(name)
    path.write_text(json.dumps({**data, "verlauf": {}}), encoding="utf-8")
    old = SongSettings.load(str(path))
    assert not (old.hook_melody or old.full_band or old.bass_pattern or old.tight_band or old.modern_master)
    path.write_text(json.dumps(data), encoding="utf-8")
    assert SongSettings.load(str(path)).hook_melody                     # die eigenen Einstellungen bekommen das Neue
