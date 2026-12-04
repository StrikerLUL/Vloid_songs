# test_app_1150.py – Die neue Oberfläche (1.15.0): Erklärungen unter den Schaltern, Glühbirne, Seitenleiste mit
# Bereichen, Einleitung pro Bereich, Gruppen mit „x von y an“ und der Überblick „Was ist wo?“
from nicegui import ElementFilter, ui
from nicegui.elements.query import QueryElement
from nicegui.elements.tooltip import Tooltip

from gui import aussehen
from settings import SongSettings
from test_app import fake_generation  # noqa: F401 – das Fixture gilt so auch hier
from test_app_160 import marked, simple_user, until, user  # noqa: F401

# Schalter ohne Erklärzeile: die Spuren-Tabelle (ihre Spalten erklärt der Satz über ihr), die Schalter in Kartenköpfen
# und Filtern (mit Tooltip) und der Fragen-Schalter der Werkstatt (ihre Einleitung erklärt ihn)
WITHOUT_HELP_LINE = {"switch-karaoke", "edit-melody", "ws-fragen", "library-favorites"}


def body_classes(user) -> list:
    with user:
        return [c for e in ElementFilter(kind=QueryElement) if e.props["selector"] == "body"
                for c in e.props["classes"]]


def help_of(box) -> str:
    """Die Erklärzeile in einer Hülle vg-option."""
    return " ".join(e.text for e in box.descendants() if isinstance(e, ui.label) and "vg-help" in e.classes)


def option_box(element):
    """Die Hülle vg-option um einen Schalter oder Regler (höchstens zwei Ebenen darüber)."""
    parent = element
    for _ in range(3):
        parent = parent.parent_slot.parent if parent.parent_slot else None
        if parent is None:
            return None
        if "vg-option" in parent.classes:
            return parent
    return None


async def test_every_switch_says_what_it_does(user):
    await user.open("/")
    explained, missing = 0, []
    with user:
        switches = list(ElementFilter(kind=ui.switch))
        tooltips = {e.props.get("target"): e for e in ElementFilter(kind=Tooltip)}
    for switch in switches:
        markers = set(switch._markers)
        box = option_box(switch)
        if box is not None and len(help_of(box)) >= 15:
            explained += 1
            # dieselbe Erklärung als Tooltip, der nur bei ausgeschalteten Erklärungen erscheint
            tip = tooltips.get(f"#{switch.html_id}")
            assert tip is not None and "vg-tip-dup" in tip.classes, markers
        elif markers & WITHOUT_HELP_LINE:
            assert any(isinstance(e, Tooltip) for e in switch.descendants()) or f"#{switch.html_id}" in tooltips, \
                markers
        elif not any(m.startswith("enabled-") for m in markers):
            missing.append(switch.props.get("label") or markers)
    assert not missing, f"Schalter ohne Erklärung: {missing}"
    assert explained >= 140


async def test_every_slider_row_says_what_it_does(user):
    await user.open("/")
    with user:
        rows = [e for e in ElementFilter(kind=ui.slider) if option_box(e) is not None]
    assert len(rows) >= 15
    for slider in rows:
        assert len(help_of(option_box(slider))) >= 15, slider._markers


async def test_the_rail_has_every_area_and_each_area_explains_itself(user):
    await user.open("/")
    for name, (_, label, about) in aussehen.TABS.items():
        assert len(marked(user, f"tab-{name}")) == 1, name
        if name == "Einfach":
            continue
        intro = marked(user, f"intro-{name}")
        assert len(intro) == 1, name
        texts = " ".join(e.text for e in intro[0].descendants() if isinstance(e, ui.label))
        assert about in texts and label in texts, name
    await user.should_see(marker="intro-Song")


async def test_the_bulb_hides_and_shows_all_explanations(user):
    await user.open("/")
    assert SongSettings.load().show_help
    assert "vg-no-help" not in body_classes(user)
    user.find(marker="help-toggle").click()
    await until(lambda: "vg-no-help" in body_classes(user))
    await until(lambda: not SongSettings.load().show_help)
    assert marked(user, "help-toggle")[0].props["icon"] == "lightbulb_outline"
    # der Schalter unter Pfade & App macht dasselbe
    await until(lambda: marked(user, "switch-show_help")[0].value is False)
    marked(user, "switch-show_help")[0].value = True
    await until(lambda: "vg-no-help" not in body_classes(user))
    assert marked(user, "help-toggle")[0].props["icon"] == "lightbulb"


async def test_hidden_explanations_stay_hidden_after_a_restart(tmp_path):
    from nicegui.testing.user_simulation import user_simulation
    from gui import page
    from test_app_160 import settings_for
    settings_for(tmp_path, show_help=False).save()
    async with user_simulation(root=page.build) as user:
        await user.open("/")
        await until(lambda: "vg-no-help" in body_classes(user))


async def test_groups_count_their_switches(user):
    await user.open("/")
    with user:
        badge = next(e for e in ElementFilter(kind=ui.label).within(marker="group-lively-band")
                     if "vg-count" in e.classes)
        switch = next(iter(ElementFilter(kind=ui.switch).within(marker="group-lively-band")))
    await until(lambda: badge.visible and " von " in badge.text)
    on, _, rest = badge.text.partition(" von ")
    switch.value = not switch.value
    expected = int(on) + (1 if switch.value else -1)
    await until(lambda: badge.text == f"{expected} von {rest}")


async def test_the_overview_explains_where_everything_is(user):
    await user.open("/")
    user.find(marker="help-menu").click()
    user.find(marker="menu-overview").click()
    await user.should_see(marker="overview")
    for name, (_, label, _) in aussehen.TABS.items():
        await user.should_see(content=label)
    await user.should_see(content="Strg+Enter")
    dialog = marked(user, "overview")[0].parent_slot.parent
    user.find(marker="overview-close").click()
    await until(lambda: not dialog.value)


async def test_tidy_hides_the_whole_option_with_its_explanation(user, monkeypatch):
    import hoer_duell
    monkeypatch.setattr(hoer_duell, "inaudible", lambda: {"kime"})
    await user.open("/")
    await until(lambda: all(not e.visible for e in marked(user, "option-kime")))
    marked(user, "switch-tidy_switches")[0].value = False
    await until(lambda: all(e.visible for e in marked(user, "option-kime")))


async def test_the_simple_view_is_three_steps(simple_user):
    await simple_user.open("/")
    await simple_user.should_see(marker="simple-workflow-title", content="Dein Song in drei Schritten")
    for title in ("Stil und Stimme", "Text", "Song machen"):
        await simple_user.should_see(content=title)
    with simple_user:
        cta = next(iter(ElementFilter(marker="simple-generate")))
    assert "vg-cta" in cta.classes and "bg-primary" not in cta.classes
