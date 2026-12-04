# einfach.py – Die einfache Ansicht (1.6.0): Stil, Stimmung, Stimme, Länge, Qualität, Text und ein Knopf
#
# Alle anderen Einstellungen bleiben, wie sie in der Profi-Ansicht (den Tabs) stehen. Die Qualität gilt nur hier
# (qualitaet.py): Wer in der Profi-Ansicht erzeugt, bekommt genau seine Schalter.
from typing import Callable

from nicegui import ui

import laufzeit
import qualitaet
from gui import labels
from settings import SongSettings
from styles import STYLES

MOODS = {0.0: "ruhig", 0.25: "sanft", 0.5: "normal", 0.75: "kräftig", 1.0: "wild"}


def length_of(sections: list) -> str:
    """Welche Vorlage (Kurz, Standard, Lang wie im Tab Song) ein Ablauf ist; „“, wenn er eigen ist."""
    return next((name for name, order in labels.STRUCTURES.items() if list(sections) == order), "")


def mood_name(value: float) -> str:
    return MOODS[min(MOODS, key=lambda m: abs(m - value))]


def estimate(settings: SongSettings, quality: str) -> str:
    """„zuletzt etwa 4 Min.“ aus früheren Läufen dieser Stufe; leer, solange es keine gibt."""
    seconds = laufzeit.typical(run_kind(settings, quality))
    if seconds is None:
        return ""
    return f"zuletzt etwa {max(1, round(seconds / 60))} Min." if seconds >= 60 else f"zuletzt etwa {seconds:.0f} s"


def run_kind(settings: SongSettings, quality: str) -> str:
    """Die Art des Laufs für die Restzeit: wie laufzeit.kind, dazu die Stufe."""
    return f"{laufzeit.kind(qualitaet.apply(settings, quality), 1, False)}|{quality}"


def simple_panel(s: SongSettings, singers: Callable[[], list], on_generate: Callable, on_duel: Callable,
                 on_build_text: Callable, on_hooks: Callable = None,
                 on_werkstatt: Callable = None) -> Callable[[], None]:
    """Baut die einfache Ansicht; Rückgabe: refresh() für Stimmen, Länge und Zeitschätzung."""
    from gui.panels import favorite_voice, seed_notice

    def style_changed() -> None:
        from preset_manager import preset_settings
        new = preset_settings(s.style, s)
        if new is not None:            # Tempo, Tonart und Lautstärken wie für den Stil typisch, die Länge bleibt
            s.bpm, s.key, s.scale = new.bpm, new.key, new.scale
            for ch, data in new.channels.items():
                s.channels[ch].volume, s.channels[ch].pan = data.volume, data.pan
        favorite_voice(s)
        seed_notice(s)
        refresh()

    def length_changed(value) -> None:
        if value in labels.STRUCTURES:
            s.active_sections = list(labels.STRUCTURES[value])

    from gui.aussehen import bubble, explain, option

    def step(number: int, title: str, about: str) -> None:
        with ui.row().classes("w-full items-center no-wrap gap-3"):
            ui.label(str(number)).classes("vg-step-number")
            with ui.column().classes("gap-0 col"):
                ui.label(title).classes("vg-step-title")
                ui.label(about).classes("vg-card-about vg-help")

    with ui.column().classes("w-full gap-3").mark("simple-panel"):
        # 1.15.0: dieselbe Einleitung wie in den anderen Tabs, die drei Schritte als eigene Karten
        with ui.element("div").classes("vg-hero"):
            bubble("auto_awesome", "pink")
            with ui.column().classes("gap-0 col"):
                ui.label("Dein Song in drei Schritten").classes("vg-intro-title").mark("simple-workflow-title")
                ui.label("1. Stil und Stimme wählen  ·  2. Text prüfen  ·  3. Refrain wählen oder Song erzeugen") \
                    .classes("vg-intro-text").mark("simple-workflow-steps")
                ui.label("Hier stellst du nur das Wichtigste ein. Alles andere steht unter „Profi“ oben und bleibt, "
                         "wie es dort eingestellt ist.").classes("vg-intro-tip vg-help")
        with ui.column().classes("vg-step"):
            step(1, "Stil und Stimme", "Wie der Song klingen soll, wer singt und wie lang er wird.")
            ui.select(list(STYLES), label="Stil").bind_value(s, "style").classes("w-full").mark("simple-style") \
                .on("update:model-value", lambda: ui.timer(0.05, style_changed, once=True))
            explain("Der Stil bringt Band, Klang, Tempo und Tonart mit, z. B. Rock, Ballade oder Kawaii Chiptune.")
            with ui.row().classes("w-full items-center no-wrap gap-3"):
                ui.label("Stimmung").classes("w-24 vg-label")
                ui.label("ruhig").classes("text-caption text-grey-5")
                ui.slider(min=0, max=1, step=0.05).bind_value(s, "mood").classes("col").mark("simple-mood") \
                    .tooltip("Ruhig: weicheres Schlagzeug, weniger Fills, schlankere Besetzung. Wild: härter, mehr "
                             "Fills und Becken, alle spielen mit")
                ui.label("wild").classes("text-caption text-grey-5")
            explain("Ruhig: weicheres Schlagzeug, weniger Fills, schlankere Besetzung. Wild: härter, mehr Fills und "
                    "Becken, alle spielen mit.")
            voice = ui.select([s.singer], label="Stimme").bind_value(s, "singer").classes("w-full") \
                .mark("simple-singer")
            option(s, "voice_rotation", "Stimme je Song abwechseln", "Jeder neue Song singt mit einer passenden "
                   "installierten Stimme; die gewählte kommt am öftesten.", marker="simple-voice-rotation")
            with ui.row().classes("w-full items-center flex-wrap gap-3"):
                ui.label("Länge").classes("w-24 vg-label")
                length = ui.toggle(list(labels.STRUCTURES), value=length_of(s.active_sections) or None,
                                   on_change=lambda e: length_changed(e.value)).props("no-caps dense") \
                    .mark("simple-length")
            explain("Kurz: Intro, Strophe, Pre-Chorus, Refrain, Outro. Standard: zwei Strophen, Bridge und drei "
                    "Refrains. Lang: dazu Build-up, Drop und ein doppelter Refrain am Schluss.")
            with ui.row().classes("w-full items-center flex-wrap gap-3"):
                ui.label("Qualität").classes("w-24 vg-label")
                ui.toggle(list(qualitaet.PRESETS)).bind_value(s, "quality").props("no-caps dense") \
                    .on_value_change(lambda: refresh()).mark("simple-quality")
            quality_hint = ui.label().classes("text-caption text-grey-5").mark("simple-quality-hint")
        with ui.column().classes("vg-step"):
            step(2, "Text", "Der japanische Text, den die Stimme singt. Eine Überschrift wie [Verse] oder [Chorus] "
                 "pro Abschnitt.")
            with ui.row().classes("w-full items-center no-wrap"):
                ui.label().bind_text_from(s, "lyrics", backward=lambda text: "Text eingetragen" if (text or "").strip()
                                          else "Noch kein Text eingetragen") \
                    .classes("text-caption text-grey-5").mark("simple-text-status")
                ui.space()
                ui.button("Text bauen", icon="edit_note", on_click=lambda: on_build_text()) \
                    .props("outline dense no-caps").mark("simple-build-text") \
                    .tooltip("Thema und Stimmung wählen: die App setzt einen japanischen Text mit Romaji und Deutsch "
                             "zusammen, ohne KI")
            ui.textarea(placeholder="[Verse]\n…\n[Chorus]\n…").bind_value(s, "lyrics").props("outlined autogrow") \
                .classes("w-full").style("max-height: 16rem; overflow: auto").mark("simple-lyrics")
            explain("Kein Japanisch? „Text bauen“ setzt einen Text aus fertigen Zeilen zusammen, mit Romaji und "
                    "deutscher Übersetzung.")
        with ui.column().classes("vg-step"):
            step(3, "Song machen", "Erst einen Refrain aussuchen, oder gleich den ganzen Song erzeugen.")
            with ui.row().classes("w-full items-center gap-2"):
                if on_hooks is not None:
                    ui.button("1. Refrain auswählen", icon="queue_music", on_click=lambda: on_hooks()) \
                        .props("outline no-caps").mark("simple-hooks") \
                        .tooltip("Drei kurze Melodien mit schlichter Begleitung anhören und eine davon nehmen")
                ui.button("Song machen", icon="auto_awesome", on_click=lambda: on_generate(), color=None) \
                    .props("unelevated size=lg no-caps").classes("col vg-cta").mark("simple-generate")
                ui.button("Hör-Duell", icon="hearing", on_click=lambda: on_duel()).props("outline no-caps") \
                    .mark("simple-duel").tooltip("Zwei Fassungen blind vergleichen: die App lernt, was dir gefällt")
            if on_hooks is not None:
                explain("Wähle zuerst eine Melodie, die dir gefällt. Mit „nehmen“ baust du den Song darum auf. "
                        "„Song machen“ erzeugt auch direkt einen Song. Im Hör-Duell vergleichst du blind zwei "
                        "Fassungen, und die App lernt, was dir gefällt.")
        if on_werkstatt is not None:          # 1.13.0
            with ui.row().classes("w-full items-center no-wrap gap-3 vg-step"):
                bubble("construction")
                with ui.column().classes("gap-0 col"):
                    ui.label("Lieber selbst bauen?").classes("vg-step-title")
                    ui.label("In der Werkstatt baust du den Song Schritt für Schritt und Part für Part, mit Fragen.") \
                        .classes("vg-card-about")
                ui.button("Song selbst bauen", icon="construction", on_click=lambda: on_werkstatt()) \
                    .props("outline no-caps").mark("simple-werkstatt")

    def refresh() -> None:
        names = sorted(set(singers()) | {s.singer})
        voice.set_options(names, value=s.singer)
        length.set_value(length_of(s.active_sections) or None)
        when = estimate(s, s.quality)
        quality_hint.set_text(f"{qualitaet.DESCRIPTIONS[s.quality]}{f' ({when})' if when else ''}")

    refresh()
    return refresh


def switch_names(client) -> dict[str, str]:
    """Feld → Beschriftung aller Schalter dieser Seite (die mit „switch-Feld“ markierten), auch ausgeblendeter."""
    names = {}
    for element in list(client.elements.values()):
        for marker in element._markers:
            text = getattr(element, "text", "")
            if marker.startswith("switch-") and isinstance(text, str) and text:
                names.setdefault(marker[len("switch-"):], text.split(":")[0])
    return names


def _chords(chords: dict) -> str:
    from song_character import SECTION_NAMES
    return ", ".join(f"{SECTION_NAMES.get(kind, kind)} {'–'.join(map(str, steps))}"
                     for kind, steps in chords.items() if steps)


def song_info(host, entry, current: SongSettings, names: dict[str, str]) -> None:
    """„Was steckt in diesem Song?“: Grundwerte, was gewürfelt wurde, welche Schalter an und aus waren und was heute
    anders eingestellt ist."""
    from dataclasses import fields

    from gui.page import describe
    from song_character import Character
    s = entry.settings
    switches = {f: label for f, label in sorted(names.items(), key=lambda x: x[1].lower())
                if isinstance(getattr(s, f, None), bool)}
    on = [label for f, label in switches.items() if getattr(s, f)]
    off = [label for f, label in switches.items() if not getattr(s, f)]
    basics = {"style": "Stil", "bpm": "Tempo", "key": "Tonart", "scale": "Tonleiter", "singer": "Stimme",
              "vocal_engine": "Gesang mit"}
    differs = [f"{label}: damals {getattr(s, f)}, jetzt {getattr(current, f)}"
               for f, label in {**basics, **switches}.items()
               if hasattr(current, f) and getattr(s, f) != getattr(current, f)]
    character = entry.character or {}
    known = {f.name for f in fields(Character)}
    rolled = Character(**{k: v for k, v in character.items() if k in known}).describe() if character else ""
    length = length_of(s.active_sections) or f"{len(s.active_sections)} Teile"
    with host, ui.dialog() as dialog, ui.card().classes("w-[34rem]").mark("song-info"):
        ui.label("Was steckt in diesem Song?").classes("text-h6")
        ui.label(describe(s)).classes("text-body2")
        ui.label(f"Stimme {s.singer} ({s.vocal_engine}) · Länge {length}").classes("text-caption text-grey-5")
        with ui.scroll_area().style("height: 50vh"):
            if rolled:
                ui.label("Gewürfelt").classes("text-subtitle2 q-mt-sm")
                ui.label(rolled).classes("text-caption").mark("song-info-rolled")
            if character.get("chords"):
                ui.label(f"Akkorde: {_chords(character['chords'])}").classes("text-caption")
            ui.label(f"An ({len(on)})").classes("text-subtitle2 q-mt-sm")
            ui.label(", ".join(on) or "–").classes("text-caption").mark("song-info-on")
            ui.label(f"Aus ({len(off)})").classes("text-subtitle2 q-mt-sm")
            ui.label(", ".join(off) or "–").classes("text-caption").mark("song-info-off")
            ui.label("Anders als jetzt").classes("text-subtitle2 q-mt-sm")
            if differs:
                for line in differs:
                    ui.label(line).classes("text-caption").mark("song-info-differs")
            else:
                ui.label("Nichts: der Song entstand mit deinen jetzigen Einstellungen.").classes("text-caption")
        with ui.row().classes("w-full justify-end"):
            ui.button("Schließen", on_click=dialog.close).props("flat").mark("song-info-close")
    dialog.open()

