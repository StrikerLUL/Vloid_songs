# werkstatt.py (gui) – Die Song-Werkstatt (1.13.0): den Song geführt Schritt für Schritt und Part für Part bauen
#
# Sieben Schritte: Idee, Stil und Klang, Aufbau, Part für Part, Gesang, Mix, Fertig. „Einfach“ zeigt je Schritt nur
# das Wichtigste mit guten Vorschlägen, „Profi“ alle Regler. Die Werkstatt ändert die Einstellungen der Seite: was hier
# entsteht, steht auch in den Tabs, und „Song machen“ erzeugt genau diesen Song. Wie Skizzen, Varianten, Besetzung je
# Part und Baupläne funktionieren, steht in werkstatt.py.
#
# 1.14.0: Mit „Fragen“ beginnt jeder Schritt mit ein paar Fragen, eine nach der anderen (werkstatt_fragen.py); im
# Schritt „Part für Part“ jeder Part für sich, Melodie und Akkorde im Duell zweier Fassungen. Nach der letzten Frage
# steht da, was feststeht; die Regler von 1.13.0 liegen darunter unter „Feinschliff“. Darüber der Steckbrief des Songs.
import hashlib
import json
import logging
import os
import random
from dataclasses import dataclass, field
from typing import Callable, Optional

from nicegui import run, ui

import cancel
import config
import spannung
import textbaukasten
import werkstatt as ws
import werkstatt_fragen as wf
from gui import labels
from settings import INSTRUMENTS, KEYS, MASTER_TARGETS, SongSettings
from styles import STYLES

log = logging.getLogger(__name__)

TEMPO_STEP = 10                     # so viel schneller oder langsamer machen die Knöpfe der einfachen Werkstatt
SIMPLE_MIX = ("vocals", "drums", "bass", "piano", "guitar", "synth", "strings")
PROFI_MIX = ("vocals",) + tuple(i for i in INSTRUMENTS)
ENERGY_WORDS = ((0.3, "sehr ruhig"), (0.5, "ruhig"), (0.7, "mittel"), (0.85, "kräftig"), (1.01, "volle Kraft"))
STATUS_COLORS = {"gut": "text-green-5", "schnell": "text-amber-5", "zu viel": "text-red-5", "wenig": "text-grey-5"}


@dataclass
class Werkzeuge:
    """Was die Werkstatt von der Seite braucht."""
    job: object                                     # page.Job: immer nur ein Lauf auf einmal
    set_busy: Callable[[bool], None]
    play: Callable                                  # async (Name, WAV)
    generate: Callable                              # async (**kwargs) wie page.generate
    singers: Callable[[], list]
    save_settings: Callable[[], None]
    host: object                                    # wo Dialoge entstehen
    changed: Callable[[], None] = field(default=lambda: None)     # andere Tabs auffrischen (Text, Einfach)


def energy_word(value: float) -> str:
    return next(word for limit, word in ENERGY_WORDS if value < limit)


def stamp(settings) -> str:
    """Fingerabdruck dessen, was die Noten ändert: ist er gleich, gilt die letzte Analyse noch."""
    data = ws.song_fields(settings)
    data["channels"] = {k: [v.get("style"), v.get("enabled")] for k, v in (data.get("channels") or {}).items()}
    return hashlib.sha1(json.dumps(data, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def werkstatt_panel(s: SongSettings, tools: Werkzeuge) -> Callable[[], None]:
    """Baut die Werkstatt; Rückgabe: refresh() für den Tab-Wechsel."""
    from gui.panels import hint, section_title
    meta = ws.last()
    if meta.theme not in textbaukasten.THEMES:
        meta.theme = "liebe"
    if meta.text_mood not in textbaukasten.MOODS:
        meta.text_mood = "bittersüß"
    undo = ws.Rueckgaengig()
    cache = {"analyse": None, "stamp": "", "tried": "", "variants": None, "variant_for": "", "variant_stamp": "",
             "casting": None, "typing": "",
             # 1.14.0, Fragen: welche Frage je Schritt oder Part gezeigt wird, Schritte ohne Fragen, was die letzte
             # Antwort eingestellt hat, was man danach anhören kann, das laufende Duell
             "frage": {}, "skip": set(), "said": "", "listen": None, "duel": None, "alle_stile": False,
             "singers": None}

    # ── Hilfen ─────────────────────────────────────────────────────────────────────────────────────────────────────
    def keep() -> None:
        ws.remember(meta)

    def push(label: str) -> None:
        """Vor einer Änderung: Song und Werkstatt merken, damit Rückgängig beides zurückholt."""
        undo.push(s, label, meta)

    def singers() -> tuple:
        if cache["singers"] is None:
            cache["singers"] = tuple(tools.singers())
        return cache["singers"]

    def undo_state() -> None:
        undo_button.set_enabled(len(undo) > 0)
        undo_button.tooltip(f"Rückgängig: {undo.last}" if len(undo) else "Nichts rückgängig zu machen")

    def after(refresh: bool = True) -> None:
        undo_state()
        tools.changed()
        keep()
        if refresh:
            content.refresh()

    def change(label: str, **values) -> None:
        push(label)
        for name, value in values.items():
            setattr(s, name, value)
        after()

    def fixed() -> SongSettings:
        """Die Einstellungen mit festem Seed (die Werkstatt braucht ihn, damit der Song zwischen Skizzen bleibt)."""
        if s.seed is None:
            new = ws.ensure_seed(s)
            s.taste_snapshot, s.seed = new.taste_snapshot, new.seed
        return s.model_copy(deep=True)

    def heard(base: SongSettings) -> SongSettings:
        """So, wie „Song machen“ ihn erzeugt: in der einfachen Ansicht mit ihrer Qualitätsstufe („Schnell“ sucht keine
        beste Melodie), sonst wie eingestellt. Sonst klänge die Skizze anders als der fertige Song."""
        if not s.simple_view:
            return base
        import qualitaet
        return qualitaet.apply(base)

    def selected() -> Optional[ws.Part]:
        found = ws.parts(s)
        if not found:
            return None
        meta.selected = min(meta.selected, len(found) - 1)
        return found[meta.selected]

    def info(part: ws.Part):
        analysis = cache["analyse"]
        return analysis.part(part.key) if analysis is not None else None

    def fresh_analysis() -> bool:
        return cache["analyse"] is not None and cache["stamp"] == stamp(s)

    async def background(work: Callable, what: str):
        """work(report) im Hintergrund, mit der Sperre der Seite (es läuft immer nur ein Lauf). None bei Fehlern."""
        from gui.page import CANCELLED, JOB_FAILED
        job = tools.job
        if job.blocked():
            return None
        job.start()
        tools.set_busy(True)
        try:
            return await run.io_bound(work, job.report)
        except cancel.Cancelled:
            job.report(job.fraction, CANCELLED)
            ui.notify("Abgebrochen.", type="warning")
        except ValueError as e:
            job.report(job.fraction, JOB_FAILED)
            ui.notify(str(e), type="warning", multi_line=True)
        except Exception as e:  # noqa: BLE001 – jeder Fehler gehört ins Protokoll und auf den Schirm
            log.exception("Werkstatt: %s fehlgeschlagen: %s", what, e)
            job.report(job.fraction, JOB_FAILED)
            ui.notify(f"{what} ging nicht: {e}", type="negative", multi_line=True)
        finally:
            job.running = False
            tools.set_busy(False)
        return None

    async def listen(key: Optional[str] = None) -> None:
        """Skizze eines Parts (oder des ganzen Songs) in wenigen Sekunden, ohne Gesang: die Melodie spielt ein Synth."""
        base = fixed()
        current = heard(base)
        found = await background(lambda report: ws.skizze(current, key, None, report), "Skizze")
        if not found:
            return
        path, analysis = found
        cache.update(analyse=analysis, stamp=stamp(base))
        content.refresh()
        name = ws.names(s).get(key, "ganzer Song") if key else "ganzer Song"
        await tools.play(f"Skizze: {name}", path)

    async def update_map() -> None:
        base = fixed()
        current = heard(base)

        def work(report):
            report(0.1, "Werkstatt: Song-Karte...")
            return ws.analyse(current)
        found = await background(work, "Song-Karte")
        if found is not None:
            cache.update(analyse=found, stamp=stamp(base))
            content.refresh()

    async def variants(part: str, key: str) -> None:
        current = heard(fixed())
        found = await background(lambda report: ws.varianten(current, part, key, 3, report), "Varianten")
        if not found:
            return
        cache.update(variants=found, variant_for=f"{part}|{key}", variant_stamp=stamp(s))
        content.refresh()
        await tools.play(f"{ws.names(s).get(key, key)}: jetzt", found[0].path)

    def take_variant(v: ws.Variante) -> None:
        cache["variants"] = None
        if v.updates:
            change(f"Variante {v.label}", **v.updates)
            ui.notify(f"Variante {v.label} genommen. Sie gilt in allen Parts dieser Art.", type="positive")
        else:
            content.refresh()

    def go(step: int) -> None:
        meta.step = max(0, min(step, len(ws.STEPS) - 1))
        cache["frage"].pop(ws.STEP_KEYS[meta.step], None)      # dort weiter, wo noch eine Frage offen ist
        cache.update(said="", listen=None, duel=None)
        tools.save_settings()
        keep()
        content.refresh()

    def go_to(step_key: str, key: str = "") -> None:
        if key:
            index = next((p.index for p in ws.parts(s) if p.key == key), None)
            if index is not None:
                meta.selected = index
        go(ws.STEP_KEYS.index(step_key))

    # ── Kopf: Modus, Rückgängig, Baupläne ──────────────────────────────────────────────────────────────────────────
    def do_undo() -> None:
        found = undo.pop()
        if found is None:
            return
        label, data = found
        ws.restore(s, data)
        if ws.META_KEY in data:                                 # die Werkstatt dazu, nur Schritt und Part bleiben
            old = ws.Werkstatt.model_validate(data[ws.META_KEY])
            for attr in ws.Werkstatt.model_fields:
                if attr not in ("step", "selected"):
                    setattr(meta, attr, getattr(old, attr))
        cache.update(variants=None, duel=None, said="")
        ui.notify(f"Rückgängig: {label}")
        after()

    def save_dialog() -> None:
        with tools.host, ui.dialog() as dialog, ui.card().classes("w-96").mark("ws-save-dialog"):
            ui.label("Bauplan speichern").classes("text-h6")
            name = ui.input("Name", value=meta.name or ws.title_of(s.lyrics) or s.style).classes("w-full") \
                .mark("ws-save-name")
            hint("Ein Bauplan ist alles, woraus die App den Song wieder baut: Seed, Ablauf, Text, Akkorde, Varianten, "
                 "Besetzung, Stimme und Mix, dazu wo du in der Werkstatt stehst. Ohne Audio und ohne Pfade.")

            def save() -> None:
                try:
                    meta.name = ws.save(name.value or "", fixed(), meta)
                except (ValueError, OSError) as e:
                    ui.notify(f"Nicht gespeichert: {e}", type="warning")
                    return
                keep()
                dialog.close()
                ui.notify(f"Bauplan „{meta.name}“ gespeichert", type="positive")

            with ui.row().classes("w-full justify-end"):
                ui.button("Abbrechen", on_click=dialog.close).props("flat no-caps")
                ui.button("Speichern", icon="save", on_click=save).props("unelevated no-caps").mark("ws-save-ok")
        dialog.open()

    def load_dialog() -> None:
        with tools.host, ui.dialog() as dialog, ui.card().classes("w-[28rem]").mark("ws-load-dialog"):
            ui.label("Bauplan laden").classes("text-h6")
            box = ui.column().classes("w-full gap-1")

            def rows() -> None:
                box.clear()
                found = ws.draft_names()
                with box:
                    if not found:
                        ui.label("Noch keine Baupläne gespeichert.").classes("text-caption")
                    for name in found:
                        with ui.row().classes("w-full items-center no-wrap"):
                            ui.label(name).classes("col")
                            ui.button("laden", icon="folder_open", on_click=lambda _, n=name: load(n)) \
                                .props("flat dense no-caps").mark(f"ws-load-{name}")
                            ui.button(icon="delete", on_click=lambda _, n=name: (ws.delete(n), rows())) \
                                .props("flat dense round").mark(f"ws-delete-{name}").tooltip("Bauplan löschen")

            def load(name: str) -> None:
                try:
                    new, loaded = ws.load(name, s)
                except (OSError, ValueError) as e:
                    ui.notify(f"Bauplan nicht lesbar: {e}", type="warning")
                    return
                push(f"Bauplan {name} laden")
                ws.restore(s, ws.song_fields(new))
                for attr in ws.Werkstatt.model_fields:
                    setattr(meta, attr, getattr(loaded, attr))
                cache.update(analyse=None, variants=None, casting=None)
                dialog.close()
                ui.notify(f"Bauplan „{name}“ geladen", type="positive")
                tools.save_settings()
                after()

            rows()
            with ui.row().classes("w-full justify-end"):
                ui.button("Schließen", on_click=dialog.close).props("flat no-caps")
        dialog.open()

    def fresh_dialog() -> None:
        with tools.host, ui.dialog() as dialog, ui.card().classes("w-96").mark("ws-fresh-dialog"):
            ui.label("Neu anfangen?").classes("text-h6")
            ui.label("Ein neuer Song: neue Melodien, kein Text, keine eigenen Akkorde und Besetzungen. Stil, Tempo, "
                     "Tonart, Stimme und Mix bleiben. Mit Rückgängig kommt der alte zurück.").classes("text-body2")

            def start() -> None:
                push("Neu anfangen")
                for name, value in ws.fresh(s).items():
                    setattr(s, name, value)
                theme, mood, kept = meta.theme, meta.text_mood, wf.after_fresh(meta)
                for attr, value in ws.Werkstatt(theme=theme, text_mood=mood, antworten=kept).model_dump().items():
                    setattr(meta, attr, value)
                cache.update(analyse=None, variants=None, casting=None, duel=None, said="", frage={})
                dialog.close()
                after()

            with ui.row().classes("w-full justify-end"):
                ui.button("Abbrechen", on_click=dialog.close).props("flat no-caps")
                ui.button("Neu anfangen", icon="restart_alt", on_click=start).props("unelevated no-caps") \
                    .mark("ws-fresh-ok")
        dialog.open()

    with ui.column().classes("w-full gap-2").mark("ws-panel") as panel:
        with ui.row().classes("w-full items-center gap-2"):
            ui.label("Song-Werkstatt").classes("text-h6")
            ui.space()
            ui.switch("Fragen").bind_value(s, "werkstatt_fragen").on_value_change(lambda: content.refresh()) \
                .props("dense color=secondary").mark("ws-fragen") \
                .tooltip("An: jeder Schritt beginnt mit Fragen, die Regler liegen unter „Feinschliff“. Aus: gleich "
                         "alle Regler")
            ui.toggle({False: "Einfach", True: "Profi"}).bind_value(s, "werkstatt_profi") \
                .on_value_change(lambda: content.refresh()).props("no-caps dense rounded toggle-color=secondary") \
                .mark("ws-mode").tooltip("Einfach: je Schritt das Wichtigste mit Vorschlägen. Profi: alle Regler")
            undo_button = ui.button(icon="undo", on_click=do_undo).props("flat round dense").mark("ws-undo")
            with ui.button(icon="folder").props("flat round dense").mark("ws-drafts").tooltip("Baupläne: den Song speichern, laden, neu anfangen"):
                with ui.menu():
                    ui.menu_item("Bauplan speichern …", on_click=save_dialog).mark("ws-save")
                    ui.menu_item("Bauplan laden …", on_click=load_dialog).mark("ws-load")
                    ui.menu_item("Neu anfangen …", on_click=fresh_dialog).mark("ws-fresh")
        timer_host = ui.element("div")

    # ── Schritt 1: Idee ────────────────────────────────────────────────────────────────────────────────────────────
    def words(theme: str) -> dict:
        out = {"": "eins vom Thema"}
        out.update({w.text: f"{textbaukasten.plain(w.text)} – {w.german}"
                    for w in textbaukasten.TITLE_WORDS.get(theme, [])})
        if meta.hook and meta.hook not in out:
            out[meta.hook] = textbaukasten.plain(meta.hook)
        return out

    def set_title(value: str) -> None:
        s.lyrics = ws.with_title(s.lyrics, value or "")

    def style_values() -> None:
        """Tempo, Tonart und Lautstärken, wie sie für den Stil typisch sind (wie die einfache Ansicht)."""
        from gui.panels import favorite_voice
        from preset_manager import preset_settings
        new = preset_settings(s.style, s)
        if new is not None:
            s.bpm, s.key, s.scale = new.bpm, new.key, new.scale
            for ch, data in new.channels.items():
                s.channels[ch].volume, s.channels[ch].pan = data.volume, data.pan
        favorite_voice(s)

    def surprise() -> None:
        push("Überrasch mich")
        rng = random.Random()
        s.style = rng.choice(list(STYLES))
        style_values()
        meta.theme = rng.choice(list(textbaukasten.THEMES))
        meta.text_mood = rng.choice(list(textbaukasten.MOODS))
        meta.hook = ""
        s.mood = rng.choice((0.25, 0.5, 0.75))
        s.seed, s.variations = None, {}
        fixed()
        ui.notify(f"{s.style}, {s.bpm} BPM, Text über {textbaukasten.THEMES[meta.theme]} ({meta.text_mood})",
                  type="info")
        after()

    def whole_text() -> None:
        from gui import textbau
        title = ws.title_of(s.lyrics)
        push("Text für den ganzen Song")

        def done() -> None:
            if title:
                s.lyrics = ws.with_title(s.lyrics, title)
            after()
        textbau.open_builder(tools.host, s, done)

    def step_idee() -> None:
        hint("Worum geht es, wie soll er heißen und wie soll er sich anfühlen? Alles lässt sich später ändern.")
        ui.input("Name des Songs", value=ws.title_of(s.lyrics), placeholder="z. B. Regen in Shibuya",
                 on_change=lambda e: set_title(e.value)).classes("w-full").mark("ws-title")
        ui.textarea("Worum geht es? (nur für dich, wird nicht gesungen)").bind_value(meta, "idea") \
            .props("autogrow outlined").classes("w-full").mark("ws-idea").on("blur", keep)
        section_title("Text")
        with ui.row().classes("w-full items-center gap-3"):
            ui.select(textbaukasten.THEMES, label="Thema", value=meta.theme,
                      on_change=lambda e: (setattr(meta, "theme", e.value), setattr(meta, "hook", ""),
                                           hook.set_options(words(e.value), value=""), keep())) \
                .classes("col").mark("ws-theme")
            ui.toggle(list(textbaukasten.MOODS)).bind_value(meta, "text_mood").props("no-caps dense") \
                .mark("ws-text-mood").on_value_change(keep)
        hook = ui.select(words(meta.theme), label="Titelwort (kommt im Refrain vor)", value=meta.hook,
                         on_change=lambda e: (setattr(meta, "hook", e.value or ""), keep())) \
            .classes("w-full").mark("ws-hook")
        hint("Den Text baust du später Part für Part, oder hier gleich für den ganzen Song. Eigener Text geht immer.")
        ui.button("Text für den ganzen Song bauen", icon="edit_note", on_click=whole_text) \
            .props("outline dense no-caps").mark("ws-whole-text")
        section_title("Musik")
        with ui.row().classes("w-full items-center gap-3"):
            ui.label("Stimmung").classes("w-24")
            ui.label("ruhig").classes("text-caption text-grey-5")
            ui.slider(min=0, max=1, step=0.05).bind_value(s, "mood").classes("col").mark("ws-mood")
            ui.label("wild").classes("text-caption text-grey-5")
        ui.button("Überrasch mich", icon="casino", on_click=surprise).props("unelevated no-caps color=secondary") \
            .mark("ws-surprise").tooltip("Zufälliger Stil mit seinem Tempo, Thema und Stimmung des Texts, neuer Song")

    # ── Schritt 2: Stil und Klang ──────────────────────────────────────────────────────────────────────────────────
    def choose_style(value: str) -> None:
        if not value or value == s.style:
            return
        push(f"Stil {value}")
        s.style = value
        style_values()
        after()

    def tempo(step: int) -> None:
        change("Tempo", bpm=max(40, min(260, s.bpm + step)))

    def step_stil() -> None:
        hint("Der Stil bestimmt Band, Klang und Groove. Melodien, Akkorde und Ablauf bleiben beim Wechsel, der Klang "
             "ändert sich.")
        ui.select(list(STYLES), value=s.style, label="Stil", on_change=lambda e: choose_style(e.value)) \
            .classes("w-full").mark("ws-style")
        ui.label(ws.STYLE_BLURBS.get(s.style, "")).classes("text-caption text-grey-4").mark("ws-style-blurb")
        if not s.werkstatt_profi:
            with ui.row().classes("w-full items-center gap-2"):
                ui.label("Tempo").classes("w-24")
                ui.button("langsamer", icon="remove", on_click=lambda: tempo(-TEMPO_STEP)) \
                    .props("outline dense no-caps").mark("ws-slower")
                ui.label(f"{s.bpm:g} BPM").classes("text-subtitle2").mark("ws-bpm-label")
                ui.button("schneller", icon="add", on_click=lambda: tempo(TEMPO_STEP)) \
                    .props("outline dense no-caps").mark("ws-faster")
                ui.button("typisch", icon="auto_fix_high",
                          on_click=lambda: (push("Typische Werte"), style_values(), after())) \
                    .props("flat dense no-caps").mark("ws-typical") \
                    .tooltip("Tempo, Tonart und Lautstärken, wie sie für den Stil typisch sind")
            with ui.row().classes("w-full items-center gap-2"):
                ui.label("Klangfarbe").classes("w-24")
                ui.toggle({"minor": "Moll (dunkler)", "major": "Dur (heller)"},
                          value=s.scale if s.scale in ("minor", "major") else None,
                          on_change=lambda e: e.value and e.value != s.scale and change("Dur oder Moll",
                                                                                         scale=e.value)) \
                    .props("no-caps dense").mark("ws-scale")
        else:
            with ui.grid(columns=2).classes("w-full gap-x-4"):
                ui.number("Tempo (BPM)", min=40, max=260, step=1, precision=0) \
                    .bind_value(s, "bpm", forward=lambda v: int(v or 120)).mark("ws-bpm")
                ui.select(list(KEYS), label="Tonart").bind_value(s, "key").mark("ws-key")
                ui.select(labels.SCALES, label="Tonleiter").bind_value(s, "scale").mark("ws-scale-profi")
                ui.select(labels.METERS, label="Takt").bind_value(s, "meter").mark("ws-meter")
            with ui.row().classes("w-full items-center no-wrap gap-3"):
                ui.switch("Mischen mit").bind_value(s, "style_blend").props("dense").mark("ws-blend")
                ui.select({"": "keinem zweiten Stil", **{n: n for n in STYLES}}).bind_value(s, "blend_style") \
                    .props("dense").classes("col").mark("ws-blend-style")
                ui.slider(min=0.1, max=0.5, step=0.05).bind_value(s, "blend_share").props("label dense") \
                    .classes("w-28").tooltip("Anteil des zweiten Stils")
            with ui.row().classes("w-full items-center gap-3"):
                ui.label("Swing").classes("w-24")
                ui.slider(min=0, max=0.5, step=0.01).bind_value(s, "swing").props("label").classes("col")
        listen_key = "Chorus#1" if "Chorus" in s.active_sections else None
        ui.button("So klingt der Refrain" if listen_key else "So klingt der Song", icon="hearing",
                  on_click=lambda: listen(listen_key)).props("unelevated no-caps color=secondary") \
            .mark("ws-listen-style").tooltip("Eine Skizze in wenigen Sekunden: Band aus dem SoundFont, die "
                                             "Gesangsmelodie als Synth. Der fertige Song klingt voller.")

    # ── Schritt 3: Aufbau ──────────────────────────────────────────────────────────────────────────────────────────
    def rebuild(order: list, label: str) -> None:
        try:
            updates, notes = ws.rearranged(s, order, meta.notes)
        except ValueError as e:
            ui.notify(str(e), type="warning")
            return
        push(label)
        meta.antworten = wf.after_rebuild(s, order, meta)       # die Antworten je Part bleiben bei ihrem Part
        for name, value in updates.items():
            setattr(s, name, value)
        meta.notes = notes
        cache.update(variants=None, duel=None)
        after()

    def set_bars(kind: str, bars: int) -> None:
        default = config.SECTION_CONFIG[kind]["bars"]
        change(f"Takte {labels.SECTIONS.get(kind, kind)}",
               section_bars={**{k: v for k, v in s.section_bars.items() if k != kind},
                             **({kind: bars} if bars != default else {})})

    def step_aufbau() -> None:
        from gui.panels import BAR_CHOICES
        hint("Die Reihenfolge der Parts. Text, Energie und Besetzung bleiben bei ihrem Part, wenn du ihn verschiebst.")
        with ui.row().classes("w-full items-center gap-1"):
            ui.label("Vorlage:").classes("text-caption")
            for name, kinds in ws.STRUCTURES.items():
                ui.button(name, on_click=lambda _, n=name, k=kinds: rebuild(ws.from_template(s, k), f"Vorlage {n}")) \
                    .props("outline dense no-caps").mark(f"ws-structure-{name}")
        names = ws.names(s)
        points = {p.key: p for p in spannung.points(s)}
        found = ws.parts(s)
        with ui.column().classes("w-full gap-0"):
            for p in found:
                with ui.row().classes("w-full items-center no-wrap gap-1").mark(f"ws-row-{p.index}"):
                    ui.label(f"{p.index + 1}.").classes("w-6 text-caption text-grey-5")
                    ui.label(names[p.key]).classes("col text-body2")
                    if p.kind in meta.locked:
                        ui.icon("lock", size="xs").classes("text-amber-5")
                    ui.label(f"{ws.clock(ws.seconds_of(s, p.kind))} · {energy_word(points[p.key].value)}") \
                        .classes("text-caption text-grey-5")
                    ui.button(icon="arrow_upward", on_click=lambda _, i=p.index: rebuild(ws.moved(s, i, -1),
                                                                                         "Part verschieben")) \
                        .props("flat round dense size=sm").mark(f"ws-up-{p.index}").set_enabled(p.index > 0)
                    ui.button(icon="arrow_downward", on_click=lambda _, i=p.index: rebuild(ws.moved(s, i, 1),
                                                                                           "Part verschieben")) \
                        .props("flat round dense size=sm").mark(f"ws-down-{p.index}") \
                        .set_enabled(p.index < len(found) - 1)
                    ui.button(icon="content_copy", on_click=lambda _, i=p.index: rebuild(ws.doubled(s, i),
                                                                                         "Part verdoppeln")) \
                        .props("flat round dense size=sm").mark(f"ws-copy-{p.index}") \
                        .tooltip("Noch einmal dahinter, mit Text, Energie und Besetzung")
                    ui.button(icon="delete", on_click=lambda _, i=p.index: rebuild(ws.removed(s, i), "Part löschen")) \
                        .props("flat round dense size=sm").mark(f"ws-del-{p.index}").set_enabled(len(found) > 1)
        with ui.row().classes("w-full items-center gap-1"):
            ui.label("Dazu:").classes("text-caption")
            kinds = [k for k in labels.SECTIONS if k != "Interlude"] if s.werkstatt_profi else ws.SIMPLE_KINDS
            for kind in kinds:
                ui.button(labels.SECTIONS.get(kind, kind),
                          on_click=lambda _, k=kind: rebuild(ws.inserted(s, k, ws.insert_at(s)),
                                                             f"{labels.SECTIONS.get(k, k)} dazu")) \
                    .props("flat dense no-caps").mark(f"ws-add-{kind}")
        ui.label(f"{len(found)} Parts, etwa {ws.clock(ws.duration(s))} lang").classes("text-subtitle2") \
            .mark("ws-length")
        if s.intro_riff and "Chorus" in s.active_sections:
            hint("Nach dem ersten Refrain fügt die App ein kurzes Zwischenspiel mit dem Intro-Riff ein.")
        if s.werkstatt_profi:
            section_title("Takte je Art (gilt für alle Parts dieser Art)")
            with ui.row().classes("w-full items-center gap-2"):
                for kind in dict.fromkeys(s.active_sections):
                    bars = sorted(set(BAR_CHOICES) | {ws.bars_of(s, kind)})
                    ui.select({b: f"{b} Takte" for b in bars}, value=ws.bars_of(s, kind),
                              label=labels.SECTIONS.get(kind, kind),
                              on_change=lambda e, k=kind: e.value != ws.bars_of(s, k) and set_bars(k, e.value)) \
                        .props("dense").classes("w-32").mark(f"ws-bars-{kind}")

    # ── Schritt 4: Part für Part ───────────────────────────────────────────────────────────────────────────────────
    def select(index: int) -> None:
        meta.selected = max(0, min(index, len(s.active_sections) - 1))
        found = selected()
        if found is not None:
            cache["frage"].pop(found.key, None)
        cache.update(said="", listen=None, duel=None)
        keep()
        content.refresh()

    def song_map(current: Optional[ws.Part]) -> None:
        names = ws.names(s)
        points = {p.key: p for p in spannung.points(s)}
        texts = {b.key for b in ws.split_blocks(s.lyrics)[1:] if b.text}
        with ui.row().classes("w-full no-wrap gap-1").style("overflow-x: auto").mark("ws-map"):
            for p in ws.parts(s):
                level = points[p.key].value
                chosen = current is not None and p.index == current.index
                border = "#ff4f8b" if chosen else "transparent"
                with ui.element("div").classes("column items-center justify-center q-px-xs") \
                        .style(f"flex: {ws.seconds_of(s, p.kind):.1f} 1 0; min-width: 2.6rem; height: 3.2rem; "
                               f"border-radius: 6px; cursor: pointer; border: 2px solid {border}; "
                               f"background: rgba(126, 87, 194, {0.2 + 0.7 * level:.2f})") \
                        .on("click", lambda _, i=p.index: select(i)).mark(f"ws-map-{p.index}") as box:
                    marks = ("🔒" if p.kind in meta.locked else "") + ("✎" if p.sung and (p.key in texts or
                                                                       spannung.key(p.kind, 1) in texts) else "")
                    ui.label(names[p.key]).classes("text-caption text-center").style("line-height: 1.1")
                    if marks:
                        ui.label(marks).classes("text-caption").style("line-height: 1")
                box.tooltip(f"{names[p.key]}: {ws.clock(ws.seconds_of(s, p.kind))}, Energie {energy_word(level)}")

    def set_energy(key: str, value: float) -> None:
        s.tension = spannung.draw(s, key, value)

    def chords_box(p: ws.Part, found) -> None:
        bank = ws.chord_bank(p.kind)
        section_title("Akkorde")
        if found is not None and found.chords:
            ui.label("Jetzt: " + " · ".join(found.chords)).classes("text-body2").mark("ws-chords-now")
        if bank != p.kind or bank not in ws.CHORD_KINDS:
            where = labels.SECTIONS.get(bank, bank)
            with ui.row().classes("items-center gap-2"):
                ui.label(f"{labels.SECTIONS.get(p.kind, p.kind)} spielt die Akkorde von {where}.") \
                    .classes("text-caption")
                target = next((q.index for q in ws.parts(s) if q.kind == bank), None)
                if target is not None:
                    ui.button(f"zu {where}", on_click=lambda _, i=target: select(i)).props("flat dense no-caps") \
                        .mark("ws-chords-goto")
            return
        own = s.custom_chords.get(bank, "")
        if own:
            ui.label(f"Eigene Akkorde: {ws.chord_names(own, s.key, s.scale)}").classes("text-caption text-amber-5") \
                .mark("ws-chords-own-now")
        hint(f"Gilt für alle Parts der Art {labels.SECTIONS.get(bank, bank)}. Vorschläge aus dem Stil:")
        with ui.row().classes("w-full gap-1"):
            for n, (roman, named) in enumerate(ws.chord_choices(s, bank)[:6 if s.werkstatt_profi else 4]):
                button = ui.button(named, on_click=lambda _, r=roman: change(f"Akkorde {labels.SECTIONS[bank]}",
                                                                              custom_chords={**s.custom_chords,
                                                                                             bank: r})) \
                    .props(f"{'unelevated color=secondary' if own == roman else 'outline'} dense no-caps") \
                    .mark(f"ws-chord-{n}")
                button.tooltip(roman)
        with ui.row().classes("w-full items-center gap-1"):
            if own:
                ui.button("wie der Stil", icon="restart_alt",
                          on_click=lambda: change(f"Akkorde {labels.SECTIONS[bank]}",
                                                  custom_chords={k: v for k, v in s.custom_chords.items()
                                                                 if k != bank})) \
                    .props("flat dense no-caps").mark("ws-chords-style")
            else:
                variant_button("chords", p, "3 andere Akkordfolgen")
        if s.werkstatt_profi:
            from song_plan import check_custom
            box = ui.input("Eigene Akkorde", value=own, placeholder="F G Em Am oder IV | V | iii | vi",
                           validation=lambda v: check_custom(v or "") or None) \
                .props("dense clearable").classes("w-full").mark("ws-chords-own")
            box.on("keydown.enter", lambda: commit_chords(bank, box.value))
            box.on("blur", lambda: commit_chords(bank, box.value))

    def commit_chords(kind: str, value: Optional[str]) -> None:
        from song_plan import check_custom
        value = (value or "").strip()
        if value == s.custom_chords.get(kind, "") or (value and check_custom(value)):
            return
        updated = {k: v for k, v in s.custom_chords.items() if k != kind}
        if value:
            updated[kind] = value
        change(f"Akkorde {labels.SECTIONS.get(kind, kind)}", custom_chords=updated)

    def variant_button(part: str, p: ws.Part, text: str) -> None:
        ui.button(text, icon="casino", on_click=lambda: variants(part, p.key)) \
            .props("outline dense no-caps").mark(f"ws-variants-{part}") \
            .tooltip("Drei neue Fassungen dieses Parts zum Anhören, neben der jetzigen; „nehmen“ übernimmt eine")
        variant_rows(part, p)

    def variant_rows(part: str, p: ws.Part) -> None:
        shown = cache["variants"]
        if shown and cache["variant_for"] == f"{part}|{p.key}" and cache["variant_stamp"] == stamp(s):
            with ui.row().classes("w-full items-center gap-1").mark(f"ws-variant-row-{part}"):
                for v in shown:
                    with ui.button_group().props("outline"):
                        ui.button(v.label, icon="play_arrow",
                                  on_click=lambda _, v=v: tools.play(f"{ws.names(s).get(p.key)}: {v.label}", v.path)) \
                            .props("outline dense no-caps").mark(f"ws-variant-play-{v.label}")
                        ui.button("behalten" if v.label == "jetzt" else "nehmen", icon="check",
                                  on_click=lambda _, v=v: take_variant(v)) \
                            .props("outline dense no-caps color=secondary").mark(f"ws-variant-take-{v.label}")

    def lineup_box(p: ws.Part, found) -> None:
        section_title("Wer spielt hier?")
        chosen = s.part_instruments.get(p.key)
        analysis = cache["analyse"]
        used = analysis.used if analysis is not None else [i for i in INSTRUMENTS if s.channels[i].enabled]
        playing = found.playing if found is not None else []
        if playing:
            ui.label("Jetzt: " + ", ".join(labels.CHANNELS.get(i, i) for i in playing)).classes("text-caption") \
                .mark("ws-playing")
        elif found is None:
            hint("Wer hier spielt, steht da, sobald die Song-Karte fertig ist (oder nach „Anhören“).")
        if not s.werkstatt_profi:
            current = "stil" if chosen is None else next(
                (name for name in ws.LINEUPS if name != "stil"
                 and ws.lineup(name, playing, used, p.sung) == chosen), None)
            ui.toggle(ws.LINEUPS, value=current,
                      on_change=lambda e: e.value and e.value != current and set_lineup(
                          p, ws.lineup(e.value, playing, used, p.sung))) \
                .props("no-caps dense").mark("ws-lineup")
        else:
            active = set(chosen if chosen is not None else playing)
            with ui.row().classes("w-full gap-1"):
                for inst in INSTRUMENTS:
                    on = inst in active
                    ui.button(labels.CHANNELS.get(inst, inst),
                              on_click=lambda _, i=inst, a=active: set_lineup(p, sorted(a ^ {i}))) \
                        .props(f"{'unelevated color=deep-purple-4' if on else 'outline'} dense no-caps") \
                        .mark(f"ws-inst-{inst}")
            if chosen is not None:
                ui.button("wie der Stil", icon="restart_alt", on_click=lambda: set_lineup(p, None)) \
                    .props("flat dense no-caps").mark("ws-lineup-style")
        hint("Gilt nur für diesen einen Part. Spielt ein Instrument hier sonst nicht, übernimmt es die Spielweise aus "
             "dem Refrain.")

    def set_lineup(p: ws.Part, chosen: Optional[list]) -> None:
        change(f"Besetzung {ws.names(s)[p.key]}", part_instruments=ws.with_instruments(s, p.key, chosen))

    def set_text(p: ws.Part, value: str) -> None:
        if cache["typing"] != p.key:
            push(f"Text {ws.names(s).get(p.key, p.key)}")
            cache["typing"] = p.key
            undo_button.set_enabled(True)
        s.lyrics = ws.with_part_text(s.lyrics, p.kind, p.occurrence, value, list(s.active_sections))
        if p.occurrence > 1 and (value or "").strip():
            s.numbered_lyrics = True

    def build_text(p: ws.Part) -> None:
        try:
            updates, hook = ws.part_text_built(s, meta.theme, meta.text_mood, meta.hook, p)
        except ValueError as e:
            ui.notify(str(e), type="warning")
            return
        if not meta.hook:
            meta.hook = hook
        change(f"Text {ws.names(s)[p.key]} gebaut", **updates)

    def text_box(p: ws.Part) -> None:
        section_title("Text")
        own_text, own = ws.part_text(s.lyrics, p.kind, p.occurrence)
        first = ws.names(s).get(spannung.key(p.kind, 1), "")
        shared = p.occurrence > 1 and not own
        if p.kind in ("Rap", "Spoken"):
            hint("Rap und Sprechen spricht die VOICEVOX-Sprechstimme; ohne Text bleibt der Part still.")
        elif shared and own_text:
            hint(f"Singt den Text von {first}. Schreib hier etwas, dann bekommt dieser Part seinen eigenen.")
        textarea = ui.textarea(value="" if shared else own_text,
                               placeholder=own_text if shared else "Japanischer Text, eine Zeile pro Phrase. "
                                                                   "Unter eine Zeile „> Übersetzung“ fürs Video") \
            .props("outlined autogrow").classes("w-full").mark("ws-text")
        textarea.on_value_change(lambda e: set_text(p, e.value))

        def left() -> None:
            # nur die Prüfung neu, nicht die ganze Werkstatt: sonst ginge ein Klick verloren, der das Feld verlässt
            cache["typing"] = ""
            undo_state()
            tools.changed()
            checks.refresh()

        textarea.on("blur", left)
        if p.kind in textbaukasten.ROLES:
            ui.button("Text für diesen Part bauen", icon="edit_note", on_click=lambda: build_text(p)) \
                .props("outline dense no-caps").mark("ws-text-build") \
                .tooltip(f"Aus dem Text-Baukasten: {textbaukasten.THEMES.get(meta.theme, meta.theme)}, "
                         f"{meta.text_mood}. Noch einmal drücken: andere Zeilen")

        @ui.refreshable
        def checks() -> None:
            text, mine = ws.part_text(s.lyrics, p.kind, p.occurrence)
            if not text.strip() or (p.occurrence == 1 and not mine):
                return
            for n, line in enumerate(ws.text_check(s, p.kind, text)):
                color = STATUS_COLORS.get(line.status, "")
                ui.label(f"{line.text} · {line.count} Silben, Platz {line.room}: {line.status}") \
                    .classes(f"text-caption {color}").mark(f"ws-text-line-{n}")
        checks()

    def take_dialog(target: ws.Part) -> None:
        drafts = ws.draft_names()
        if not drafts:
            ui.notify("Noch keine Baupläne gespeichert (oben rechts im Ordner-Menü).", type="info")
            return
        state = {"source": None}
        with tools.host, ui.dialog() as dialog, ui.card().classes("w-[28rem]").mark("ws-take-dialog"):
            ui.label(f"In {ws.names(s)[target.key]} holen").classes("text-h6")
            draft = ui.select(drafts, label="Aus Bauplan", value=drafts[0]).classes("w-full").mark("ws-take-draft")
            part = ui.select({}, label="Part").classes("w-full").mark("ws-take-part")
            what = ui.select(ws.TAKE, multiple=True, value=["text", "energy"], label="Was") \
                .props("use-chips").classes("w-full").mark("ws-take-what")
            hint("Akkorde und Melodie gelten danach für alle Parts dieser Art und werden in die Tonart des Songs "
                 "gerückt.")

            def load_parts() -> None:
                try:
                    state["source"], _ = ws.load(draft.value, s)
                except (OSError, ValueError) as e:
                    ui.notify(f"Bauplan nicht lesbar: {e}", type="warning")
                    return
                options = ws.names(state["source"])
                same = target.key if target.key in options else next(iter(options), None)
                part.set_options(options, value=same)

            async def take() -> None:
                source, key = state["source"], part.value
                if source is None or not key:
                    return
                chosen = set(what.value or [])
                folder = os.path.join(ws.folder(), "Melodien")
                current = heard(fixed())
                if chosen & {"chords", "melody"}:
                    found = await background(lambda report: ws.take_part(current, source, key, target.key, chosen,
                                                                         folder), "Holen")
                else:
                    found = ws.take_part(current, source, key, target.key, chosen, folder)
                if not found:
                    return
                updates, notes = found
                dialog.close()
                if updates:
                    change(f"{ws.names(s)[target.key]} aus {draft.value}", **updates)
                for note in notes or ["Übernommen."]:
                    ui.notify(note, type="info", multi_line=True)

            draft.on_value_change(load_parts)
            load_parts()
            with ui.row().classes("w-full justify-end"):
                ui.button("Abbrechen", on_click=dialog.close).props("flat no-caps")
                ui.button("Holen", icon="download", on_click=take).props("unelevated no-caps").mark("ws-take-ok")
        dialog.open()

    def toggle_lock(kind: str, on: bool) -> None:
        meta.locked = sorted(set(meta.locked) | {kind}) if on else [k for k in meta.locked if k != kind]
        keep()
        content.refresh()

    def reroll_rest() -> None:
        analysis = cache["analyse"]
        windows = [p.beats for p in analysis.parts if p.kind in meta.locked] if analysis is not None else []
        new = ws.reroll_unlocked(fixed(), set(meta.locked), tuple(ws.ASPECTS), windows)
        change("Ungesperrtes neu gewürfelt", **{name: getattr(new, name) for name in
                                                ("variations", "melody_edits", "melody_lengths")})
        locked = ", ".join(ws.kind_label(k) for k in meta.locked) or "nichts"
        ui.notify(f"Neu gewürfelt; gesperrt bleibt: {locked}. Hör es dir als Skizze an.", type="info")

    def set_note(key: str, value: str) -> None:
        notes = {k: v for k, v in meta.notes.items() if k != key}
        if (value or "").strip():
            notes[key] = value.strip()
        meta.notes = notes

    def step_parts() -> None:
        p = selected()
        if p is None:
            ui.label("Der Song hat noch keine Parts: im Schritt Aufbau welche hinzufügen.")
            return
        if not fresh_analysis() and cache["tried"] != stamp(s) and not tools.job.running \
                and not tools.job.elsewhere():
            cache["tried"] = stamp(s)
            with timer_host:
                ui.timer(0.1, update_map, once=True)
        song_map(p)
        with ui.row().classes("w-full items-center gap-1"):
            ui.button("Ganzen Song anhören", icon="play_circle", on_click=lambda: listen(None)) \
                .props("outline dense no-caps").mark("ws-sketch-song") \
                .tooltip("Skizze des ganzen Songs in wenigen Sekunden, ohne Gesang")
            ui.button("Ungesperrtes neu würfeln", icon="casino", on_click=reroll_rest) \
                .props("flat dense no-caps").mark("ws-reroll-unlocked") \
                .tooltip("Neue Melodien, Akkorde und Rhythmen für alles, was nicht gesperrt ist")
        found = info(p)
        names = ws.names(s)
        if asking("parts"):
            if not question_card("parts", p):
                summary_card("parts", p)
            with ui.expansion(f"Feinschliff für {names[p.key]}", icon="tune").classes("w-full").mark("ws-fine"):
                part_card(p, found, names)
        else:
            part_card(p, found, names)

    def part_card(p: ws.Part, found, names: dict) -> None:
        with ui.card().classes("w-full bg-grey-10 q-pa-sm").mark("ws-part-card"):
            with ui.row().classes("w-full items-center no-wrap gap-1"):
                ui.button(icon="chevron_left", on_click=lambda: select(p.index - 1)).props("flat round dense") \
                    .mark("ws-prev-part").set_enabled(p.index > 0)
                ui.label(names[p.key]).classes("text-h6").mark("ws-part-name")
                ui.button(icon="chevron_right", on_click=lambda: select(p.index + 1)).props("flat round dense") \
                    .mark("ws-next-part").set_enabled(p.index < len(s.active_sections) - 1)
                if found is not None:
                    ui.label(f"{ws.clock(found.start)}–{ws.clock(found.end)}").classes("text-caption text-grey-5")
                ui.space()
                ui.button("Anhören", icon="hearing", on_click=lambda: listen(p.key)) \
                    .props("unelevated dense no-caps color=secondary").mark("ws-listen-part")
            if cache["analyse"] is not None and not fresh_analysis():
                hint("Akkorde und Besetzung: Stand der letzten Skizze. „Anhören“ zeigt den neuen Stand.")
            with ui.row().classes("w-full items-center gap-3"):
                ui.switch(f"Alle {ws.kind_label(p.kind)}-Parts sperren", value=p.kind in meta.locked,
                          on_change=lambda e, k=p.kind: toggle_lock(k, e.value)).props("dense").mark("ws-lock") \
                    .tooltip("Gesperrte Parts bleiben, wenn du „Ungesperrtes neu würfeln“ drückst")
            ui.input("Notiz zu diesem Part", value=meta.notes.get(p.key, ""),
                     on_change=lambda e, k=p.key: set_note(k, e.value)).props("dense").classes("w-full") \
                .mark("ws-note").on("blur", keep)

            section_title("Energie")
            if s.tension_curve:
                point = next(q for q in spannung.points(s) if q.key == p.key)
                with ui.row().classes("w-full items-center gap-2"):
                    ui.label("ruhig").classes("text-caption text-grey-5")
                    ui.slider(min=0.1, max=1.0, step=0.05, value=point.value,
                              on_change=lambda e, k=p.key: set_energy(k, e.value)) \
                        .props("label dense").classes("col").mark("ws-energy")
                    ui.label("volle Kraft").classes("text-caption text-grey-5")
                hint("Höher: kräftigeres Schlagzeug, mehr Fills, die Band spielt voller. Ganz unten spielt die erste "
                     "Hälfte ohne Schlagzeug.")
            else:
                with ui.row().classes("items-center gap-2"):
                    hint("Die Spannungskurve ist aus: jeder Part hat die Energie, die der Stil ihm gibt.")
                    ui.button("einschalten", on_click=lambda: change("Spannungskurve an", tension_curve=True)) \
                        .props("flat dense no-caps").mark("ws-tension-on")

            if p.kind in ws.CHORD_KINDS or ws.chord_bank(p.kind) in ws.CHORD_KINDS:
                chords_box(p, found)

            if p.sung or p.kind == "Solo":
                section_title("Melodie")
                if s.melody_midi and s.melody_midi_section == p.kind:
                    ui.label(f"Eigene Melodie: {os.path.basename(s.melody_midi)}").classes("text-caption") \
                        .mark("ws-own-melody")
                if found is not None and found.highest:
                    from gui.panels import _note
                    ui.label(f"Lage {_note(found.lowest)} bis {_note(found.highest)}").classes("text-caption")
                if "melody:" + p.kind in ws.reroll_parts(s, p.kind):
                    variant_button("melody", p, "3 andere Melodien")
            section_title("Rhythmus und Band")
            with ui.row().classes("w-full items-center gap-1"):
                variant_button("drums", p, "3 andere Schlagzeug-Rhythmen")
            if s.werkstatt_profi:
                band = [i for i in labels.PARTS if i not in ("melody", "chords", "drums")]
                with ui.row().classes("w-full items-center gap-1"):
                    choice = ui.select({i: labels.PARTS[i] for i in band}, value="bass", label="Instrument") \
                        .props("dense").classes("w-40").mark("ws-band-instrument")
                    ui.button("3 andere Fassungen", icon="casino",
                              on_click=lambda: variants(choice.value, p.key)) \
                        .props("outline dense no-caps").mark("ws-variants-band")
                shown = cache["variant_for"].split("|")[0]
                if shown in band:
                    ui.label(f"Varianten: {labels.PARTS[shown]}").classes("text-caption")
                    variant_rows(shown, p)
            lineup_box(p, found)
            if p.sung:
                text_box(p)
            ui.button("Aus einem Bauplan holen …", icon="download", on_click=lambda: take_dialog(p)) \
                .props("flat dense no-caps").mark("ws-take-open") \
                .tooltip("Text, Energie, Besetzung, Akkorde oder Melodie eines Parts aus einem gespeicherten Bauplan")

    # ── Schritt 5: Gesang ──────────────────────────────────────────────────────────────────────────────────────────
    async def cast() -> None:
        import casting
        current = heard(fixed())
        found = await background(lambda report: casting.cast(current, report), "Stimmen-Casting")
        if not found:
            return
        cache["casting"] = found
        content.refresh()
        await tools.play(found[0].singer, found[0].wav)

    def keep_voice(singer: str) -> None:
        """Die Stimme aus dem Casting nehmen und als Lieblingsstimme des Stils merken."""
        import casting
        push(f"Stimme {singer}")
        casting.remember(s, singer)
        s.singer = singer
        after()

    def step_gesang() -> None:
        from gui.panels import GROUP_CHOICES, duet_options, voice_fit_text
        singers = sorted(set(tools.singers()) | {s.singer})
        ui.select(singers, value=s.singer, label="Stimme",
                  on_change=lambda e: e.value and e.value != s.singer and change(f"Stimme {e.value}",
                                                                                  singer=e.value)) \
            .classes("w-full").mark("ws-singer")
        text, fits = voice_fit_text(s.singer, s.style, s.bpm)
        ui.label(text).classes(f"text-caption {'text-green-5' if fits else 'text-amber-5'}").mark("ws-voice-fit")
        if s.voice_rotation:
            hint("Die Werkstatt hält den Song fest: es singt die gewählte Stimme, auch wenn „Stimme je Song "
                 "abwechseln“ an ist.")
        with ui.row().classes("w-full items-center gap-1"):
            ui.button("Stimmen-Casting", icon="groups", on_click=cast).props("outline dense no-caps") \
                .mark("ws-cast").tooltip("Jede installierte NEUTRINO-Stimme singt den Refrain, kurz zum Anhören")
            for a in cache["casting"] or []:
                with ui.button_group().props("outline"):
                    ui.button(a.singer, icon="play_arrow", on_click=lambda _, a=a: tools.play(a.singer, a.wav)) \
                        .props("outline dense no-caps").mark(f"ws-cast-play-{a.singer}").tooltip(a.hint or "anhören")
                    ui.button(icon="check", on_click=lambda _, a=a: keep_voice(a.singer)) \
                        .props("outline dense color=secondary").mark(f"ws-cast-take-{a.singer}")
        ui.switch("Zweite Stimme im Refrain").bind_value(s, "harmonies").props("dense").mark("ws-harmonies")
        ui.switch("Chor im letzten Refrain").bind_value(s, "final_choir").props("dense").mark("ws-final-choir")
        if s.werkstatt_profi:
            with ui.row().classes("w-full items-center gap-3"):
                ui.label("StyleShift").classes("w-24")
                ui.slider(min=-6, max=6, step=1).bind_value(s, "style_shift").props("label markers") \
                    .classes("col").mark("ws-style-shift")
            hint("Plus = heller und jünger, minus = dunkler.")
            ui.switch("Strophe ruhiger, Refrain kräftiger").bind_value(s, "section_style").props("dense") \
                .mark("ws-section-style")
            for text_, attr in (("Strophe", "verse_style_shift"), ("Refrain", "chorus_style_shift")):
                with ui.row().classes("w-full items-center gap-3"):
                    ui.label(text_).classes("w-24")
                    ui.slider(min=-3, max=3, step=1).bind_value(s, attr).props("label markers").classes("col") \
                        .bind_enabled_from(s, "section_style")
            ui.select(duet_options(tools.singers(), s), label="Duett mit").bind_value(s, "duet_singer") \
                .classes("w-full").mark("ws-duet")
            ui.select(GROUP_CHOICES, label="Gruppe").bind_value(s, "group_vocals").classes("w-full")
            ui.select({1: "1 (am schnellsten)", 2: "2", 3: "3"}, label="Fassungen").bind_value(s, "vocal_takes") \
                .classes("w-full")
            hint("Alle weiteren Regler zum Gesang stehen im Tab Gesang.")

    # ── Schritt 6: Mix ─────────────────────────────────────────────────────────────────────────────────────────────
    def step_mix() -> None:
        hint("Wie laut jede Spur ist; 0,8 ist der Normalwert. Die Skizze hört sich mit diesem Mix an, der Gesang ist "
             "dort ein Synth.")
        analysis = cache["analyse"]
        channels = PROFI_MIX if s.werkstatt_profi else SIMPLE_MIX
        if analysis is not None:
            channels = tuple(ch for ch in channels if ch == "vocals" or ch in analysis.used)
        for ch in channels:
            with ui.row().classes("w-full items-center no-wrap gap-3"):
                ui.label(labels.CHANNELS.get(ch, ch)).classes("w-28")
                ui.slider(min=0, max=1.5, step=0.05).bind_value(s.channels[ch], "volume").props("label dense") \
                    .classes("col").mark(f"ws-volume-{ch}")
                if s.werkstatt_profi:
                    ui.checkbox("M").bind_value(s.channels[ch], "mute").props("dense").tooltip("stumm")
                    ui.checkbox("S").bind_value(s.channels[ch], "solo").props("dense").tooltip("nur diese")
        targets = {**MASTER_TARGETS, **({} if s.master_lufs in MASTER_TARGETS else
                                        {s.master_lufs: f"{s.master_lufs:g} LUFS"})}
        ui.select(targets, label="Lautheit").bind_value(s, "master_lufs").classes("w-full").mark("ws-lufs")
        p = selected()
        key = p.key if p is not None else None
        ui.button("Mit diesem Mix anhören", icon="hearing", on_click=lambda: listen(key)) \
            .props("unelevated no-caps color=secondary").mark("ws-listen-mix")
        if s.werkstatt_profi:
            hint("Hall, Kompressor und alles Weitere zum Klang stehen in den Tabs Mix und Band.")

    # ── Schritt 7: Fertig ──────────────────────────────────────────────────────────────────────────────────────────
    async def make(draft: bool) -> None:
        fixed()
        keep()
        tools.save_settings()
        if draft:
            await tools.generate(draft=True)
        else:
            await tools.generate(n=1)

    def step_fertig() -> None:
        title = ws.title_of(s.lyrics) or "(noch ohne Namen)"
        ui.label(title).classes("text-h6").mark("ws-summary-title")
        ui.label(f"{s.style} · {s.bpm:g} BPM · {s.key} {labels.SCALES.get(s.scale, s.scale)} · "
                 f"{len(s.active_sections)} Parts, etwa {ws.clock(ws.duration(s))} · Stimme {s.singer}") \
            .classes("text-body2").mark("ws-summary")
        if meta.idea:
            ui.label(meta.idea).classes("text-caption text-italic")
        if meta.locked:
            ui.label("Gesperrt: " + ", ".join(ws.kind_label(k) for k in meta.locked)).classes("text-caption")
        own = [ws.names(s)[k] for k in s.part_instruments if k in ws.names(s)]
        if own:
            ui.label("Eigene Besetzung: " + ", ".join(own)).classes("text-caption")
        found = ws.hinweise(s, cache["analyse"] if fresh_analysis() else None)
        section_title("Noch offen" if found else "Alles bereit")
        if not found:
            hint("Nichts fehlt. „Song machen“ erzeugt genau diesen Song mit Gesang, Mix und Mastering.")
        for n, h in enumerate(found):
            with ui.row().classes("w-full items-center no-wrap gap-2"):
                ui.icon("error_outline" if h.serious else "info", size="xs") \
                    .classes("text-amber-5" if h.serious else "text-grey-5")
                ui.label(h.text).classes("col text-caption").mark(f"ws-hint-{n}")
                ui.button("hingehen", on_click=lambda _, h=h: go_to(h.step, h.key)).props("flat dense no-caps") \
                    .mark(f"ws-goto-{n}")
        with ui.row().classes("w-full items-center gap-2 q-mt-md"):
            ui.button("Skizze", icon="play_circle", on_click=lambda: listen(None)).props("outline no-caps") \
                .mark("ws-final-sketch").tooltip("Der ganze Song in Sekunden, ohne Gesang")
            ui.button("Entwurf", icon="bolt", on_click=lambda: make(True)).props("outline no-caps") \
                .mark("ws-make-draft").tooltip("Der ganze Song schnell, ohne NEUTRINO: die Lead-Stimme spielt die "
                                               "Gesangsmelodie")
            ui.button("Song machen", icon="auto_awesome", on_click=lambda: make(False)) \
                .props("unelevated size=lg no-caps color=secondary").classes("col").mark("ws-make-song")
        hint(f"Der Seed {s.seed} ist festgehalten: „Song machen“ und „Song erzeugen“ machen genau diesen Song. Oben "
             "auf „Seed … fest“ klicken gibt ihn frei." if s.seed is not None else
             "„Song machen“ hält den Seed fest, damit du danach weiter an diesem Song bauen kannst.")
        ui.button("Bauplan speichern …", icon="save", on_click=save_dialog).props("flat no-caps").mark("ws-save-final")


    # ── Fragen (1.14.0): eine Frage nach der anderen, die Regler unter „Feinschliff“ ─────────────────────────────
    def lage(part: Optional[ws.Part] = None) -> wf.Lage:
        return wf.Lage(s, meta, part, cache["analyse"], singers(), cache["alle_stile"])

    def asking(step_key: str) -> bool:
        return s.werkstatt_fragen and step_key in wf.STEPS_WITH_QUESTIONS and step_key not in cache["skip"]

    def scope_of(step_key: str, part: Optional[ws.Part]) -> str:
        return part.key if part is not None else step_key

    def position(scope: str, questions: list, here: wf.Lage) -> int:
        found = cache["frage"].get(scope)
        return max(0, min(wf.first_open(questions, here) if found is None else found, len(questions)))

    def move(scope: str, index: int) -> None:
        cache["frage"][scope] = index
        cache.update(said="", listen=None, duel=None)
        content.refresh()

    def answer(frage: wf.Frage, key: str, own: str = "", part: Optional[ws.Part] = None,
               updates: Optional[dict] = None, label: str = "", why: str = "") -> None:
        """Eine Antwort übernehmen: einstellen, merken, zur nächsten Frage."""
        here = lage(part)
        try:
            found = wf.beantworten(frage, here, key, own, updates, label)
        except ValueError as e:
            ui.notify(str(e), type="warning", multi_line=True)
            return
        push(f"Antwort: {frage.short}")
        questions = wf.fragen(frage.step, here, s.werkstatt_profi)
        index = next((n for n, f in enumerate(questions) if f.key == frage.key), len(questions) - 1)
        wf.einsetzen(s, found.updates)
        for name, value in found.meta.items():
            setattr(meta, name, value)
        if "style" in found.updates:
            from gui.panels import favorite_voice
            favorite_voice(s)
        cache["frage"][scope_of(frage.step, part)] = index + 1
        cache.update(said=f"{why} {found.says}".strip(), listen=(frage, part) if frage.listen else None,
                     duel=None, variants=None)
        after()

    def decide(frage: wf.Frage, part: Optional[ws.Part]) -> None:
        here = lage(part)
        key, reason = wf.entscheide(frage, here)
        label = wf.label_of(frage, here, key)
        answer(frage, key, part=part, why=f"Ich habe „{label}“ genommen: {reason}")

    async def preview(frage: wf.Frage, key: str) -> None:
        """Hörprobe einer Antwort, bevor man sie nimmt (der Refrain in einem anderen Stil …)."""
        try:
            found = wf.beantworten(frage, lage(), key)
        except ValueError as e:
            ui.notify(str(e), type="warning")
            return
        copy = wf.vorschau(heard(fixed()), found)
        at = "Chorus#1" if "Chorus" in copy.active_sections else None
        got = await background(lambda report: ws.skizze(copy, at, None, report), "Hörprobe")
        if got:
            await tools.play(f"Hörprobe: {wf.label_of(frage, lage(), key)}", got[0])

    async def start_duel(frage: wf.Frage, part: ws.Part) -> None:
        current = heard(fixed())
        found = await background(lambda report: ws.varianten(current, frage.duel, part.key, 3, report), "Fassungen")
        if not found:
            return
        cache["duel"] = {"key": wf.record_key(frage.key, lage(part)), "stamp": stamp(s), "variants": found,
                         "duel": wf.Duell([v.label for v in found])}
        content.refresh()
        await tools.play(f"{ws.names(s)[part.key]}: {version_name(found[0].label)}", found[0].path)

    def version_name(label: str) -> str:
        return "jetzige Fassung" if label == "jetzt" else f"Fassung {label}"

    async def pick(frage: wf.Frage, part: ws.Part, label: str) -> None:
        state = cache["duel"]
        if state is None:
            return
        duel, by_label = state["duel"], {v.label: v for v in state["variants"]}
        duel.pick(label)
        if duel.done:
            v = by_label[duel.champion]
            what = wf.DUEL_NAMES.get(frage.duel, frage.short)
            answer(frage, wf.KEEP if v.label == "jetzt" else v.label, part=part, updates=v.updates or None,
                   label=version_name(v.label),
                   why=f"{what}: {version_name(v.label)} hat gewonnen; sie gilt für alle Parts dieser Art.")
            return
        content.refresh()
        challenger = duel.pair()[1]
        await tools.play(f"{ws.names(s)[part.key]}: {version_name(challenger)}", by_label[challenger].path)

    def said_line() -> None:
        if cache["said"]:
            with ui.row().classes("w-full items-start no-wrap gap-1"):
                ui.icon("check_circle", size="xs").classes("text-green-5 q-mt-xs")
                ui.label(cache["said"]).classes("text-caption text-green-5").mark("ws-said")
        done = cache["listen"]
        if done is not None:
            frage, part = done
            ui.button("So klingt es jetzt", icon="hearing",
                      on_click=lambda: listen(wf.listen_key(frage, lage(part)))) \
                .props("outline dense no-caps color=secondary").mark("ws-listen-now") \
                .tooltip("Eine Skizze in wenigen Sekunden, ohne Gesang: die Melodie spielt ein Synth")

    def answer_grid(frage: wf.Frage, part: Optional[ws.Part], here: wf.Lage, chosen: Optional[dict]) -> None:
        answers = frage.answers(here)
        with ui.element("div").classes("w-full").mark("ws-answers") \
                .style("display: grid; grid-template-columns: repeat(auto-fill, minmax(15rem, 1fr)); gap: 6px"):
            for n, a in enumerate(answers):
                picked = chosen is not None and chosen.get("key") == a.key
                with ui.row().classes("no-wrap items-stretch gap-0"):
                    with ui.button(on_click=lambda _, a=a: answer(frage, a.key, part=part)) \
                            .props(f"{'unelevated color=secondary' if picked else 'outline'} no-caps align=left") \
                            .classes("col").mark(f"ws-answer-{n}", f"ws-answer-{a.key.replace(' ', '_')}"):
                        with ui.row().classes("items-center no-wrap gap-2 text-left"):
                            if a.icon:
                                ui.icon(a.icon)
                            with ui.column().classes("gap-0"):
                                ui.label(a.label).classes("text-subtitle2").style("line-height: 1.2")
                                if a.blurb:
                                    ui.label(a.blurb).classes("text-caption") \
                                        .style("opacity: .75; white-space: normal; line-height: 1.2")
                    if frage.key == "stil.stil":
                        ui.button(icon="play_arrow", on_click=lambda _, a=a: preview(frage, a.key)) \
                            .props("flat dense").mark(f"ws-preview-{n}").tooltip(f"Refrain als {a.label} anhören")
        if frage.key == "stil.stil":
            ui.button("nur die passenden Stile" if cache["alle_stile"] else "alle Stile zeigen", icon="list",
                      on_click=lambda: (cache.update(alle_stile=not cache["alle_stile"]), content.refresh())) \
                .props("flat dense no-caps").mark("ws-all-styles")
        if frage.key == "gesang.stimme":
            with ui.row().classes("w-full items-center gap-1"):
                ui.button("Alle Stimmen anhören (Casting)", icon="groups", on_click=cast) \
                    .props("flat dense no-caps").mark("ws-question-cast") \
                    .tooltip("Jede installierte NEUTRINO-Stimme singt den Refrain, kurz zum Anhören")
                for a in cache["casting"] or []:
                    with ui.button_group().props("outline"):
                        ui.button(a.singer, icon="play_arrow", on_click=lambda _, a=a: tools.play(a.singer, a.wav)) \
                            .props("outline dense no-caps")
                        ui.button(icon="check", on_click=lambda _, a=a: answer(frage, a.singer, part=part)) \
                            .props("outline dense color=secondary")

    def duel_box(frage: wf.Frage, part: ws.Part, here: wf.Lage) -> None:
        state = cache["duel"]
        if state is not None and (state["key"] != wf.record_key(frage.key, here) or state["stamp"] != stamp(s)):
            state = cache["duel"] = None
        if state is None:
            with ui.row().classes("w-full items-center gap-2"):
                ui.button("Fassungen vergleichen", icon="compare_arrows", on_click=lambda: start_duel(frage, part)) \
                    .props("unelevated no-caps color=secondary").mark("ws-duel-start")
                ui.button("So lassen", icon="check", on_click=lambda: answer(frage, wf.KEEP, part=part)) \
                    .props("outline no-caps").mark("ws-duel-keep")
            hint("Erst entstehen drei neue Fassungen (je nach Rechner bis zu einer Minute). Dann hörst du immer zwei "
                 "und behältst die bessere, bis eine übrig ist.")
            return
        duel, by_label = state["duel"], {v.label: v for v in state["variants"]}
        ui.label(f"Runde {duel.round} von {duel.rounds}: welche gefällt dir besser?").classes("text-subtitle2") \
            .mark("ws-duel-round")
        with ui.row().classes("w-full no-wrap gap-2"):
            for label in duel.pair():
                with ui.card().classes("col q-pa-sm items-center").mark(f"ws-duel-{label}"):
                    ui.label(version_name(label)).classes("text-subtitle1")
                    ui.button("anhören", icon="play_arrow",
                              on_click=lambda _, lb=label: tools.play(f"{here.name}: {version_name(lb)}",
                                                                      by_label[lb].path)) \
                        .props("outline dense no-caps").mark(f"ws-duel-play-{label}")
                    ui.button("die ist besser", icon="thumb_up", on_click=lambda _, lb=label: pick(frage, part, lb)) \
                        .props("unelevated dense no-caps color=secondary").mark(f"ws-duel-pick-{label}")

    def question_card(step_key: str, part: Optional[ws.Part] = None) -> bool:
        """Die Frage, die gerade dran ist; False, wenn alle Fragen des Schritts (des Parts) beantwortet sind."""
        here = lage(part)
        questions = wf.fragen(step_key, here, s.werkstatt_profi)
        scope = scope_of(step_key, part)
        n = position(scope, questions, here)
        if n >= len(questions):
            return False
        frage = questions[n]
        with ui.card().classes("w-full q-pa-md gap-2").style("border: 1px solid rgba(255, 79, 139, .45)") \
                .mark("ws-question"):
            with ui.row().classes("w-full items-center no-wrap gap-2"):
                ui.label(f"Frage {n + 1} von {len(questions)}" + (f" zu {here.name}" if part else "")) \
                    .classes("text-caption text-grey-5").mark("ws-question-count")
                ui.label("".join("●" if i <= n else "○" for i in range(len(questions)))) \
                    .classes("text-caption text-pink-4")
                ui.space()
                if part is None:
                    ui.button("gleich alle Regler", icon="tune",
                              on_click=lambda: (cache["skip"].add(step_key), content.refresh())) \
                        .props("flat dense no-caps size=sm").mark("ws-skip-questions")
            said_line()
            ui.label(frage.ask(here)).classes("text-h6").style("line-height: 1.25").mark("ws-question-text")
            with ui.row().classes("w-full items-start no-wrap gap-1"):
                ui.icon("lightbulb", size="xs").classes("text-amber-5 q-mt-xs")
                ui.label(frage.why).classes("text-caption text-grey-4")
            if frage.duel:
                duel_box(frage, part, here)
            else:
                answer_grid(frage, part, here, wf.answered(frage, here))
            if frage.free:
                with ui.row().classes("w-full items-center no-wrap gap-2"):
                    if frage.free_lines:
                        box = ui.textarea(frage.free).props("outlined dense autogrow").classes("col")
                    else:
                        box = ui.input(frage.free).props("outlined dense").classes("col")
                        box.on("keydown.enter", lambda: answer(frage, wf.OWN, box.value or "", part=part))
                    box.mark("ws-free")
                    ui.button("Übernehmen", icon="check",
                              on_click=lambda: answer(frage, wf.OWN, box.value or "", part=part)) \
                        .props("unelevated dense no-caps").mark("ws-free-ok")
            with ui.row().classes("w-full items-center gap-1"):
                ui.button("vorige Frage", icon="chevron_left", on_click=lambda: move(scope, n - 1)) \
                    .props("flat dense no-caps").mark("ws-question-back").set_enabled(n > 0)
                ui.button("Entscheide du", icon="casino", on_click=lambda: decide(frage, part)) \
                    .props("outline dense no-caps color=secondary").mark("ws-decide") \
                    .tooltip("Die Werkstatt nimmt die Antwort, die sie empfiehlt, und sagt, warum")
                ui.space()
                ui.button("überspringen", icon="skip_next", on_click=lambda: move(scope, n + 1)) \
                    .props("flat dense no-caps").mark("ws-question-skip")
        return True

    SUMMARY_LISTEN = {"stil": "chorus", "aufbau": "song", "mix": "chorus"}

    def summary_card(step_key: str, part: Optional[ws.Part] = None) -> None:
        """Nach der letzten Frage: was feststeht, ändern, anhören, weiter."""
        here = lage(part)
        scope = scope_of(step_key, part)
        rows = wf.zusammenfassung(step_key, here, s.werkstatt_profi)
        with ui.card().classes("w-full q-pa-md gap-1").mark("ws-summary-card"):
            said_line()
            ui.label(f"{here.name}: das steht fest" if part else "Das steht fest").classes("text-h6")
            for n, (frage, got) in enumerate(rows):
                with ui.row().classes("w-full items-center no-wrap gap-2"):
                    ui.label(frage.short).classes("w-28 text-caption text-grey-5")
                    ui.label(got["label"] if got else "offen") \
                        .classes("col text-body2" + ("" if got else " text-amber-5")).mark(f"ws-summary-{n}")
                    ui.button("ändern", on_click=lambda _, n=n: move(scope, n)).props("flat dense no-caps") \
                        .mark(f"ws-change-{n}")
            with ui.row().classes("w-full items-center gap-2 q-mt-sm"):
                if part is not None:
                    ui.button(f"{here.name} anhören", icon="hearing", on_click=lambda: listen(part.key)) \
                        .props("outline no-caps").mark("ws-summary-listen")
                    found = ws.parts(s)
                    if part.index < len(found) - 1:
                        following = found[part.index + 1]
                        ui.button(f"Weiter: {ws.names(s)[following.key]}", icon="chevron_right",
                                  on_click=lambda: select(part.index + 1)) \
                            .props("unelevated no-caps color=secondary").mark("ws-next-part-questions")
                    else:
                        ui.button(f"Alle Parts fertig – weiter: {ws.STEPS[meta.step + 1][1]}", icon="done_all",
                                  on_click=lambda: go(meta.step + 1)) \
                            .props("unelevated no-caps color=secondary").mark("ws-parts-done")
                elif step_key in SUMMARY_LISTEN:
                    what = SUMMARY_LISTEN[step_key]
                    at = "Chorus#1" if what == "chorus" and "Chorus" in s.active_sections else None
                    ui.button("Refrain anhören" if at else "Ganzen Song anhören", icon="hearing",
                              on_click=lambda: listen(at)).props("outline no-caps").mark("ws-summary-listen")

    def profile() -> None:
        """Der Steckbrief des Songs: was schon feststeht, und wie viele Fragen offen sind."""
        done, total = wf.fortschritt(s, meta, singers(), s.werkstatt_profi, cache["analyse"])
        with ui.row().classes("w-full items-center gap-1").mark("ws-profile"):
            for n, (name, value, step) in enumerate(wf.steckbrief(s, meta)):
                ui.button(f"{name}: {value}", on_click=lambda _, st=step: go(ws.STEP_KEYS.index(st))) \
                    .props("outline rounded dense no-caps size=sm").mark(f"ws-profile-{n}")
        with ui.row().classes("w-full items-center no-wrap gap-2"):
            ui.linear_progress(value=done / total if total else 1, show_value=False) \
                .props("rounded color=secondary").classes("col")
            ui.label(f"{done} von {total} Fragen beantwortet").classes("text-caption").mark("ws-progress")
            found = wf.next_open(s, meta, singers(), s.werkstatt_profi, cache["analyse"])
            if found is not None:
                ui.button("nächste offene Frage", icon="help_outline", on_click=lambda: go_open(*found)) \
                    .props("flat dense no-caps").mark("ws-next-open")

    def go_open(step_key: str, index: Optional[int]) -> None:
        if index is not None:
            meta.selected = index
            cache["frage"].pop(ws.parts(s)[index].key, None)
        cache["skip"].discard(step_key)
        go(ws.STEP_KEYS.index(step_key))

    views = {"idee": step_idee, "stil": step_stil, "aufbau": step_aufbau, "parts": step_parts,
                  "gesang": step_gesang, "mix": step_mix, "fertig": step_fertig}

    @ui.refreshable
    def content() -> None:
        if s.werkstatt_fragen:
            profile()
        with ui.row().classes("w-full gap-1 no-wrap").style("overflow-x: auto").mark("ws-steps"):
            for i, (key, name) in enumerate(ws.STEPS):
                current = i == meta.step
                ui.button(f"{i + 1}. {name}", on_click=lambda _, i=i: go(i)) \
                    .props(f"{'unelevated color=secondary' if current else 'flat'} dense no-caps") \
                    .mark(f"ws-step-{key}")
        key, name = ws.STEPS[meta.step]
        ui.label(f"Schritt {meta.step + 1} von {len(ws.STEPS)}: {name}").classes("text-subtitle1") \
            .mark("ws-step-title")
        with ui.column().classes("w-full gap-2").mark(f"ws-body-{key}"):
            if key != "parts" and asking(key):
                if not question_card(key):
                    summary_card(key)
                with ui.expansion("Feinschliff: alle Regler dieses Schritts", icon="tune").classes("w-full") \
                        .mark("ws-fine"):
                    views[key]()
            else:
                if s.werkstatt_fragen and key in cache["skip"]:
                    ui.button("Zurück zu den Fragen", icon="help_outline",
                              on_click=lambda: (cache["skip"].discard(key), content.refresh())) \
                        .props("flat dense no-caps").mark("ws-back-to-questions")
                views[key]()
        with ui.row().classes("w-full items-center q-mt-md"):
            ui.button("Zurück", icon="chevron_left", on_click=lambda: go(meta.step - 1)) \
                .props("flat no-caps").mark("ws-back").set_enabled(meta.step > 0)
            ui.space()
            if meta.step < len(ws.STEPS) - 1:
                ui.button(f"Weiter: {ws.STEPS[meta.step + 1][1]}", icon="chevron_right",
                          on_click=lambda: go(meta.step + 1)).props("unelevated no-caps").mark("ws-next")

    with panel:
        content()
    undo_state()
    return content.refresh
