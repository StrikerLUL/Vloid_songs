# test_teilsingen.py – 1.16.0 Nr. 4: NEUTRINO singt nur die geänderten Phrasen neu
import os

import numpy as np
import pytest
import soundfile as sf

import neutrino_score
import singing
import teilsingen
import vocal_synthesizer
from settings import SongSettings

BPM = 120


@pytest.fixture
def active(monkeypatch):
    monkeypatch.setattr(teilsingen, "ACTIVE", True)


def _song(changed: dict = None, phrases: int = 4) -> tuple:
    """Vier Phrasen zu vier Tönen, dazwischen zwei Sekunden Pause. changed: {Phrase: Halbtöne höher, andere Silben}."""
    data, silben = [], []
    for p in range(phrases):
        up = (changed or {}).get(p, 0)
        data += [(60 + up, 1), (62 + up, 1), (64 + up, 1), (65 + up, 1), (None, 4)]
        silben += ["か", "き", "く", "け"] if up else ["ら", "り", "る", "れ"]
    return data, silben


@pytest.fixture
def sung(tmp_path, neutrino_attrappe, monkeypatch):
    """singt mit der Attrappe; gain[0] macht die Stimme leiser, scores sammelt die Töne jeder gesungenen MusicXML."""
    root, calls = neutrino_attrappe
    original = vocal_synthesizer.neutrino_synthese
    gain, scores = [1.0], []

    def synth(xml, wav, *a, **k):
        import music21
        notes = list(music21.converter.parse(xml).flatten().notes)
        scores.append([n.pitch.midi for n in notes])
        original(xml, wav, *a, **k)
        audio, rate = sf.read(wav, dtype="float32")
        # wie NEUTRINO: in den Pausen still
        lead, spb, sounding = vocal_synthesizer._vorlauf_aus_musicxml(xml), 60.0 / BPM, np.zeros(len(audio))
        for n in notes:
            start = (float(n.offset) - lead) * spb
            sounding[int(start * rate):int((start + float(n.quarterLength) * spb) * rate)] = 1
        sf.write(wav, audio * sounding * gain[0], rate, subtype="FLOAT")
    monkeypatch.setattr(vocal_synthesizer, "neutrino_synthese", synth)
    settings = SongSettings().with_updates(bpm=BPM, output_ordner=str(tmp_path), reuse_steps=True)

    def sing(data, silben, s=None):
        s = s or settings
        xml = vocal_synthesizer.erstelle_musicxml(data, silben, BPM, str(tmp_path / "vocals.xml"), 0,
                                                  neutrino_score.options(s))
        wav = str(tmp_path / "vocals.wav")
        singing._neutrino(s, xml, wav, str(root), str(root / "model" / "MERROW"), 0,
                          lines=teilsingen.Lines(data, silben, 0))
        return sf.read(wav, dtype="float32")[0]
    return sing, gain, scores, settings


def test_a_changed_phrase_is_sung_alone_and_spliced_into_the_last_take(active, sung):
    sing, gain, scores, _ = sung
    before = sing(*_song())
    assert len(scores) == 1 and len(scores[0]) == 16
    gain[0] = 0.5
    after = sing(*_song({2: 2}))
    # NEUTRINO sang nur die dritte Phrase: vier Töne, zwei Halbtöne höher
    assert scores[1] == [62, 64, 66, 67]
    assert teilsingen.LAST["phrases"] == 1 and teilsingen.LAST["total"] == 4
    rate = 48000
    assert len(after) == len(before)
    # vor und nach der Stelle (Schnitte in der Mitte der Pausen, höchstens 0,5 s vor und nach ihr) die alte Aufnahme
    assert np.allclose(after[:int(7.4 * rate)], before[:int(7.4 * rate)], atol=1e-4)
    assert np.allclose(after[int(10.6 * rate):], before[int(10.6 * rate):], atol=1e-4)
    # in der Stelle die neue, leisere
    assert np.max(np.abs(after[int(7.6 * rate):int(10.4 * rate)])) == pytest.approx(0.1, abs=0.01)


def test_a_vanished_phrase_becomes_silent(active, sung, tmp_path):
    sing, _, scores, _ = sung
    data, silben = _song()
    sing(data, silben)
    # die vierte Phrase wird Pause: gleiche Länge. Nur die dritte singt neu (nach ihr ist jetzt länger Pause, das
    # kann ihr Atemzeichen ändern), die vierte wird still
    data = data[:15] + [(None, 4), (None, 4)]
    after = sing(data, silben[:12])
    assert scores[1] == [60, 62, 64, 65]
    assert not np.any(after[int(12.6 * 48000):int(14.4 * 48000)])
    assert np.max(np.abs(after[:int(5 * 48000)])) > 0.15


def test_too_much_changed_another_tempo_or_length_sings_everything(active, sung):
    sing, _, scores, settings = sung
    sing(*_song())
    sing(*_song({0: 1, 1: 1, 2: 1}))                       # drei von vier Phrasen: mehr als MAX_SHARE
    assert len(scores[-1]) == 16
    sing(*_song({0: 1, 1: 1, 2: 1}, phrases=5))             # länger
    assert len(scores[-1]) == 20


def test_switched_off_neutrino_sings_everything_again(active, sung):
    sing, _, scores, settings = sung
    sing(*_song())
    sing(*_song({1: 3}))
    assert len(scores[-1]) == 4
    # ohne den Schalter gilt die zusammengesetzte Aufnahme nicht: NEUTRINO singt den ganzen Song
    off = settings.with_updates(partial_resing=False)
    sing(*_song({1: 3}), s=off)
    assert len(scores) == 3 and len(scores[-1]) == 16
    # die ganz gesungene Aufnahme gilt wieder für beide
    sing(*_song({1: 3}))
    assert len(scores) == 3
    assert "partial_resing" in singing.VOCAL_FIELDS


def test_pruning_keeps_the_index_of_the_takes_that_stay(active, sung, tmp_path):
    sing, _, _, _ = sung
    singing._takes_used.clear()
    sing(*_song())
    folder = tmp_path / singing.TAKE_CACHE
    assert (folder / teilsingen.INDEX).exists()
    singing._prune_takes(str(tmp_path))
    assert (folder / teilsingen.INDEX).exists() and len(list(folder.glob("*.flac"))) == 1
    singing._takes_used.clear()                               # der nächste Lauf brauchte die Aufnahme nicht
    singing._prune_takes(str(tmp_path))
    assert not folder.exists()


def test_the_plan_cuts_in_the_middle_of_the_pauses():
    old = [(0.0, 3.0, "a"), (4.0, 6.0, "b"), (8.0, 9.0, "c"), (20.0, 22.0, "d")]
    new = [teilsingen.Phrase(0.0, 3.0, "a", (0, 1)), teilsingen.Phrase(4.0, 6.0, "b2", (2, 3)),
           teilsingen.Phrase(8.0, 9.0, "c", (4,)), teilsingen.Phrase(20.0, 22.0, "d", (5, 6))]
    region, = teilsingen.plan(old, new, 30.0)
    assert region.keep == {2, 3}
    assert (region.cut_a, region.cut_b) == (3.5, 6.5)
    # zwei nahe Stellen werden eine, die unveränderte Phrase dazwischen singt mit; eine verschwundene wird still
    new[3] = teilsingen.Phrase(10.0, 11.0, "e", (5,))
    near, gone = teilsingen.plan(old, new, 30.0)
    assert near.keep == {2, 3, 4, 5} and (near.cut_a, near.cut_b) == (3.5, 11.5)
    assert gone.keep == set() and (gone.cut_a, gone.cut_b) == (19.5, 22.5)
    assert teilsingen.plan(old, [teilsingen.Phrase(s, e, sig, (k,)) for k, (s, e, sig) in enumerate(old)], 30.0) \
        is None


def test_every_neutrino_line_knows_its_notes(active, neutrino_attrappe, tmp_path, monkeypatch):
    """Die Hauptstimme gibt ihre Noten an _neutrino weiter: nach einer Änderung singt sie nur die geänderte Phrase."""
    root, _ = neutrino_attrappe
    seen = []
    original = singing._neutrino
    monkeypatch.setattr(singing, "_neutrino", lambda *a, **k: (seen.append(k.get("lines") or a[7]),
                                                              original(*a, **k))[1])
    settings = SongSettings().with_updates(bpm=BPM, output_ordner=str(tmp_path), vocal_takes=1, reuse_steps=True)
    data, silben = _song()
    xml = vocal_synthesizer.erstelle_musicxml(data, silben, BPM, str(tmp_path / "vocals.xml"),
                                              vocal_synthesizer.stimmlage("MERROW")[2], neutrino_score.options(settings))
    singing._neutrino_lead(settings, data, xml, str(tmp_path / "vocals.wav"), str(root), "MERROW", silben=silben)
    assert seen and seen[0].data == data and seen[0].transpose == vocal_synthesizer.stimmlage("MERROW")[2]
    assert os.path.exists(tmp_path / singing.TAKE_CACHE / teilsingen.INDEX)
