# test_app_1170.py – Stil-Kacheln, Suche über alle Einstellungen und der leere Player (1.17.0)
from gui import aussehen, einstellungssuche, stilkacheln
from styles import STYLES
from test_app import fake_generation  # noqa: F401 – das Fixture gilt so auch hier
from test_app_160 import marked, simple_user, until, user  # noqa: F401


def entry(title, about="", group=""):
    return aussehen.Entry(title, about, "Mix", None, group, None)


def test_every_style_has_a_tile_that_says_how_it_sounds():
    for name in STYLES:
        icon, color, feel = stilkacheln.LOOKS[name]
        assert icon and color.startswith("#") and feel
        assert stilkacheln.tempo(name) > 0


def test_the_search_finds_names_first_then_explanations_and_ignores_umlauts():
    entries = [entry("Bewegung im Mix", "mehr Höhen und Hall je nach Sektion"), entry("Hall", "Raum um die Stimme"),
               entry("Härte zähmen", "schrille Stellen")]
    assert [e.title for e in einstellungssuche.search(entries, "hall")] == ["Hall", "Bewegung im Mix"]
    assert [e.title for e in einstellungssuche.search(entries, "haerte")] == ["Härte zähmen"]
    assert einstellungssuche.search(entries, "xyz") == [] and einstellungssuche.search(entries, " ") == []


async def test_a_hit_opens_its_tab_and_group(user):  # noqa: F811
    await user.open("/")
    marked(user, "settings-search-field")[0].value = "Klangpolitur"
    await user.should_see(marker="search-hit", retries=50)
    user.find(marker="search-hit").click()
    await user.should_see(marker="switch-modern_master", retries=50)
    assert not marked(user, "search-hit")                      # die Liste ist wieder zu


async def test_the_simple_view_has_tiles_but_no_search(simple_user):  # noqa: F811
    await simple_user.open("/")
    await simple_user.should_see(marker="style-tiles")
    assert not marked(simple_user, "settings-search")[0].visible
    assert "on" in marked(simple_user, "style-tile-J-Pop Energy")[0].classes


async def test_the_player_appears_with_the_first_song(user, fake_generation):  # noqa: F811
    await user.open("/")
    await user.should_see(marker="empty-song")
    assert not marked(user, "player")[0].visible
    user.find(marker="generate").click()
    await until(lambda: marked(user, "player")[0].visible, 20)
    assert not marked(user, "empty-song")[0].visible
