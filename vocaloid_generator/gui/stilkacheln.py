# stilkacheln.py – Den Stil als Kachel wählen (1.17.0)
#
# Bis 1.16 stand der Stil in einer Klappliste: nur Namen, ohne zu sagen, wie er klingt. Jetzt zeigt die einfache Ansicht
# alle Stile auf einmal, jede Kachel mit Farbe, Symbol, Tempo und ein paar Worten zum Klang.
from typing import Callable

from nicegui import ui

from preset_manager import PRESETS
from styles import STYLES

# Stil → (Symbol, Farbe, wie er klingt)
LOOKS = {
    "J-Pop Energy": ("bolt", "#ff4f8b", "Anime-Opening, Gitarren, schnell"),
    "Dark Vocaloid": ("nights_stay", "#8b6cf6", "düster, dramatisch, getrieben"),
    "Ballade": ("water_drop", "#60a5fa", "Klavier, Streicher, gefühlvoll"),
    "Rock": ("whatshot", "#f97316", "Powerchords, rau, direkt"),
    "City Pop": ("location_city", "#22d3ee", "80er, Funk-Bass, Bläser"),
    "Future Bass": ("waves", "#a78bfa", "breite Synths, weich und riesig"),
    "Kawaii Chiptune": ("videogame_asset", "#f472b6", "8-Bit, süß, hüpfend"),
    "Drum and Bass": ("speed", "#34d399", "schnelle Breaks, tiefer Bass"),
    "Lo-Fi": ("local_cafe", "#d6a06a", "ruhig, warm, zum Entspannen"),
    "Idol-Pop": ("star", "#fbbf24", "strahlend, tanzbar, Rufe"),
    "Wafuu-Rock": ("temple_buddhist", "#ef4444", "japanische Klänge, Gitarren"),
    "Electro-Swing": ("theater_comedy", "#eab308", "Jazz der 30er, Club-Beat"),
    "Hyperpop": ("auto_awesome", "#e879f9", "grell, laut, überdreht"),
}
PLAIN = ("music_note", "#8b6cf6", "")


def tempo(style: str) -> int:
    return int(PRESETS.get(style, {}).get("bpm", 0))


def style_tiles(settings, on_pick: Callable[[], None]) -> Callable[[], None]:
    """Die Kacheln aller Stile; Rückgabe: refresh(), damit die gewählte stimmt, wenn der Stil woanders wechselt."""
    tiles = {}

    def paint() -> None:
        for name, tile in tiles.items():
            chosen = name == settings.style
            tile.classes(add="on" if chosen else "", remove="" if chosen else "on")
            tile.props(f'aria-pressed={"true" if chosen else "false"}')

    def pick(name: str) -> None:
        if name == settings.style:
            return
        settings.style = name
        paint()
        on_pick()

    with ui.element("div").classes("vg-tiles").mark("style-tiles"):
        for name in STYLES:
            icon, color, feel = LOOKS.get(name, PLAIN)
            with ui.element("div").classes("vg-tile").style(f"--tile: {color}").mark(f"style-tile-{name}") \
                    .props('role=button tabindex=0') \
                    .on("click", lambda _, n=name: pick(n)).on("keydown.enter", lambda _, n=name: pick(n)) as tile:
                ui.icon(icon).classes("vg-tile-icon")
                with ui.element("div").classes("vg-tile-text"):
                    ui.label(name).classes("vg-tile-name")
                    ui.label(feel).classes("vg-tile-feel")
                if tempo(name):
                    ui.label(f"{tempo(name)}").classes("vg-tile-bpm").tooltip(f"typisches Tempo: {tempo(name)} BPM")
            tiles[name] = tile
    paint()
    return paint
