# test_vielfalt_1120.py – Mehr Abwechslung zwischen den Songs (1.12.0): Melodie-Gestalt, Klangvielfalt, Glocken,
# Stimme je Song, Stimmfarbe, und in der Oberfläche Seed-Hinweis, Steckbrief, Stimmen-Übersicht und Verlauf-Filter
import random
import statistics

import pytest

import drum_kit
import gestalt
import melody_writer
import musicality
import orchestrator
import pipeline
import produzent
import rendering
import song_character
import sound_palettes
import stimmenwahl
from config import SECTION_CONFIG
from melody_writer import SectionMelodyWriter, write_vocal_melody
from settings import SongSettings
from song_plan import build_plan
from styles import STYLES, get_style
from synth_engine import VOICES

STRUCTURE = ["Verse", "PreChorus", "Chorus", "Verse", "Chorus", "Bridge", "Chorus"]
TEXT = {k: list("きみのこえがきこえるよほしのひかりをおいかけて") for k in STRUCTURE}
EXTRAS = ("best_melody", "melody_pickups", "melody_tensions", "melody_climax", "melody_triplets", "melody_character",
          "section_registers", "key_words", "catchy_chorus", "musical_coherence")
INSTALLED = ["MERROW", "NAKUMO", "REINA", "RUNO", "SOMA"]


def _plan(style: str, seed: int, bpm: int = 140):
    return build_plan(get_style(style), bpm, STRUCTURE, "A", "minor", SECTION_CONFIG, random.Random(seed),
                      spice=0.5, spice_seed=str(seed), own_chords=True)


def _chorus(notes, plan) -> list:
    sec = next(s for s in plan.sections if s.kind == "Chorus")
    return [n.pitch for n in sorted(notes, key=lambda n: n.start) if sec.start <= n.start < sec.end]


# ── Melodie (FIR-68, FIR-69) ────────────────────────────────────────────────────
def test_each_song_sings_its_own_melody_shape(tmp_path, new_1120):
    # derselbe Seed gibt dieselbe Gestalt, andere Seeds andere; ein neu gewürfelter Refrain nur eine neue Refrain-Kontur
    first, again = gestalt.choose("Ballade", "1"), gestalt.choose("Ballade", "1")
    assert first == again
    shapes = [gestalt.choose("Ballade", str(seed)) for seed in range(12)]
    assert len({s.families["Chorus"] for s in shapes}) >= 3 and len({s.families["Verse"] for s in shapes}) >= 3
    assert len({s.shift for s in shapes}) >= 3 and len({s.leap for s in shapes}) >= 2
    rerolled = gestalt.choose("Ballade", "1", {"Chorus": 1})
    assert rerolled.families["Verse"] == first.families["Verse"] and rerolled.shift == first.shift
    assert any(gestalt.choose("Ballade", "1", {"Chorus": n}).families["Chorus"] != first.families["Chorus"]
               for n in range(1, 6))
    assert "Refrain" in first.describe() and "Lage" in first.describe()

    def song(**extra):
        settings = SongSettings(style="Ballade", bpm=76, seed=7, output_ordner=str(tmp_path / "o"), **extra)
        tracks, _ = pipeline.compose(settings)
        return tracks
    shaped, same, plain = song(), song(), song(melody_shape=False)
    assert shaped["melody_shape"] is not None and plain["melody_shape"] is None
    assert shaped["melody_data"] == same["melody_data"]          # gleicher Seed, gleiche Melodie
    assert shaped["melody_data"] != plain["melody_data"]
    lo, hi = shaped["plan"].vocal_range
    sung = [p for p, _ in shaped["melody_data"] if p is not None]
    assert lo - 1 <= min(sung) and max(sung) <= hi + melody_writer.CLIMAX_ABOVE


def test_the_shape_moves_contour_register_and_scoring():
    plan = _plan("City Pop", 3)
    chorus = next(s for s in plan.sections if s.kind == "Chorus")
    shape = gestalt.Gestalt(families={"Chorus": "steigend"}, sequences={"Chorus": ("H", "H", "H2", "END")}, shift=2,
                            lift=5, leap="sprungfreudig", favorite=4, rhythm="long", range="weit")
    writer = SectionMelodyWriter(plan, chorus, random.Random(1), None, EXTRAS, shape)
    plain = SectionMelodyWriter(plan, chorus, random.Random(1), None, EXTRAS)
    assert writer.contour("H")(1.0) > writer.contour("H")(0.0)            # der Refrain steigt
    assert plain.contour("H")(1.0) < plain.contour("H")(0.0)              # bis 1.11 fiel er
    assert writer.center > plain.center
    assert writer.costs[4] < plain.costs[4] and writer.costs[7] < plain.costs[7]
    assert melody_writer.roles_for("Chorus", 4, True, shape) == ["H", "H", "H2", "END"]
    targets = shape.score_targets({"leaps": (0.12, 0.32)})
    assert targets["range"]["Chorus"][0] > 9 and targets["leaps"][1] > 0.32


def test_the_phrase_search_varies_between_candidates_and_keeps_the_harmony():
    plan = _plan("J-Pop Energy", 5)
    chorus = next(s for s in plan.sections if s.kind == "Chorus")
    shape = gestalt.choose("J-Pop Energy", "5")
    template = SectionMelodyWriter(plan, chorus, random.Random(0), None, EXTRAS, shape)
    slots = template.phrase_rhythm(10, 2, "H")
    template._gesture_offsets(slots, "H")

    def paths(with_shape):
        found = set()
        for seed in range(8):
            w = SectionMelodyWriter(plan, chorus, random.Random(seed), None, EXTRAS, shape if with_shape else None)
            w.motifs, w.gestures = template.motifs, template.gestures
            found.add(tuple(musicality.phrase_path(w, slots, chorus.start, "H", None, None, TEXT["Chorus"][:10])))
        return found
    # bis 1.11: bei gleichem Rhythmus und gleichen Gesten landet jeder Kandidat auf denselben Tönen
    assert len(paths(False)) == 1
    assert len(paths(True)) >= 3

    def harmony(with_shape):
        values = []
        for seed in range(4):
            plan = _plan("Ballade", seed, 80)
            shape = gestalt.choose("Ballade", str(seed)) if with_shape else None
            notes = write_vocal_melody(plan, TEXT, random.Random(seed), singable=True, extras=EXTRAS, shape=shape)
            values.append(musicality.harmony_scores(notes, plan)["harmony"])
        return statistics.fmean(values)
    assert harmony(True) >= harmony(False) - 0.03


# ── Instrumente (FIR-70, FIR-71, FIR-72) ────────────────────────────────────────
def test_sound_variety_rolls_more_sounds_kits_and_patterns():
    for style in STYLES:
        assert len(sound_palettes.options(style, variety=True)) >= 4, style
        for palette in sound_palettes.MORE[style]:
            assert all(0 <= p <= 127 for p in palette["programs"].values())
            assert all(v in VOICES for layers in palette["voices"].values() for v in layers.values())
        plain = {song_character.choose(style, str(s), coherent=True).palette for s in range(16)}
        varied = {song_character.choose(style, str(s), coherent=True, variety=True).palette for s in range(16)}
        assert len(varied) > len(plain), style
        assert song_character.choose(style, "1", coherent=True).kit == -1
    kits = {song_character.choose("Rock", str(s), variety=True).kit for s in range(12)}
    assert kits <= set(song_character.KITS["Rock"]) and len(kits) >= 2
    # Wafuu-Rock würfelte bis 1.11 keine einzige Spielweise
    wafuu = {str(song_character.choose("Wafuu-Rock", str(s), variety=True).patterns) for s in range(8)}
    assert len(wafuu) >= 4 and song_character.choose("Wafuu-Rock", "1").patterns == {}
    # die Synth-Stimmen, die ein Set nicht nennt, bleiben beim Würfel des Songs
    character = song_character.choose("Future Bass", "3", coherent=True, variety=True)
    palette = next(p for p in sound_palettes.options("Future Bass", True) if p["name"] == character.palette)
    assert all(character.voices[i][layer] == v for i, layers in palette["voices"].items() for layer, v in layers.items())
    band = song_character.apply(get_style("Rock"), song_character.choose("Rock", "4", variety=True))
    assert band.drum_kit in song_character.KITS["Rock"]
    hyper = song_character.apply(get_style("Hyperpop"), song_character.choose("Hyperpop", "2", variety=True))
    assert hyper.drum_machine in ("808", "909")
    assert "Schlagzeug" in song_character.choose("Rock", "4", variety=True).describe()


def test_with_sound_variety_room_and_power_play_from_other_recordings(tmp_path):
    import pretty_midi
    settings = SongSettings(output_ordner=str(tmp_path))
    assert rendering._render_job(settings, str(tmp_path), "drums")["real_drums"] == drum_kit.VARIETY_KITS
    assert rendering._render_job(settings.with_updates(sound_variety=False), str(tmp_path), "drums")["real_drums"] \
        is True
    assert rendering._render_job(settings, str(tmp_path), "bass")["real_drums"] is False
    power = pretty_midi.Instrument(16, is_drum=True)
    power.notes.append(pretty_midi.Note(100, 36, 0, 0.1))
    assert drum_kit.covers(power) and not drum_kit.covers(power, drum_kit.VARIETY_KITS)
    hyper = settings.with_updates(style="Hyperpop")
    assert rendering._render_job(hyper, str(tmp_path), "drums", None, "909")["drum_machine"] == "909"
    assert rendering._render_job(settings, str(tmp_path), "drums", None, "909")["drum_machine"] is None


def test_the_producer_sound_plays_the_bells_only_with_its_switch(new_1120):
    producer = produzent.Profile(name="Striker", sound=14, tag=True)
    base = {"song_character": True, "musical_coherence": True}

    def bells(extras):
        band, _ = orchestrator._styled_band(get_style("J-Pop Energy"), extras, orchestrator.Dice(3, {}), producer)
        return band.programs["bells"]
    assert bells(base) == 14                                            # wie bis 1.11
    assert bells({**base, "sound_variety": True, "producer_bells": True}) == 14
    without, _ = orchestrator._styled_band(get_style("J-Pop Energy"), {**base, "sound_variety": True},
                                           orchestrator.Dice(3, {}), None)
    assert bells({**base, "sound_variety": True}) == without.programs["bells"]     # die Glocken des Songs
    settings = SongSettings(producer_name="Striker", producer_bells=True)
    assert pipeline.composition_extras(settings).get("producer_bells") is True
    assert "producer_bells" not in pipeline.composition_extras(settings.with_updates(producer_bells=False))
    assert produzent.tag_notes(producer, 9, "minor")                    # der Tag bleibt


# ── Stimme (FIR-73, FIR-74) ─────────────────────────────────────────────────────
@pytest.fixture
def voices(monkeypatch):
    monkeypatch.setattr(stimmenwahl, "ACTIVE", True)
    monkeypatch.setattr(stimmenwahl, "installed", lambda _: list(INSTALLED))


def test_new_songs_rotate_between_fitting_installed_voices(voices, tmp_path):
    base = SongSettings(style="Rock", bpm=150, singer="MERROW", output_ordner=str(tmp_path), voice_rotation=True)
    chosen = [stimmenwahl.rotated(base, seed, ()).singer for seed in range(30)]
    assert len(set(chosen)) >= 4
    assert stimmenwahl.rotated(base.with_updates(voice_rotation=False), 3, ()).singer == "MERROW"
    # in hohen Stilen keine Männerstimme, die nicht zum Stil passt
    kawaii = base.with_updates(style="Kawaii Chiptune", bpm=170)
    assert all(not stimmenwahl.male(stimmenwahl.rotated(kawaii, s, ()).singer) for s in range(30))
    # die Stimme des letzten Songs kommt seltener
    weights = stimmenwahl.weights(INSTALLED, "Rock", 150, "MERROW", ("REINA",))
    assert weights["REINA"] < stimmenwahl.weights(INSTALLED, "Rock", 150, "MERROW", ())["REINA"]
    assert weights["MERROW"] > stimmenwahl.weights(INSTALLED, "Rock", 150, "", ())["MERROW"]
    # eine Frauenstimme färbt keine Männerstimme
    support = base.with_updates(support_singer="MERROW", singer="REINA")
    male = next(s for s in range(60) if stimmenwahl.male(stimmenwahl.rotated(support, s, ()).singer))
    assert stimmenwahl.rotated(support, male, ()).support_singer == ""
    # ohne NEUTRINO-Stimmen, im Duett und mit fester Stimme bleibt alles
    assert stimmenwahl.rotated(base.with_updates(duet_singer="REINA"), 1, ()).singer == "MERROW"
    # nur ein neuer Song wechselt; mit festem Seed bleibt die Stimme
    fixed, seed = pipeline.with_voice(base.with_updates(seed=5, voice_color=False))
    assert seed == 5 and fixed.singer == "MERROW"
    songs = {pipeline.with_voice(base.with_updates(voice_color=False))[0].singer for _ in range(20)}
    assert len(songs) >= 2


def test_the_same_song_keeps_the_voice_that_sang_it():
    # „Richtig machen“, neu gewürfelte Teile und „Seed festhalten“ singen mit der Stimme des Songs, nicht mit der
    # gewählten, wenn „Stimme je Song abwechseln“ eine andere genommen hat
    from types import SimpleNamespace

    from gui import page
    sung = SimpleNamespace(settings=SongSettings(singer="SOMA", support_singer=""))
    assert page._same_voice(sung) == {"singer": "SOMA", "support_singer": ""}
    assert page._same_voice(SimpleNamespace()) == {}


def test_the_recent_voices_come_from_the_history(voices, tmp_path):
    import history
    from test_app import write_song
    out = str(tmp_path / "out")
    for k, singer in enumerate(("SOMA", "REINA")):
        history.record(write_song(str(tmp_path / str(k)), k).mix_wav, SongSettings(singer=singer, seed=k), out)
    assert stimmenwahl.recent_singers(out)[:2] == ("REINA", "SOMA")


def test_each_song_colors_the_voice_a_little(voices):
    base = SongSettings(style="Ballade", style_shift=1, vibrato=1.0, breathiness=0.03, voice_color=True)
    colored = [stimmenwahl.colored(base, seed) for seed in range(20)]
    assert len({c.style_shift for c in colored}) >= 2 and len({c.vibrato for c in colored}) >= 10
    assert all(0 <= c.style_shift <= 2 and 0.9 <= c.vibrato <= 1.25 and 0.03 <= c.breathiness <= 0.048
               for c in colored)
    one = stimmenwahl.colored(base, 3)
    assert one == stimmenwahl.colored(base, 3)
    assert stimmenwahl.colored(one, 3) == one                     # schon gefärbt: nicht noch einmal
    other = stimmenwahl.colored(one, 4)                           # neuer Song aus gefärbten Einstellungen: ab der Mitte
    assert other == stimmenwahl.colored(base, 4).with_updates(voice_color_base=other.voice_color_base)
    assert stimmenwahl.colored(base.with_updates(voice_color=False), 3) == base.with_updates(voice_color=False)
    assert "Stimmfarbe" in stimmenwahl.describe(one)


# ── Oberfläche (FIR-75 bis FIR-78) ──────────────────────────────────────────────
pytest_asyncio = pytest.importorskip("pytest_asyncio")


@pytest_asyncio.fixture
async def locked_user(tmp_path):
    from nicegui.testing.user_simulation import user_simulation
    from gui import page
    SongSettings(output_ordner=str(tmp_path / "out"), seed=60, setup_wizard=False, update_check=False,
                 simple_view=False).save()
    async with user_simulation(root=page.build) as user:
        yield user


async def test_a_locked_seed_shows_next_to_generate_and_is_released_with_one_click(locked_user):
    from test_app_160 import marked, until
    await locked_user.open("/")
    await locked_user.should_see(marker="seed-locked", content="Seed 60 fest")
    locked_user.find(marker="seed-locked").click()
    await locked_user.should_see("freigegeben")
    await until(lambda: not any(e.visible for e in marked(locked_user, "seed-locked")))


async def test_the_library_filters_by_style_and_voice(tmp_path):
    import history
    from nicegui.testing.user_simulation import user_simulation
    from gui import page
    from test_app import write_song
    from test_app_160 import settings_for, until
    settings_for(tmp_path).save()
    out = str(tmp_path / "out")
    for k, (style, singer) in enumerate((("Rock", "REINA"), ("Ballade", "MERROW"), ("Rock", "NAKUMO"))):
        history.record(write_song(str(tmp_path / str(k)), k + 1).mix_wav,
                       SongSettings(style=style, singer=singer, seed=k + 1), out)
    async with user_simulation(root=page.build) as user:
        await user.open("/")
        user.find(marker="tab-Verlauf").click()
        await until(lambda: len(user.find(marker="history-play").elements) == 3)
        user.find(marker="library-style").elements.pop().value = "Rock"
        await until(lambda: len(user.find(marker="history-play").elements) == 2)
        user.find(marker="library-singer").elements.pop().value = "NAKUMO"
        await until(lambda: len(user.find(marker="history-play").elements) == 1)
        user.find(marker="library-singer").elements.pop().value = "MERROW"
        await user.should_see(marker="library-empty")
        user.find(marker="library-clear-filters").click()
        await until(lambda: len(user.find(marker="history-play").elements) == 3)
        assert history.find(history.entries(out), singer="REINA")[0].settings.style == "Rock"


async def test_the_voice_overview_shows_fit_and_picks_a_voice(tmp_path):
    from nicegui.testing.user_simulation import user_simulation
    from gui import page
    from test_app_160 import settings_for, until
    settings_for(tmp_path, style="Kawaii Chiptune", bpm=170).save()
    async with user_simulation(root=page.build) as user:
        await user.open("/")
        user.find(marker="tab-Gesang").click()
        next(iter(user.find(marker="voice-overview-box").elements)).open()
        await user.should_see(marker="voice-fit-NAKUMO", content="zu tief")
        await user.should_see(marker="voice-fit-ZUNDAMON", content="passt zu Kawaii Chiptune")
        user.find(marker="voice-pick-REINA").click()
        await until(lambda: next(iter(user.find(marker="singer").elements)).value == "REINA")
        await user.should_see(marker="switch-voice_rotation")


async def test_the_profile_under_the_player_names_the_voice(tmp_path, monkeypatch):
    import pipeline as real
    from nicegui.testing.user_simulation import user_simulation
    from gui import page
    from test_app import write_song
    from test_app_160 import settings_for, until
    import history
    calls = []

    def fake_song(settings, progress=None, seed=None, keep_history=True):
        settings = settings.with_updates(seed=77, singer="SOMA")
        calls.append(settings)
        progress(0.5, "Komponiere Song...")
        result = write_song(settings.output_dir(), 77)
        result.settings = settings
        result.history = history.record(result.audio, settings, settings.output_dir(),
                                        character={"summary": "Klangset Rock mit Orgel, Plektrumbass",
                                                   "melody_shape": "Refrain steigend"}).audio
        return result
    monkeypatch.setattr(real, "generate_song", fake_song)
    settings_for(tmp_path).save()
    async with user_simulation(root=page.build) as user:
        await user.open("/")
        user.find(marker="generate").click()
        await until(lambda: calls)
        await user.should_see(marker="song-profile", content="Stimme SOMA", retries=50)
        await user.should_see(marker="song-profile", content="Rock mit Orgel")
        await user.should_see(marker="song-profile", content="Refrain steigend")
