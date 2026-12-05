# test_app_1160.py – 1.16.0 in der App: Ausfälle unter dem Player und in „System prüfen“, Off-Vocal per Knopf,
# Tempo-Feld, Aufräumen von Hör-Duell und alten Gesangsaufnahmen
import pytest
from nicegui import ui

import ausfaelle
import pipeline
from settings import SongSettings
from test_app import write_song
from test_app_160 import marked, until, user  # noqa: F401 – das Fixture gilt so auch hier


@pytest.fixture
def failing_song(monkeypatch):
    """Ein Song, bei dem der Hör-Check ausfällt (wie bei Striker seit 1.5.0)."""
    def fake_song(settings, progress=None, seed=None, keep_history=True):
        ausfaelle.start()
        progress(0.5, "Komponiere Song...")
        ausfaelle.report("hoercheck", "TypeError: open() got an unexpected keyword argument 'metadata_errors'")
        result = write_song(settings.output_dir(), 7)
        result.settings = settings.with_updates(seed=7)
        result.failures = ausfaelle.current()
        progress(1.0, "Fertig")
        return result
    monkeypatch.setattr(pipeline, "generate_song", fake_song)


async def test_a_failing_part_shows_under_the_player_with_its_reason_and_a_button(user, failing_song,
                                                                                  monkeypatch):
    repaired = []
    monkeypatch.setattr(ausfaelle, "repair",
                        lambda key, settings=None, say=None: (repaired.append(key), "Der Hör-Check ist neu "
                                                              "eingerichtet.")[1])
    await user.open("/")
    user.find(marker="generate").click()
    await user.should_see(marker="failure-hoercheck", retries=100)
    await user.should_see("Der Hör-Check geht gerade nicht")
    await user.should_see(marker="failure-detail-hoercheck", content="metadata_errors")
    user.find(marker="failure-fix-hoercheck").click()
    await until(lambda: repaired == ["hoercheck"])
    await user.should_see("Der Hör-Check ist neu eingerichtet.", retries=50)
    await until(lambda: not marked(user, "failure-hoercheck"))


async def test_without_show_failures_the_player_stays_quiet(tmp_path, failing_song):
    from nicegui.testing.user_simulation import user_simulation

    from gui import page
    SongSettings(output_ordner=str(tmp_path / "out"), seed=None, setup_wizard=False, update_check=False,
                 simple_view=False, show_failures=False).save()
    async with user_simulation(root=page.build) as quiet:
        await quiet.open("/")
        quiet.find(marker="generate").click()
        await quiet.should_see(marker="stem-Mix", retries=100)
        assert not marked(quiet, "failure-hoercheck")
        assert ausfaelle.known()                 # gemerkt wird es trotzdem: „System prüfen“ zeigt es


async def test_the_system_check_lists_what_failed_lately(user, monkeypatch):
    import systemcheck
    monkeypatch.setattr(systemcheck, "CHECKS", ())
    ausfaelle.report("surge", "Unable to scan plugin: unsupported plugin format or scan failure")
    await user.open("/")
    user.find(marker="help-menu").click()
    user.find(marker="menu-check").click()
    await user.should_see(marker="check-failures")
    await user.should_see(marker="failure-surge")
    await user.should_see("Surge XT geht gerade nicht")


async def test_off_vocal_and_a_cappella_come_from_a_button(user, failing_song, monkeypatch):
    made = []
    monkeypatch.setattr(pipeline, "can_make_versions", lambda result: not made)
    monkeypatch.setattr(pipeline, "make_versions", lambda result, progress=None: made.append(result.seed) or {})
    await user.open("/")
    user.find(marker="generate").click()
    await user.should_see(marker="make-versions", retries=100)
    user.find(marker="make-versions").click()
    await until(lambda: made == [7])
    await user.should_see("Off-Vocal und A-cappella sind fertig", retries=50)
    await until(lambda: not marked(user, "make-versions")[0].visible)
    assert SongSettings().vocal_versions is False


async def test_typing_80_into_the_tempo_field_does_not_send_8(user):
    before = SongSettings.load().bpm
    await user.open("/")
    field = user.find(marker="bpm").elements.pop()
    assert isinstance(field, ui.number)
    field.set_value(8)                       # der erste getippte Buchstabe von „80“: bis 1.15 ein Fehler
    field.set_value(80)
    await until(lambda: SongSettings.load().bpm == 80)
    assert before != 80
    field.set_value(999)                     # zu schnell: die Einstellung bleibt, bis man das Feld verlässt
    assert SongSettings.load().bpm == 80
    user.find(marker="bpm").trigger("blur")  # dann gilt die nächste erlaubte Zahl
    await until(lambda: field.value == 260 and SongSettings.load().bpm == 260)
    field.set_value(None)                    # leer gelassen: der alte Wert steht wieder da
    user.find(marker="bpm").trigger("blur")
    await until(lambda: field.value == 260)


async def test_the_wizard_clears_the_duel_folder_and_old_takes(user, tmp_path):
    import hoer_duell
    from singing import TAKE_CACHE
    out = tmp_path / "out"
    (out / hoer_duell.FOLDER).mkdir(parents=True)
    (out / hoer_duell.FOLDER / "01_A.wav").write_bytes(b"x" * 2_000_000)
    (out / "alt" / TAKE_CACHE).mkdir(parents=True)
    (out / "alt" / TAKE_CACHE / "a.flac").write_bytes(b"x" * 3_000_000)
    SongSettings.load().with_updates(setup_wizard=True).save()
    await user.open("/")
    await user.should_see("Hör-Duell (Hörproben): 2,0 MB", retries=50)
    await user.should_see("Alte Gesangsaufnahmen: 3,0 MB")
    user.find(marker="wizard-clear-duel").click()
    await user.should_see("Hör-Duell aufgeräumt: 2,0 MB frei", retries=50)
    user.find(marker="wizard-clear-takes").click()
    await user.should_see("Alte Gesangsaufnahmen gelöscht: 3,0 MB frei", retries=50)
    assert not (out / hoer_duell.FOLDER).exists() and not (out / "alt" / TAKE_CACHE).exists()
