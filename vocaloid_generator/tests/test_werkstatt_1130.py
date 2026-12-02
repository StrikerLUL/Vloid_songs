# test_werkstatt_1130.py – Die Song-Werkstatt (1.13.0): Parts, Text je Part, Umbau, Besetzung, Skizzen, Entwürfe
import os

import numpy as np
import pretty_midi
import pytest
import soundfile as sf

import spannung
import werkstatt as ws
from settings import SongSettings

LYRICS = ("Titel: Regen\n\n[Verse]\nあめのまち\n> Regenstadt\n\n[Pre-Chorus]\nらりるれろ\n\n[Chorus]\nかきくけこ\n\n"
          "[Verse 2]\nさしすせそ\n\n[Bridge]\nまみむめも\n")


def song(tmp_path=None, **extra) -> SongSettings:
    out = {"output_ordner": str(tmp_path / "out")} if tmp_path is not None else {}
    if tmp_path is not None:
        os.makedirs(out["output_ordner"], exist_ok=True)
    return SongSettings(**{"seed": 4242, "lyrics": LYRICS, "numbered_lyrics": True, **out, **extra})


# ── Parts und Text ────────────────────────────────────────────────────────────────────────────────────────────────
def test_parts_count_occurrences_and_get_german_names():
    s = song()
    assert [p.key for p in ws.parts(s)][:5] == ["Intro#1", "Verse#1", "PreChorus#1", "Chorus#1", "Verse#2"]
    names = ws.names(s)
    assert names["Verse#2"] == "Strophe 2" and names["Bridge#1"] == "Bridge" and names["Chorus#3"] == "Refrain 3"
    assert ws.clock(ws.duration(s)) == ws.clock(sum(ws.seconds_of(s, k) for k in s.active_sections))


def test_text_of_a_part_can_be_read_written_and_removed():
    assert ws.part_text(LYRICS, "Verse", 2) == ("さしすせそ", True)
    assert ws.part_text(LYRICS, "Chorus", 2) == ("かきくけこ", False)        # singt den Text des ersten Refrains
    order = SongSettings().active_sections
    with_pre = ws.with_part_text(LYRICS, "PreChorus", 2, "たちつてと", order)
    blocks = [b.key for b in ws.split_blocks(with_pre)[1:]]
    assert blocks == ["Verse#1", "PreChorus#1", "Chorus#1", "Verse#2", "PreChorus#2", "Bridge#1"]
    assert ws.part_text(with_pre, "PreChorus", 2) == ("たちつてと", True)
    replaced = ws.with_part_text(with_pre, "Verse", 1, "あいうえお\n> neu", order)
    assert ws.part_text(replaced, "Verse", 1) == ("あいうえお\n> neu", True)
    removed = ws.with_part_text(replaced, "Verse", 2, "", order)
    assert ws.part_text(removed, "Verse", 2) == ("あいうえお\n> neu", False)
    assert ws.title_of(removed) == "Regen"
    renamed = ws.with_title(removed, "Neuer Name")
    assert ws.title_of(renamed) == "Neuer Name" and renamed.count("Titel:") == 1
    assert "Titel:" not in ws.with_title(renamed, "")


def test_a_new_text_block_lands_where_the_part_is_in_the_song():
    order = ["Intro", "Verse", "Chorus", "Bridge", "Chorus"]
    text = ws.with_part_text("[Verse]\nあ\n\n[Bridge]\nい\n", "Chorus", 1, "う", order)
    assert [b.key for b in ws.split_blocks(text)[1:]] == ["Verse#1", "Chorus#1", "Bridge#1"]


# ── Umbauen ───────────────────────────────────────────────────────────────────────────────────────────────────────
def test_moving_a_part_takes_its_text_energy_lineup_and_note_along():
    s = song(tension={"Verse#2": 0.2}, part_instruments={"Verse#1": ["piano"]})
    updates, notes = ws.rearranged(s, ws.removed(s, 1), {"Verse#1": "erste", "Verse#2": "zweite"})
    assert updates["active_sections"][:3] == ["Intro", "PreChorus", "Chorus"]
    assert updates["tension"] == {"Verse#1": 0.2}                # die zweite Strophe ist jetzt die erste
    assert updates["part_instruments"] == {}                     # die Besetzung ging mit der gelöschten Strophe
    assert notes == {"Verse#1": "zweite"}
    assert ws.part_text(updates["lyrics"], "Verse", 1) == ("さしすせそ", True)
    assert ws.title_of(updates["lyrics"]) == "Regen"
    moved, _ = ws.rearranged(s, ws.moved(s, 4, -1))
    assert moved["active_sections"][3:5] == ["Verse", "Chorus"]
    assert moved["part_instruments"] == {"Verse#1": ["piano"]}


def test_doubling_inserting_and_templates_keep_what_exists():
    s = song()
    doubled, _ = ws.rearranged(s, ws.doubled(s, 7))
    assert doubled["active_sections"][7:9] == ["Bridge", "Bridge"]
    assert ws.part_text(doubled["lyrics"], "Bridge", 2) == ("まみむめも", False)
    inserted, _ = ws.rearranged(s, ws.inserted(s, "Solo", ws.insert_at(s)))
    assert inserted["active_sections"][-2:] == ["Solo", "Outro"]
    short, _ = ws.rearranged(s, ws.from_template(s, ws.STRUCTURES["Kurz"]))
    assert short["active_sections"] == ws.STRUCTURES["Kurz"]
    assert ws.part_text(short["lyrics"], "Verse", 1)[0] == "あめのまち\n> Regenstadt"
    assert ws.part_text(short["lyrics"], "Verse", 2) == ("", False) or "さしすせそ" not in short["lyrics"]
    with pytest.raises(ValueError):
        ws.rearranged(s, [])


# ── Besetzung, Akkorde, Sperren ───────────────────────────────────────────────────────────────────────────────────
def test_lineups_of_the_simple_workshop():
    playing = ["piano", "bass", "guitar", "perc", "drums"]
    used = playing + ["strings", "melody"]
    assert ws.lineup("stil", playing, used) is None
    assert ws.lineup("schlank", playing, used) == ["piano", "bass", "drums"]
    assert ws.lineup("ohne_drums", playing, used) == ["piano", "bass", "guitar"]
    assert ws.lineup("begleitung", playing, used) == ["piano"]
    assert ws.lineup("a_cappella", playing, used) == []
    assert "melody" not in ws.lineup("voll", playing, used, sung=True)
    s = song()
    assert ws.with_instruments(s, "Chorus#2", ["drums", "piano"]) == {"Chorus#2": ["piano", "drums"]}
    s.part_instruments = {"Chorus#2": ["piano"]}
    assert ws.with_instruments(s, "Chorus#2", None) == {}


def test_part_instruments_are_checked_by_the_settings():
    s = SongSettings(part_instruments={"Verse": ["drums", "unknown", "piano"], "Nope#1": ["piano"]})
    assert s.part_instruments == {"Verse#1": ["piano", "drums"]}


def test_chords_are_named_in_the_key_and_moved_between_major_and_minor():
    assert ws.chord_names("IV | V | iii | vi", "F", "major") == "B♭ | C | Am | Dm"
    choices = ws.chord_choices(song(key="A", scale="minor"), "Verse")
    assert choices and all(" | " in named or named for _, named in choices)
    major = SongSettings(key="D", scale="major")
    minor = SongSettings(key="A", scale="minor")
    assert ws.shift_between(major, minor) == -2                   # D-Dur nach a-Moll wie nach C-Dur
    assert ws.moved_chords("IVmaj7 | V7 | iii7 | vi7", major, minor) == "Fmaj7 | G7 | Em7 | Am7"
    assert ws.moved_chords("IV | V", major, SongSettings(key="C", scale="major")) == "IV | V"


def test_rerolling_leaves_locked_kinds_alone():
    s = song()
    new = ws.reroll_unlocked(s, {"Chorus"}, ("melody", "drums"))
    assert "melody:Verse" in new.variations and "drums:Verse" in new.variations
    assert not any(key.endswith(":Chorus") for key in new.variations)
    assert "chords:Verse" not in ws.reroll_parts(song(custom_chords={"Verse": "I | IV"}), "Verse")
    assert "melody:Intro" not in ws.reroll_parts(s, "Intro") and "melody:Solo" in ws.reroll_parts(s, "Solo")


def test_rerolling_keeps_edited_notes_only_inside_locked_parts():
    s = song(melody_edits={"10": 70, "60": 64})            # Schlag → Tonhöhe
    new = ws.reroll_unlocked(s, set(), ("melody",), keep=[(48.0, 72.0)])
    assert new.melody_edits == {"60": 64}


# ── Rückgängig, Entwürfe, Neu anfangen ────────────────────────────────────────────────────────────────────────────
def test_undo_restores_into_the_same_object():
    s = song()
    channels, drums = s.channels, s.channels["drums"].volume
    undo = ws.Rueckgaengig(most=2)
    for label in ("a", "b", "c"):
        undo.push(s, label)
    assert len(undo) == 2 and undo.last == "c"
    s.lyrics, s.channels["drums"].volume = "", 0.1
    label, data = undo.pop()
    ws.restore(s, data)
    assert label == "c" and s.lyrics == LYRICS and s.channels is channels and s.channels["drums"].volume == drums


def test_drafts_keep_the_song_but_not_the_paths(tmp_path):
    s = song(tmp_path, part_instruments={"Verse#1": ["piano"]}, custom_chords={"Chorus": "I | V"})
    meta = ws.Werkstatt(step=3, selected=2, locked=["Chorus"], notes={"Verse#1": "leiser"}, idea="Regen")
    name = ws.save("Mein: Song?", s, meta)
    assert name == "Mein Song" and ws.draft_names() == ["Mein Song"]
    elsewhere = SongSettings(output_ordner="/somewhere/else")
    loaded, loaded_meta = ws.load(name, elsewhere)
    assert loaded.seed == 4242 and loaded.part_instruments == {"Verse#1": ["piano"]}
    assert loaded.custom_chords == {"Chorus": "I | V"} and loaded.output_ordner == "/somewhere/else"
    assert loaded_meta.locked == ["Chorus"] and loaded_meta.notes == {"Verse#1": "leiser"} and loaded_meta.step == 3
    ws.remember(loaded_meta)
    assert ws.last().idea == "Regen"
    ws.delete(name)
    assert ws.draft_names() == []
    with pytest.raises(ValueError):
        ws.save("  ", s, meta)


def test_starting_over_keeps_style_and_voice_but_clears_the_song():
    s = song(variations={"melody:Chorus": 2}, part_instruments={"Verse#1": ["piano"]}, tension={"Verse#1": 0.2})
    updates = ws.fresh(s)
    assert updates["seed"] != s.seed and updates["lyrics"] == "" and updates["variations"] == {}
    assert updates["part_instruments"] == {} and updates["tension"] == {}
    assert "style" not in updates and "singer" not in updates


def test_hints_say_what_is_missing():
    s = song(lyrics="[Verse]\nあめのまち\n", active_sections=["Verse", "Verse", "Bridge"])
    texts = [h.text for h in ws.hinweise(s)]
    assert any("keinen Namen" in t for t in texts)
    assert any("keinen Refrain" in t for t in texts)
    assert any("Bridge hat keinen Text" in t for t in texts)
    assert any("kurz" in t for t in texts)
    assert {h.step for h in ws.hinweise(s)} <= set(ws.STEP_KEYS)


def test_parts_can_take_text_energy_and_lineup_from_another_draft():
    source = song(part_instruments={"Chorus#1": ["piano", "bass"]}, tension={"Chorus#1": 0.3})
    target = SongSettings(lyrics="[Verse]\nあ\n")
    updates, notes = ws.take_part(target, source, "Chorus#1", "Verse#2", {"text", "energy", "instruments"})
    assert notes == []
    assert updates["numbered_lyrics"] is True
    assert ws.part_text(updates["lyrics"], "Verse", 2) == ("かきくけこ", True)
    assert updates["tension"] == {"Verse#2": 0.3}
    assert updates["part_instruments"] == {"Verse#2": ["piano", "bass"]}


# ── Komponieren und Skizzen (echtes compose, ohne Gesang) ─────────────────────────────────────────────────────────
@pytest.fixture(scope="module")
def chosen_analysis(tmp_path_factory):
    folder = tmp_path_factory.mktemp("werkstatt")
    s = SongSettings(seed=4242, output_ordner=str(folder),
                     part_instruments={"Verse#1": ["piano", "bass"], "Chorus#2": ["piano", "bass", "drums", "choir"]})
    return ws.analyse(s, str(folder))


def test_a_part_with_its_own_lineup_plays_only_those_instruments(chosen_analysis):
    assert chosen_analysis.part("Verse#1").playing == ["piano", "bass"]
    assert chosen_analysis.part("Chorus#2").playing == ["piano", "bass", "choir", "drums"]   # der Chor kommt dazu
    assert "drums" in chosen_analysis.part("Verse#2").playing                               # der Rest bleibt


def test_the_analysis_knows_parts_the_app_inserts(chosen_analysis):
    keys = [p.key for p in chosen_analysis.parts]
    assert "Interlude#1" in keys and chosen_analysis.part("Interlude#1").index is None
    verse = chosen_analysis.part("Verse#1")
    assert verse.index == 1 and verse.chords and verse.progression and verse.highest > verse.lowest > 0
    assert chosen_analysis.length == pytest.approx(chosen_analysis.parts[-1].end)


def test_a_sketch_of_one_part_is_as_long_as_the_part(tmp_path):
    s = song(tmp_path)
    path, analysis = ws.skizze(s, "Chorus#1", ws.work_folder(s, "test"))
    data, rate = sf.read(path, always_2d=True)
    chorus = analysis.part("Chorus#1")
    assert data.shape[0] / rate == pytest.approx(chorus.seconds + ws.SKETCH_TAIL, abs=0.05)
    assert 0.3 < np.max(np.abs(data)) <= 0.9
    with pytest.raises(ValueError):
        ws.skizze(s, "Solo#1")


def test_variants_of_a_part_come_with_what_takes_them(tmp_path):
    s = song(tmp_path)
    found = ws.varianten(s, "drums", "Verse#2", count=2)
    assert [v.label for v in found] == ["jetzt", "A", "B"]
    assert found[0].updates == {} and found[1].updates["variations"] == {"drums:Verse": 1}
    assert found[2].updates["variations"] == {"drums:Verse": 2}
    assert len({os.path.dirname(v.path) for v in found}) == 3
    with pytest.raises(ValueError):
        ws.varianten(song(tmp_path, custom_chords={"Verse": "I | IV"}), "chords", "Verse#1")


def test_a_melody_taken_from_a_draft_lands_in_the_key_of_the_song(tmp_path):
    source = SongSettings(seed=777, key="D", scale="major", lyrics="[Chorus]\nきみのこえがきこえる\n")
    target = SongSettings(seed=4242, key="A", scale="minor")
    updates, notes = ws.take_part(target, source, "Chorus#1", "Verse#1", {"melody", "chords"}, str(tmp_path))
    assert updates["melody_midi_section"] == "Verse" and os.path.exists(updates["melody_midi"])
    assert " | " in updates["custom_chords"]["Verse"]
    assert any("Paralleltonart" in n for n in notes)
    notes_ = pretty_midi.PrettyMIDI(updates["melody_midi"]).instruments[0].notes
    assert notes_ and notes_[0].start >= 0


def test_stamping_a_part_key_matches_the_tension_curve():
    assert ws.Part(0, "Chorus", 2).key == spannung.key("Chorus", 2) == "Chorus#2"
