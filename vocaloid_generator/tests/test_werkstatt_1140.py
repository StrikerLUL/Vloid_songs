# test_werkstatt_1140.py – Die Werkstatt fragt (1.14.0): was jede Antwort einstellt, Aufbau aus Antworten, Duell
import pytest

import spannung
import werkstatt as ws
import werkstatt_fragen as wf
from preset_manager import PRESETS
from settings import SongSettings
from test_werkstatt_1130 import song

SINGERS = ("MERROW", "NAKUMO", "ITAKO")


def apply(s, meta, frage, key, part=None, own=""):
    found = wf.beantworten(frage, wf.Lage(s, meta, part, None, SINGERS), key, own)
    wf.einsetzen(s, found.updates)
    for name, value in found.meta.items():
        setattr(meta, name, value)
    return found


def answer_everything(s, meta, profi=True):
    """Jede Frage jedes Schritts mit der empfohlenen Antwort, wie „Entscheide du“."""
    for step in ws.STEP_KEYS:
        for part in (ws.parts(s) if step == "parts" else [None]):
            for frage in wf.fragen(step, wf.Lage(s, meta, part, None, SINGERS), profi):
                lage = wf.Lage(s, meta, part, None, SINGERS)
                key, reason = wf.entscheide(frage, lage)
                assert key in [a.key for a in frage.answers(lage)] and reason
                found = apply(s, meta, frage, key, part)
                assert found.says or frage.duel, frage.key


@pytest.mark.parametrize("profi", [False, True])
def test_every_question_can_be_answered_with_its_recommendation(profi):
    s, meta = SongSettings(seed=77), ws.Werkstatt()
    answer_everything(s, meta, profi)
    done, total = wf.fortschritt(s, meta, SINGERS, profi)
    assert done == total > 40 and wf.next_open(s, meta, SINGERS, profi) is None
    assert ws.title_of(s.lyrics) and ws.part_text(s.lyrics, "Verse", 1)[1] and s.master_lufs == -14.0
    SongSettings.model_validate(s.model_dump())                         # alles, was eingestellt wurde, ist gültig
    if not profi:
        assert not any(k.endswith("part.rhythmus") or k.startswith("gesang.atmen") for k in meta.antworten)


def test_every_answer_of_every_question_works():
    s, meta = SongSettings(seed=78), ws.Werkstatt()
    for frage in wf.FRAGEN:
        part = next((p for p in ws.parts(s) if frage.when(wf.Lage(s, meta, p, None, SINGERS))), None) \
            if frage.step == "parts" else None
        if frage.step == "parts" and part is None:
            continue
        for a in frage.answers(wf.Lage(s, meta, part, None, SINGERS)):
            copy, copy_meta = s.model_copy(deep=True), meta.model_copy(deep=True)
            found = apply(copy, copy_meta, frage, a.key, part)
            assert copy_meta.antworten[wf.record_key(frage.key, wf.Lage(copy, copy_meta, part))]["key"] == a.key
            SongSettings.model_validate(copy.model_dump()), found


def test_an_own_idea_finds_its_theme_and_an_own_hook_must_be_japanese():
    assert wf.guess_theme("Wir tanzen am Strand, über uns ein Feuerwerk") == "sommer"
    assert wf.guess_theme("Ich warte auf eine Nachricht von dir am Handy") == "online"
    assert wf.guess_theme("Ein Hund") is None
    s, meta = song(), ws.Werkstatt(theme="liebe")
    found = apply(s, meta, wf.BY_KEY["idee.thema"], wf.OWN, own="Erster Schnee im Dezember")
    assert meta.theme == "winter" and meta.idea == "Erster Schnee im Dezember" and "Winter" in found.says
    with pytest.raises(ValueError):
        apply(s, meta, wf.BY_KEY["idee.hook"], wf.OWN, own="Hund")
    apply(s, meta, wf.BY_KEY["idee.hook"], wf.OWN, own="雪")
    assert meta.hook == "雪"
    assert wf.title_ideas(s, meta)[0] == "雪"                         # ein eigenes Wort heißt auf Deutsch wie es ist


def test_styles_are_suggested_for_the_place_and_the_feeling():
    s, meta = song(), ws.Werkstatt()
    apply(s, meta, wf.BY_KEY["idee.gefuehl"], "traurig")
    apply(s, meta, wf.BY_KEY["stil.ort"], "kopfhoerer")
    lage = wf.Lage(s, meta)
    assert wf.style_shortlist(lage)[:2] == ["Lo-Fi", "Ballade"]
    assert len(wf.BY_KEY["stil.stil"].answers(wf.Lage(s, meta, alle=True))) == 13
    apply(s, meta, wf.BY_KEY["stil.stil"], "Ballade")
    assert (s.style, s.bpm, s.key, s.scale) == ("Ballade", 80, "G", "major")
    assert s.channels["strings"].volume == PRESETS["Ballade"]["volumes"]["strings"]
    assert wf.tempo_choices(s) == {"ruhiger": 68, "typisch": 80, "treibender": 88}
    assert wf.entscheide(wf.BY_KEY["stil.farbe"], wf.Lage(s, meta))[0] == "minor"   # traurig → Moll
    s.bpm = 97
    assert "so" in [a.key for a in wf.BY_KEY["stil.tempo"].answers(wf.Lage(s, meta))]


def test_start_peak_and_end_reshape_the_structure():
    standard = ws.STRUCTURES["Standard"]
    assert wf.start_order(standard, "gesang")[0] == 1
    refrain = wf.start_order(standard, "refrain")
    assert [standard[i] for i in refrain[:2]] == ["Chorus", "Verse"]
    again = [standard[i] for i in refrain]
    assert [again[i] for i in wf.start_order(again, "refrain")] == again        # zweimal wirkt wie einmal
    lang = ws.STRUCTURES["Lang"]
    solo = [lang[i] if isinstance(i, int) else i for i in wf.peak_order(lang, "solo")]
    assert solo[-5:] == ["Chorus", "Solo", "Chorus", "Chorus", "Outro"]
    assert "Bridge" not in solo and "Drop" not in solo
    ends = {c: [standard[i] if isinstance(i, int) else i for i in wf.end_order(standard, c)] for c in wf.ENDS}
    assert ends["outro"] == standard and ends["knapp"] == standard[:-1]
    assert ends["doppelt"][-2:] == ["Chorus", "Chorus"] and "Outro" not in ends["doppelt"]


def test_structure_answers_work_together_in_any_order():
    results = []
    for order in (("aufbau.laenge", "aufbau.anfang", "aufbau.hoehepunkt", "aufbau.ende"),
                  ("aufbau.ende", "aufbau.hoehepunkt", "aufbau.anfang", "aufbau.laenge")):
        s, meta = song(), ws.Werkstatt()
        chosen = {"aufbau.laenge": "kurz", "aufbau.anfang": "gesang", "aufbau.hoehepunkt": "drop",
                  "aufbau.ende": "doppelt"}
        for key in order:
            apply(s, meta, wf.BY_KEY[key], chosen[key])
        results.append(list(s.active_sections))
    assert results[0] == results[1] == ["Verse", "PreChorus", "Drop", "Chorus", "Chorus"]


def test_a_quiet_moment_is_a_nearly_silent_bridge_and_leaves_again():
    s, meta = song(), ws.Werkstatt()
    apply(s, meta, wf.BY_KEY["aufbau.laenge"], "normal")
    apply(s, meta, wf.BY_KEY["aufbau.hoehepunkt"], "ruhig")
    assert s.tension["Bridge#1"] == wf.QUIET_PEAK < spannung.BREAKDOWN_BELOW
    apply(s, meta, wf.BY_KEY["aufbau.ende"], "knapp")                  # bleibt, wenn eine andere Antwort umbaut
    assert s.tension["Bridge#1"] == wf.QUIET_PEAK
    apply(s, meta, wf.BY_KEY["aufbau.hoehepunkt"], "bridge")
    assert "Bridge#1" not in s.tension


def test_text_survives_rebuilding_and_part_answers_move_with_their_part():
    s, meta = song(active_sections=["Verse", "Chorus", "Verse", "Chorus"]), ws.Werkstatt()
    second = ws.parts(s)[3]
    apply(s, meta, wf.BY_KEY["part.gefuehl"], "ganz_ruhig", second)
    assert s.tension["Chorus#2"] == 0.2 and "Chorus#2/part.gefuehl" in meta.antworten
    apply(s, meta, wf.BY_KEY["aufbau.anfang"], "refrain")              # ein Refrain vorneweg: die anderen rücken
    assert s.active_sections == ["Chorus", "Verse", "Chorus", "Verse", "Chorus"]
    assert s.tension["Chorus#3"] == 0.2 and "Chorus#3/part.gefuehl" in meta.antworten
    assert "Chorus#2/part.gefuehl" not in meta.antworten
    assert ws.part_text(s.lyrics, "Verse", 1)[0].startswith("あめのまち")
    fewer = ws.removed(s, 0)                                            # von Hand: den ersten Refrain löschen
    assert set(wf.after_rebuild(s, fewer, meta)) == {"aufbau.anfang", "Chorus#2/part.gefuehl"}


def test_part_questions_fit_the_part():
    s, meta = song(active_sections=["Intro", "Verse", "Chorus", "Verse", "Chorus", "Solo", "Outro"]), ws.Werkstatt()
    asked = {p.key: [f.key for f in wf.fragen("parts", wf.Lage(s, meta, p), profi=False)] for p in ws.parts(s)}
    assert asked["Intro#1"] == ["part.gefuehl", "part.besetzung"]
    assert asked["Verse#1"] == ["part.gefuehl", "part.besetzung", "part.text", "part.melodie", "part.akkorde"]
    assert asked["Verse#2"] == ["part.gefuehl", "part.besetzung", "part.text"]    # Melodie gilt für alle Strophen
    assert asked["Solo#1"] == ["part.gefuehl", "part.besetzung", "part.melodie"]
    chorus2 = ws.parts(s)[4]
    assert wf.entscheide(wf.BY_KEY["part.text"], wf.Lage(s, meta, chorus2))[0] == "wie_erster"
    lineups = [a.key for a in wf.BY_KEY["part.besetzung"].answers(wf.Lage(s, meta, ws.parts(s)[0]))]
    assert "a_cappella" not in lineups                                  # ein Intro ohne alles wäre still


def test_mix_answers_start_from_the_style():
    s, meta = song(style="Rock"), ws.Werkstatt()
    rock = PRESETS["Rock"]["volumes"]
    s.channels["vocals"].volume = 0.3
    apply(s, meta, wf.BY_KEY["mix.vorne"], "ausgewogen")
    assert s.channels["vocals"].volume == rock["vocals"]
    apply(s, meta, wf.BY_KEY["mix.bass"], "dezent")
    assert s.channels["bass"].volume == round(rock["bass"] * 0.75, 2)
    apply(s, meta, wf.BY_KEY["mix.wo"], "club")
    assert s.master_lufs == -9.0


def test_a_duel_keeps_the_better_version_until_one_is_left():
    duel = wf.Duell(["jetzt", "A", "B", "C"])
    assert duel.pair() == ("jetzt", "A") and duel.rounds == 3
    duel.pick("jetzt")
    assert duel.pair() == ("jetzt", "B")
    with pytest.raises(ValueError):
        duel.pick("C")
    duel.pick("B")
    duel.pick("B")
    assert duel.done and duel.champion == "B" and duel.pair() is None


def test_answers_go_into_the_blueprint_and_starting_over_keeps_sound_answers():
    s, meta = song(), ws.Werkstatt()
    apply(s, meta, wf.BY_KEY["idee.gefuehl"], "verliebt")
    apply(s, meta, wf.BY_KEY["stil.ort"], "konzert")
    apply(s, meta, wf.BY_KEY["mix.wo"], "apple")
    ws.save("Antworten", s, meta)
    _, loaded = ws.load("Antworten", SongSettings())
    assert loaded.antworten == meta.antworten
    assert set(wf.after_fresh(meta)) == {"stil.ort", "mix.wo"}


def test_undo_brings_back_the_answers_too():
    s, meta = song(), ws.Werkstatt()
    undo = ws.Rueckgaengig()
    undo.push(s, "Antwort: Gefühl", meta)
    apply(s, meta, wf.BY_KEY["idee.gefuehl"], "kraftvoll")
    label, data = undo.pop()
    ws.restore(s, data)
    old = ws.Werkstatt.model_validate(data[ws.META_KEY])
    assert s.mood == 0.5 and old.antworten == {} and meta.antworten


def test_the_profile_names_the_song():
    s, meta = song(style="Lo-Fi", bpm=82), ws.Werkstatt(theme="nacht")
    apply(s, meta, wf.BY_KEY["idee.gefuehl"], "traurig")
    found = dict((name, value) for name, value, _ in wf.steckbrief(s, meta))
    assert found["Name"] == "Regen" and found["Thema"] == "Stadt bei Nacht und Regen"
    assert found["Gefühl"] == "traurig" and found["Tempo"] == "82 BPM" and found["Stil"] == "Lo-Fi"
