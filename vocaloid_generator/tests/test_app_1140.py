# test_app_1140.py – Die Werkstatt fragt (1.14.0): eine Frage nach der anderen, je Part, Duell der Fassungen
#
# Skizzen, Analyse und Varianten sind ersetzt (wie in test_app_1130); gesungen wird nie.
import pytest_asyncio
from nicegui.testing.user_simulation import user_simulation

import werkstatt as ws
import werkstatt_fragen as wf
from gui import page
from preset_manager import PRESETS
from test_app import fake_generation  # noqa: F401 – das Fixture gilt so auch hier
from test_app_160 import marked, settings_for, until
from test_app_1130 import captured, fake_workshop, go_to  # noqa: F401 – Fixtures


@pytest_asyncio.fixture
async def user(tmp_path, captured, fake_workshop):  # noqa: F811
    settings_for(tmp_path, lyrics="").save()
    async with user_simulation(root=page.build) as user:
        yield user


async def see(user, **what) -> None:
    """Wie should_see, wartet aber bis 5 s: Duell, Hörprobe und Analyse laufen im Hintergrund, auf Windows langsamer."""
    await user.should_see(retries=50, **what)


async def open_workshop(user) -> None:
    await user.open("/")
    user.find(marker="tab-Werkstatt").click()
    await see(user, marker="ws-question-text")


async def click(user, marker: str) -> None:
    await see(user, marker=marker)
    user.find(marker=marker).click()


def answer_of(key: str) -> str:
    return ws.last().antworten.get(key, {}).get("key", "")


async def test_the_idea_is_asked_one_question_at_a_time(user, captured):  # noqa: F811
    await open_workshop(user)
    s = captured["s"]
    await see(user, marker="ws-question-text", content="Worum soll dein Song gehen?")
    await see(user, marker="ws-question-count", content="Frage 1 von 4")
    await click(user, "ws-answer-sommer")
    await see(user, marker="ws-question-text", content="Wie soll man sich nach dem Song fühlen?")
    await see(user, marker="ws-said", content="Sommer und Feuerwerk")
    assert ws.last().theme == "sommer"
    await click(user, "ws-answer-traurig")
    await until(lambda: s.mood == 0.25 and ws.last().text_mood == "traurig")
    await see(user, marker="ws-question-text", content="Welches Wort")
    await click(user, "ws-decide")                                      # „Entscheide du“
    await see(user, marker="ws-said", content="Ich habe")
    assert ws.last().hook == "花火"
    await see(user, marker="ws-question-text", content="Wie soll der Song heißen?")
    user.find(marker="ws-free").elements.pop().set_value("Sommerregen")
    await click(user, "ws-free-ok")
    await see(user, marker="ws-summary-card")
    assert ws.title_of(s.lyrics) == "Sommerregen"
    await see(user, marker="ws-summary-0", content="Sommer und Feuerwerk")
    await see(user, marker="ws-progress", content="4 von")
    await click(user, "ws-change-1")                                    # eine Antwort ändern
    await see(user, marker="ws-question-text", content="Wie soll man sich")
    await click(user, "ws-answer-aufgedreht")
    await until(lambda: s.mood == 0.8 and answer_of("idee.gefuehl") == "aufgedreht")
    await click(user, "ws-question-back")
    await see(user, marker="ws-question-text", content="Wie soll man sich")


async def test_an_own_idea_finds_the_theme_and_the_profile_shows_the_song(user, captured):  # noqa: F811
    await open_workshop(user)
    user.find(marker="ws-free").elements.pop().set_value("Ein Abend im Regen in Tokyo")
    await click(user, "ws-free-ok")
    await until(lambda: ws.last().theme == "nacht" and ws.last().idea == "Ein Abend im Regen in Tokyo")
    await see(user, marker="ws-profile-1", content="Stadt bei Nacht")
    await click(user, "ws-profile-3")                                   # „Stil: …“ führt zum Stil
    await see(user, marker="ws-step-title", content="Schritt 2 von 7")


async def test_style_questions_suggest_styles_with_a_preview(user, captured, fake_workshop):  # noqa: F811
    await open_workshop(user)
    s = captured["s"]
    await go_to(user, "stil")
    await click(user, "ws-answer-tanzen")
    await see(user, marker="ws-answer-Future_Bass")
    style = s.style
    await click(user, "ws-preview-0")                                   # Hörprobe, bevor man wählt
    await until(lambda: len(fake_workshop["skizze"]) == 1)
    heard, key = fake_workshop["skizze"][0]
    assert heard.style == "Future Bass" and key == "Chorus#1" and s.style == style
    await click(user, "ws-answer-Future_Bass")
    await until(lambda: s.style == "Future Bass" and s.bpm == PRESETS["Future Bass"]["bpm"])
    await click(user, "ws-answer-ruhiger")
    await until(lambda: s.bpm == round(PRESETS["Future Bass"]["bpm"] * 0.85))
    await click(user, "ws-answer-major")
    await see(user, marker="ws-summary-card")
    await until(lambda: s.scale == "major")
    await click(user, "ws-listen-now")                                  # so klingt es jetzt
    await until(lambda: len(fake_workshop["skizze"]) == 2)
    assert fake_workshop["skizze"][1][1] == "Chorus#1"
    user.find(marker="ws-undo").click()                                 # Rückgängig nimmt auch die Antwort zurück
    await until(lambda: s.bpm == round(PRESETS["Future Bass"]["bpm"] * 0.85) and "stil.farbe" not in
                ws.last().antworten)


async def test_structure_questions_shape_the_song_together(user, captured):  # noqa: F811
    await open_workshop(user)
    s = captured["s"]
    await go_to(user, "aufbau")
    await click(user, "ws-answer-kurz")
    await until(lambda: s.active_sections == ws.STRUCTURES["Kurz"])
    await click(user, "ws-answer-refrain")
    await until(lambda: s.active_sections == ["Chorus", "Verse", "PreChorus", "Chorus", "Outro"])
    await click(user, "ws-answer-ruhig")
    await until(lambda: s.active_sections == ["Chorus", "Verse", "PreChorus", "Bridge", "Chorus", "Outro"])
    assert s.tension["Bridge#1"] == wf.QUIET_PEAK
    await click(user, "ws-answer-doppelt")
    await until(lambda: s.active_sections[-3:] == ["Bridge", "Chorus", "Chorus"])
    await see(user, marker="ws-summary-card")
    await click(user, "ws-change-0")                                    # länger: der Rest bleibt, wie gewählt
    await click(user, "ws-answer-normal")
    await until(lambda: len(s.active_sections) > 7)
    assert s.active_sections[0] == "Chorus" and s.active_sections[-3:] == ["Bridge", "Chorus", "Chorus"]


async def test_each_part_is_asked_and_melodies_compete(user, captured, fake_workshop):  # noqa: F811
    await open_workshop(user)
    s = captured["s"]
    await go_to(user, "parts")
    await until(lambda: len(fake_workshop["analyse"]) == 1)
    await see(user, marker="ws-question-text", content="Wie soll sich Intro anfühlen?")
    await click(user, "ws-answer-ganz_ruhig")
    await until(lambda: s.tension.get("Intro#1") == 0.2)
    await click(user, "ws-answer-schlank")
    await until(lambda: "Intro#1" in s.part_instruments)
    await see(user, marker="ws-summary-card")                     # ein Intro hat keinen Text und keine Melodie
    await click(user, "ws-next-part-questions")
    await see(user, marker="ws-question-text", content="Wie soll sich Strophe 1 anfühlen?")
    await click(user, "ws-decide")
    await click(user, "ws-answer-stil")
    await see(user, marker="ws-question-text", content="Was soll in Strophe 1 gesungen werden?")
    await click(user, "ws-answer-vorschlag")
    await until(lambda: ws.part_text(s.lyrics, "Verse", 1)[1])
    await see(user, marker="ws-question-text", content="Welche Melodie")
    await click(user, "ws-duel-start")
    await see(user, marker="ws-duel-round", content="Runde 1 von 3")
    assert fake_workshop["varianten"][0][1:] == ("melody", "Verse#1")
    await click(user, "ws-duel-pick-A")
    await see(user, marker="ws-duel-round", content="Runde 2 von 3")
    await click(user, "ws-duel-pick-A")
    await see(user, marker="ws-duel-round", content="Runde 3 von 3")
    await click(user, "ws-duel-pick-C")
    await until(lambda: s.variations.get("melody:Verse") == 3)
    assert ws.last().antworten["Verse#1/part.melodie"]["label"] == "Fassung C"
    await see(user, marker="ws-question-text", content="Welche Akkorde")
    await click(user, "ws-duel-keep")
    await see(user, marker="ws-summary-card")
    assert [e.text for e in marked(user, "ws-summary-3")] == ["Fassung C"]


async def test_singing_and_mix_are_asked_too(user, captured):  # noqa: F811
    await open_workshop(user)
    s = captured["s"]
    await go_to(user, "gesang")
    await click(user, "ws-decide")
    await click(user, "ws-answer-dunkel")
    await until(lambda: s.style_shift == -2)
    await click(user, "ws-answer-gleich")
    await until(lambda: s.section_style is False)
    await click(user, "ws-answer-solo")
    await until(lambda: not s.harmonies and not s.final_choir)
    await go_to(user, "mix")
    vocals = PRESETS[s.style]["volumes"]["vocals"]
    await click(user, "ws-answer-band")
    await until(lambda: abs(s.channels["vocals"].volume - round(vocals - 0.25, 2)) < 1e-6)
    await click(user, "ws-answer-kraeftig")
    await until(lambda: s.channels["bass"].volume > PRESETS[s.style]["volumes"]["bass"])
    await click(user, "ws-answer-youtube")
    await until(lambda: s.master_lufs == -14.0)
    await see(user, marker="ws-summary-card")


async def test_questions_can_be_skipped_or_turned_off(user, captured):  # noqa: F811
    await open_workshop(user)
    s = captured["s"]
    await click(user, "ws-skip-questions")                              # gleich alle Regler
    await see(user, marker="ws-title")
    await click(user, "ws-back-to-questions")
    await see(user, marker="ws-question-text", content="Worum")
    user.find(marker="ws-fragen").elements.pop().set_value(False)
    await until(lambda: s.werkstatt_fragen is False)
    await until(lambda: not marked(user, "ws-question") and not marked(user, "ws-profile"))
    await see(user, marker="ws-title")
