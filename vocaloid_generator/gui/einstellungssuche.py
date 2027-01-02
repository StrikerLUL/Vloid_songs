# einstellungssuche.py – „Wo war noch mal …?“: alle Schalter und Regler durchsuchen (1.17.0)
#
# Die App hat über hundert Schalter in acht Tabs und vielen Gruppen. aussehen.option, slider_row und group melden sich
# beim Bauen in einem Verzeichnis an; das Suchfeld über den Tabs findet sie nach Name und Erklärung, ein Klick
# öffnet Tab und Gruppe und lässt die Stelle kurz aufleuchten.
import re
from typing import Callable

from nicegui import ui

from gui import aussehen

MAX_HITS = 8


def plain(text: str) -> str:
    """Kleingeschrieben, ohne Umlaute und Satzzeichen: „Höhen“ findet man auch mit „hoehen“."""
    text = text.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.replace(a, b)
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def search(entries: list, query: str) -> list:
    """Die besten Treffer: alle Wörter müssen vorkommen, ein Treffer im Namen zählt mehr als einer in der Erklärung."""
    words = plain(query).split()
    if not words:
        return []
    found = []
    for k, entry in enumerate(entries):
        title, rest = plain(entry.title), plain(f"{entry.about} {entry.group_title}")
        if not all(w in title or w in rest for w in words):
            continue
        points = sum(3 * (w in title) + 2 * title.startswith(w) + any(t.startswith(w) for t in title.split())
                     for w in words)
        found.append((-points, k, entry))
    return [entry for _, _, entry in sorted(found, key=lambda f: f[:2])[:MAX_HITS]]


def search_box(open_tab: Callable[[str], None]):
    """Suchfeld mit Trefferliste; Rückgabe: die Hülle (die einfache Ansicht blendet sie aus)."""
    client = ui.context.client

    def go(entry) -> None:
        field.set_value("")
        open_tab(entry.tab)
        if entry.group is not None:
            entry.group.expansion.open()
        target = entry.element.html_id
        # der Tab und die Gruppe fahren erst auf, dann hinscrollen
        client.run_javascript(f"""setTimeout(() => {{
            const e = document.getElementById('{target}');
            if (!e) return;
            e.scrollIntoView({{behavior: 'smooth', block: 'center'}});
            e.classList.add('vg-found');
            setTimeout(() => e.classList.remove('vg-found'), 2600);
        }}, 450)""")

    def show() -> None:
        hits.clear()
        query = (field.value or "").strip()
        hits.set_visibility(len(query) >= 2)
        if len(query) < 2:
            return
        found = search(aussehen.entries(client.id), query)
        with hits:
            if not found:
                ui.label("Nichts gefunden. Versuch ein anderes Wort, z. B. „Hall“, „Atmer“ oder „Bass“.") \
                    .classes("vg-help q-pa-sm").mark("search-empty")
            for entry in found:
                with ui.element("div").classes("vg-hit").mark("search-hit").props("role=button tabindex=0") \
                        .on("click", lambda _, e=entry: go(e)).on("keydown.enter", lambda _, e=entry: go(e)):
                    ui.label(entry.title).classes("vg-hit-title")
                    place = aussehen.TABS[entry.tab][1] + (f" › {entry.group_title}" if entry.group_title else "")
                    ui.label(place).classes("vg-hit-place")

    with ui.element("div").classes("vg-search").mark("settings-search") as box:
        field = ui.input(placeholder="Einstellung suchen, z. B. Hall, Atmer, Bass …", on_change=show) \
            .props("dense outlined clearable debounce=150").classes("w-full").mark("settings-search-field")
        with field.add_slot("prepend"):
            ui.icon("search")
        hits = ui.element("div").classes("vg-hits").mark("search-hits")
        hits.set_visibility(False)
    return box
