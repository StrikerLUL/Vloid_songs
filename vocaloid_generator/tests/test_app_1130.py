# test_app_1130.py – Die Song-Werkstatt in der Oberfläche (1.13.0): Schritte, Aufbau, Part für Part, Entwürfe, Song
#
# Skizzen, Analyse und Varianten sind hier ersetzt (test_werkstatt_1130 prüft sie echt); gesungen wird nie. Die Fragen
# von 1.14.0 sind hier aus (test_app_1140 prüft sie): so sind die Regler gleich zu sehen.
import os

import numpy as np
import pytest
import pytest_asyncio
import soundfile as sf
from nicegui.testing.user_simulation import user_simulation

import werkstatt as ws
from gui import page
from gui import werkstatt as werkstatt_gui
from settings import INSTRUMENTS
from test_app import fake_generation  # noqa: F401 – das Fixture gilt so auch hier
from test_app_160 import marked, settings_for, until

PLAYING = ["piano", "bass", "guitar", "drums"]


def fake_analysis(settings, folder=None) -> ws.Analyse:
    infos, at, beats = [], 0.0, 0.0
    spb = 60.0 / settings.bpm
    for p in ws.parts(settings):
        seconds = ws.seconds_of(settings, p.kind)
        infos.append(ws.PartInfo(key=p.key, kind=p.kind, occurrence=p.occurrence, index=p.index, start=at,
                                 end=at + seconds, beats=(beats, beats + seconds / spb), energy=0.5, feel="",
                                 chords=["Am", "F", "G"], progression="i | bVI | bVII", playing=list(PLAYING),
                                 lowest=60, highest=72 if p.sung else 0))
        at, beats = at + seconds, beats + seconds / spb
    return ws.Analyse(seed=settings.seed, folder=folder or "", parts=infos, length=at,
                      used=[i for i in INSTRUMENTS if i in PLAYING + ["strings"]])


def write_wav(path) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sf.write(path, np.zeros((4410, 2), dtype=np.float32), 44100)
    return str(path)


@pytest.fixture
def fake_workshop(monkeypatch, tmp_path):
    """Analyse, Skizze und Varianten ohne Komponieren; merkt sich, was verlangt wurde."""
    asked = {"analyse": [], "skizze": [], "varianten": []}

    def analyse(settings, folder=None):
        asked["analyse"].append(settings)
        return fake_analysis(settings, folder)

    def skizze(settings, key=None, folder=None, progress=None):
        asked["skizze"].append((settings, key))
        return write_wav(tmp_path / "skizzen" / f"{key or 'song'}.wav"), fake_analysis(settings, folder)

    def varianten(settings, part, key, count=3, progress=None):
        asked["varianten"].append((settings, part, key))
        kind = key.partition("#")[0]
        return [ws.Variante("jetzt", write_wav(tmp_path / "v" / "jetzt.wav"), {})] + [
            ws.Variante(label, write_wav(tmp_path / "v" / f"{label}.wav"),
                        {"variations": {**settings.variations, f"{part}:{kind}": n}})
            for n, label in enumerate(ws.VARIANT_LABELS[:count], 1)]

    monkeypatch.setattr(ws, "analyse", analyse)
    monkeypatch.setattr(ws, "skizze", skizze)
    monkeypatch.setattr(ws, "varianten", varianten)
    return asked


@pytest.fixture
def captured(monkeypatch):
    """Die Einstellungen der Seite, so wie die Werkstatt sie bekommt."""
    found = {}
    original = werkstatt_gui.werkstatt_panel

    def spy(settings, tools):
        found["s"] = settings
        return original(settings, tools)
    monkeypatch.setattr(werkstatt_gui, "werkstatt_panel", spy)
    return found


@pytest_asyncio.fixture
async def user(tmp_path, captured, fake_workshop):
    settings_for(tmp_path, lyrics="", werkstatt_fragen=False).save()
    async with user_simulation(root=page.build) as user:
        yield user


@pytest_asyncio.fixture
async def simple_user(tmp_path, captured, fake_workshop):
    settings_for(tmp_path, simple_view=True, lyrics="", werkstatt_fragen=False).save()
    async with user_simulation(root=page.build) as user:
        yield user


async def open_workshop(user) -> None:
    await user.open("/")
    user.find(marker="tab-Werkstatt").click()
    await user.should_see(marker="ws-step-title")


async def go_to(user, step: str) -> None:
    user.find(marker=f"ws-step-{step}").click()
    await user.should_see(marker=f"ws-body-{step}")


async def test_the_workshop_is_in_both_views_and_reached_from_the_simple_one(simple_user):
    await simple_user.open("/")
    assert [e.visible for e in marked(simple_user, "tab-Werkstatt")] == [True]
    simple_user.find(marker="simple-werkstatt").click()
    await simple_user.should_see(marker="ws-step-title", content="Schritt 1 von 7: Idee")
    simple_user.find(marker="view-toggle").elements.pop().set_value(False)
    await until(lambda: marked(simple_user, "tab-Song")[0].visible)
    assert marked(simple_user, "tab-Werkstatt")[0].visible


async def test_the_steps_lead_through_the_song(user, captured):
    await open_workshop(user)
    user.find(marker="ws-next").click()
    await user.should_see(marker="ws-step-title", content="Schritt 2 von 7: Stil und Klang")
    s = captured["s"]
    bpm = s.bpm
    user.find(marker="ws-faster").click()
    await until(lambda: s.bpm == bpm + werkstatt_gui.TEMPO_STEP)
    user.find(marker="ws-undo").click()
    await until(lambda: s.bpm == bpm)
    user.find(marker="ws-back").click()
    await user.should_see(marker="ws-step-title", content="Schritt 1 von 7")
    user.find(marker="ws-title").elements.pop().set_value("Regen in Shibuya")
    assert ws.title_of(s.lyrics) == "Regen in Shibuya"
    assert ws.last().step == 0
    await go_to(user, "fertig")
    await user.should_see(marker="ws-summary-title", content="Regen in Shibuya")
    await user.should_see(content="hat keinen Text")
    user.find(marker="ws-goto-0").click()
    await user.should_see(marker="ws-body-parts")


async def test_the_structure_is_built_and_undone(user, captured):
    await open_workshop(user)
    await go_to(user, "aufbau")
    s = captured["s"]
    before = list(s.active_sections)
    user.find(marker="ws-del-1").click()
    await until(lambda: s.active_sections == before[:1] + before[2:])
    user.find(marker="ws-add-Solo").click()
    await until(lambda: s.active_sections[-2:] == ["Solo", "Outro"])
    user.find(marker="ws-undo").click()
    user.find(marker="ws-undo").click()
    await until(lambda: s.active_sections == before)
    user.find(marker="ws-structure-Kurz").click()
    await until(lambda: s.active_sections == ws.STRUCTURES["Kurz"])
    await user.should_see(marker="ws-length")


async def test_a_part_is_heard_given_a_lineup_chords_text_and_a_variant(user, captured, fake_workshop):
    await open_workshop(user)
    s = captured["s"]
    await go_to(user, "parts")
    await until(lambda: len(fake_workshop["analyse"]) == 1)            # die Song-Karte kommt von selbst
    await user.should_see(marker="ws-playing")
    assert s.seed is not None                                           # die Werkstatt hält den Song fest
    user.find(marker="ws-next-part").click()
    await user.should_see(marker="ws-part-name", content="Strophe 1")
    user.find(marker="ws-listen-part").click()
    await until(lambda: len(fake_workshop["skizze"]) == 1)
    assert fake_workshop["skizze"][0][1] == "Verse#1"
    await user.should_see(marker="ws-playing")
    user.find(marker="ws-lineup").elements.pop().set_value("schlank")
    await until(lambda: s.part_instruments.get("Verse#1") == ["piano", "bass", "drums"])
    user.find(marker="ws-chord-0").click()
    await until(lambda: bool(s.custom_chords.get("Verse")))
    user.find(marker="ws-text-build").click()
    await until(lambda: ws.part_text(s.lyrics, "Verse", 1)[1])
    assert "> " in ws.part_text(s.lyrics, "Verse", 1)[0]                # mit Übersetzung fürs Video
    await user.should_see(marker="ws-text-line-0")
    user.find(marker="ws-variants-melody").click()
    await user.should_see(marker="ws-variant-take-B", retries=50)
    assert fake_workshop["varianten"][0][1:] == ("melody", "Verse#1")
    user.find(marker="ws-variant-take-B").click()
    await until(lambda: s.variations.get("melody:Verse") == 2)
    user.find(marker="ws-lock").elements.pop().set_value(True)
    await until(lambda: ws.last().locked == ["Verse"])


async def test_the_profi_workshop_picks_instruments_one_by_one(user, captured, fake_workshop):
    await open_workshop(user)
    s = captured["s"]
    user.find(marker="ws-mode").elements.pop().set_value(True)
    await go_to(user, "parts")
    await until(lambda: len(fake_workshop["analyse"]) == 1)
    await user.should_see(marker="ws-playing")                           # die Song-Karte ist da
    user.find(marker="ws-inst-drums").click()                           # das Intro ohne Schlagzeug
    await until(lambda: s.part_instruments.get("Intro#1") == ["piano", "bass", "guitar"])
    await user.should_see(marker="ws-lineup-style")
    user.find(marker="ws-lineup-style").click()
    await until(lambda: s.part_instruments == {})
    await user.should_see(marker="ws-chords-goto")                       # das Intro spielt die Refrain-Akkorde


async def test_drafts_are_saved_loaded_and_the_song_made(user, captured, fake_generation):
    await open_workshop(user)
    s = captured["s"]
    user.find(marker="ws-title").elements.pop().set_value("Erster Entwurf")
    user.find(marker="ws-drafts").click()
    user.find(marker="ws-save").click()
    await user.should_see(marker="ws-save-name")
    assert user.find(marker="ws-save-name").elements.pop().value == "Erster Entwurf"
    user.find(marker="ws-save-ok").click()
    await until(lambda: ws.draft_names() == ["Erster Entwurf"])
    seed = s.seed
    user.find(marker="ws-drafts").click()
    user.find(marker="ws-fresh").click()
    user.find(marker="ws-fresh-ok").click()
    await until(lambda: s.seed != seed and s.lyrics == "")
    user.find(marker="ws-drafts").click()
    user.find(marker="ws-load").click()
    user.find(marker="ws-load-Erster Entwurf").click()
    await until(lambda: s.seed == seed and ws.title_of(s.lyrics) == "Erster Entwurf")
    await go_to(user, "fertig")
    user.find(marker="ws-make-song").click()
    await until(lambda: len(fake_generation) == 1)
    assert fake_generation[0].seed == seed
    assert ws.title_of(fake_generation[0].lyrics) == "Erster Entwurf"
