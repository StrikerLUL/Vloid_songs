# page.py – Die Hauptseite: Song erzeugen, anhören, Teile neu würfeln, Verlauf und Einstellungen
import logging
import os
import queue
import time
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import quote

from fastapi import HTTPException
from fastapi.responses import FileResponse
from nicegui import ElementFilter, app, run, ui

import album
import cancel
import casting
import einrichten
import geschmack
import history
import hoer_duell
import laufzeit
import lyric_helper
import meter
import pipeline
import polish
import preview
import project
import qualitaet
import rating
import resume
import updates
import youtube
from gui import ausfall, aussehen, dialogs, einfach, einstellungssuche, hoerduell, labels, media, panels
from gui import werkstatt as werkstatt_gui
from gui.components import Karaoke, PianoRoll, WavePlayer, add_style
from settings import ChannelSettings, SongSettings, edit_key
from styles import STYLES

log = logging.getLogger(__name__)

FILE_ROUTE = "/datei"
CANCELLED = "Abgebrochen"
VIDEO_FAILED = "Video ging nicht"      # 1.7.1: steht dann statt „Fertig“ unter dem Fortschritt
JOB_FAILED = "Erzeugung fehlgeschlagen"
JOB_EMPTY = "Kein Song erzeugt"
COUNTS = {1: "1 Fassung", 2: "2 Fassungen", 3: "3 Fassungen", 5: "5 Fassungen"}
# Ordner, aus denen der Player Dateien holen darf (Ausgabeordner, auch frühere)
SERVED_ROOTS: set = set()
BUSY_ELSEWHERE = ("Auf einem anderen Gerät oder in einem anderen Fenster entsteht gerade ein Song. Warte, bis er "
                  "fertig ist.")
_running = 0            # laufende Jobs aller Seiten (PC, Handy, zweites Fenster)


@dataclass
class Job:
    """Fortschritt eines laufenden Songs; der Hintergrund-Thread schreibt, die Oberfläche liest."""
    fraction: float = 0.0
    message: str = ""
    started: float = 0.0
    step_start: float = 0.0
    steps: list = field(default_factory=list)       # [[Schritt, Sekunden]]
    running: bool = False
    kind: str = ""                                  # laufzeit.kind: welche früheren Läufe die Restzeit schätzen
    past: list = field(default_factory=list)
    marks: list = field(default_factory=list)       # [(Anteil, Sekunden)] für laufzeit.record

    def start(self, kind: str = "") -> None:
        cancel.reset()          # ein alter Abbruch gilt nicht für den neuen Song
        self.fraction, self.message, self.steps, self.running = 0.0, "", [], True
        self.started = self.step_start = time.monotonic()
        self.kind, self.past, self.marks = kind, laufzeit.past(kind) if kind else [], []

    def report(self, fraction: float, message: str) -> None:
        now = time.monotonic()
        if fraction > self.fraction or not self.marks:
            self.marks.append((fraction, now - self.started))
        if self.steps:
            self.steps[-1][1] = now - self.step_start
        if message != self.message:
            self.steps.append([message, 0.0])
            self.step_start = now
        self.fraction, self.message = fraction, message

    @property
    def elapsed(self) -> float:
        return time.monotonic() - self.started if self.started else 0.0

    @property
    def remaining(self) -> str:
        """„noch etwa 3 Min.“ aus früheren Läufen derselben Art; leer, solange sich nichts sagen lässt."""
        return laufzeit.describe(laufzeit.remaining(self.past, self.fraction, self.elapsed)) if self.kind else ""

    def __setattr__(self, name: str, value) -> None:
        if name == "running" and bool(value) != bool(getattr(self, "running", False)):
            global _running
            _running = max(0, _running + (1 if value else -1))
            import fernbedienung
            fernbedienung.awake(bool(value))         # 1.6.0: solange ein Song entsteht, schläft der PC nicht ein
        super().__setattr__(name, value)

    def elsewhere(self) -> bool:
        """Läuft auf einer anderen Seite (Handy, zweites Fenster) schon etwas? Alle Seiten teilen sich Ausgabeordner,
        Zufall und Abbrechen, deshalb entsteht immer nur ein Song auf einmal."""
        return _running > (1 if self.running else 0)

    def blocked(self) -> bool:
        """True, wenn diese Seite gerade nichts starten darf; läuft es auf einer anderen, sagt sie das."""
        if self.running:
            return True
        if self.elsewhere():
            ui.notify(BUSY_ELSEWHERE, type="warning", multi_line=True)
            return True
        return False

    def finish(self) -> None:
        """Ein fertiger Lauf: für die nächste Schätzung merken."""
        if self.kind:
            laufzeit.record(self.kind, self.marks + [(1.0, self.elapsed)], self.elapsed)


class Picker:
    """Datei- und Ordnerauswahl über das native Fenster; im Browser und auf dem Handy (remote, 1.6.0) gibt es sie
    nicht, dort lädt man Dateien hoch."""

    def __init__(self, remote: bool = False) -> None:
        self.remote = remote

    @property
    def available(self) -> bool:
        return not self.remote and app.native.main_window is not None

    async def __call__(self, folder: bool = False, file_types: tuple = ()) -> Optional[str]:
        window = app.native.main_window
        if window is None:
            return None
        import webview
        kind = webview.FileDialog.FOLDER if folder else webview.FileDialog.OPEN
        chosen = await window.create_file_dialog(kind, file_types=tuple(file_types) + ("Alle Dateien (*.*)",))
        return chosen[0] if chosen else None


class LogQueue(logging.Handler):
    """Sammelt Protokollzeilen aus allen Threads; die Oberfläche holt sie im Takt des Timers ab."""

    def __init__(self) -> None:
        super().__init__(logging.INFO)
        self.lines: queue.Queue = queue.Queue()
        self.setFormatter(logging.Formatter("%(asctime)s %(message)s", "%H:%M:%S"))

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.put(self.format(record))


def setup_routes() -> None:
    """Liefert Songs und Spuren an den Player, mit Range-Anfragen zum Springen."""
    if any(getattr(r, "path", "") == FILE_ROUTE for r in app.routes):
        return

    @app.get(FILE_ROUTE)
    def serve(pfad: str):
        path = os.path.realpath(pfad)
        allowed = any(os.path.commonpath([root, path]) == root for root in SERVED_ROOTS
                      if os.path.splitdrive(root)[0] == os.path.splitdrive(path)[0])
        if not allowed or not os.path.isfile(path):
            raise HTTPException(status_code=404)
        return FileResponse(path)


def file_url(path: str) -> str:
    """URL für den Player; ändert sich mit jeder neuen Datei, damit der Browser nichts Altes abspielt."""
    SERVED_ROOTS.add(os.path.realpath(os.path.dirname(path)))
    return f"{FILE_ROUTE}?pfad={quote(os.path.realpath(path))}&v={int(os.path.getmtime(path) * 1000)}"


def assign(target: SongSettings, source: SongSettings) -> None:
    """Übernimmt alle Werte in das bestehende Objekt, damit die Bindungen der Oberfläche erhalten bleiben."""
    for name in SongSettings.model_fields:
        if name != "channels":
            setattr(target, name, getattr(source, name))
    for ch, data in source.channels.items():
        for name in ChannelSettings.model_fields:
            setattr(target.channels[ch], name, getattr(data, name))


def build() -> None:
    """Baut die Seite. Jede Seite hat ihre eigenen Einstellungen und ihren eigenen Song."""
    settings = SongSettings.load()
    state = {"result": None, "saved": settings.model_dump(), "compare": {"A": None, "B": None}}
    job = Job()
    import fernbedienung
    remote = fernbedienung.is_remote(ui.context.client)        # 1.6.0: diese Seite ist auf dem Handy offen
    picker = Picker(remote)
    logs = LogQueue()
    logging.getLogger().addHandler(logs)
    ui.context.client.on_delete(lambda: logging.getLogger().removeHandler(logs))
    setup_routes()

    ui.dark_mode(True)
    ui.colors(primary="#8b6cf6", secondary="#ff4f8b", accent="#ff4f8b", dark="#191826", dark_page="#0e0d16")
    add_style()
    aussehen.setup()            # 1.15.0: ein Aussehen für alles, mit Erklärtexten (gui/aussehen.py)
    ui.page_title("Vloid Songs")
    body = ui.query("body")
    client_id = ui.context.client.id
    ui.context.client.on_delete(lambda: aussehen.forget(client_id))

    # ── Kopfzeile: erzeugen ───────────────────────────────────────────────────────
    with ui.header().classes("items-center gap-3 q-px-lg q-py-sm vg-header"):
        ui.image(os.path.join(os.path.dirname(__file__), "vloid.png")).classes("vg-logo")
        with ui.column().classes("gap-0 vg-title-text"):
            ui.label("Vloid Songs").classes("vg-brand")
            ui.label("Songs mit japanischem Gesang").classes("vg-brand-sub")
        ui.space()
        ui.toggle({True: "Einfach", False: "Profi"}).bind_value(settings, "simple_view") \
            .on_value_change(lambda: show_view()).props("no-caps dense toggle-color=secondary") \
            .mark("view-toggle").tooltip("Einfach: nur Stil, Stimmung, Stimme, Länge, Qualität und Text. Profi: alle "
                                         "Einstellungen in Tabs")
        count = ui.select(COUNTS, value=1).props("dense outlined dark").classes("w-36").mark("count") \
            .tooltip("Wie viele Fassungen auf einmal entstehen. Mehrere Fassungen landen im Verlauf; dort hörst du sie "
                     "an und behältst die beste.")
        draft_button = ui.button("Entwurf", icon="bolt", on_click=lambda: generate(draft=True)) \
            .props("outline no-caps color=white").mark("draft") \
            .tooltip("Der ganze Song schnell und ohne NEUTRINO: die Lead-Stimme spielt die Gesangsmelodie. "
                     "Gefällt er dir, macht „Richtig machen“ daraus den Song mit Gesang.")
        album_button = ui.button("Album", icon="nightlight", on_click=lambda: open_album()) \
            .props("outline no-caps color=white").mark("album") \
            .tooltip("Album über Nacht: viele Songs am Stück, morgens nach Note sortiert in einem eigenen Ordner")
        # 1.12.0 (FIR-75): ein festgehaltener Seed bleibt über Stilwechsel und Neustart; bis 1.11 sah man das nur im
        # Tab Song, und neue Songs klangen wie der alte. Klick gibt ihn frei.
        ui.button(icon="lock", on_click=lambda: panels.release_seed(settings)) \
            .bind_text_from(settings, "seed", backward=lambda v: f"Seed {v} fest" if v is not None else "") \
            .bind_visibility_from(settings, "seed", backward=lambda v: v is not None) \
            .props("outline no-caps color=amber").mark("seed-locked") \
            .tooltip("Der Seed ist festgehalten: jeder neue Song übernimmt Melodie-Rhythmen, Akkorde und Ablauf. "
                     "Klick gibt ihn frei, dann macht „Song erzeugen“ wieder jedes Mal einen neuen Song.")
        generate_button = ui.button("Song erzeugen", icon="auto_awesome", on_click=lambda: generate(), color=None) \
            .props("unelevated size=lg no-caps").classes("vg-cta").mark("generate") \
            .tooltip("Ein neuer Song mit allen Einstellungen, mit Gesang und Mastering (Strg+Enter). Wie lange es "
                     "noch dauert, steht links unter „Fortschritt“.")
        stop_button = ui.button("Abbrechen", icon="stop", on_click=lambda: stop()) \
            .props("outline no-caps color=white").mark("stop") \
            .tooltip("Hört sofort auf, auch mitten in NEUTRINO oder ACE-Step")
        stop_button.set_visibility(False)
        update_button = ui.button("Update da", icon="system_update", on_click=lambda: open_update()) \
            .props("flat no-caps color=amber").mark("update-available")
        update_button.set_visibility(False)
        help_button = ui.button(icon="lightbulb", on_click=lambda: toggle_help()).props("flat round") \
            .mark("help-toggle").tooltip("Erklärungen ein- oder ausblenden: unter jedem Schalter und oben in jedem Tab "
                                         "steht, was er macht. Aus: nur noch als Tooltip, wenn die Maus darauf zeigt.")
        dialogs.help_menu(settings, picker, lambda: show_status())
        dialog_host = ui.element("div")

    with ui.row().classes("w-full no-wrap items-start gap-4 q-pa-md vg-main"):
        # ── Links: anhören, Fortschritt, verwenden, neu würfeln, Noten ──────────────
        with ui.column().classes("gap-4 vg-left").style("flex: 5; min-width: 0"):
            resume_box = ui.column().classes("w-full")
            with ui.card().classes("w-full vg-card").mark("song-card"):
                with ui.row().classes("vg-card-head vg-song-head"):
                    aussehen.bubble("graphic_eq", "pink")
                    with ui.column().classes("gap-0 col min-w-0"):
                        song_label = ui.label("Noch kein Song. Klick oben auf „Song erzeugen“.") \
                            .classes("vg-card-title").mark("song-label")
                        ui.label("Hier hörst du deinen Song. Leertaste spielt und hält an; die Knöpfe unter dem "
                                 "Player spielen einzelne Spuren.").classes("vg-card-about vg-help")
                    full_button = ui.button("Richtig machen", icon="mic",
                                            on_click=lambda: generate(n=1, same_song=True)) \
                        .props("unelevated dense no-caps color=secondary").mark("draft-full") \
                        .tooltip("Derselbe Song (gleicher Seed) mit Gesang, allen Klängen und Mastering")
                    full_button.set_visibility(False)
                    ui.switch("Mitlesen").bind_value(settings, "show_karaoke").props("dense").mark("switch-karaoke") \
                        .tooltip("Den Liedtext beim Abspielen unter dem Player zeigen")
                    ui.button("Seed festhalten", icon="lock", on_click=lambda: lock_seed()) \
                        .props("flat dense no-caps").mark("lock-seed") \
                        .tooltip("Der Song bleibt, auch wenn du Mix, Gesang oder Text änderst.")
                # 1.17.0: ohne Song steht hier, wie es losgeht, statt eines leeren Players
                with ui.element("div").classes("vg-empty").mark("empty-song") as empty_song:
                    ui.icon("arrow_forward").classes("text-h6")
                    ui.label("Stil und Stimmung wählen, dann „Song erzeugen“. Mit „Entwurf“ hörst du nach ein, "
                             "zwei Minuten, ob dir die Melodie gefällt.")
                player = WavePlayer().classes("w-full").mark("player")
                player.set_visibility(False)
                sung_label = ui.label().classes("text-caption text-grey-5").mark("sung-by")
                profile_label = ui.label().classes("text-caption text-grey-4").mark("song-profile")
                profile_label.set_visibility(False)
                hearing_label = ui.label().classes("text-caption text-grey-5").mark("hearing-check")
                render_label = ui.label().classes("text-caption text-warning").mark("render-warning")
                # 1.16.0 (Nr. 23): je ausgefallenem Baustein eine Zeile mit Grund und Knopf
                failure_box = ui.column().classes("w-full gap-1").mark("failures")
                failure_box.set_visibility(False)
                lyrics_view = Karaoke().classes("w-full").mark("karaoke") \
                    .bind_visibility_from(settings, "show_karaoke")
                stem_row = ui.row().classes("gap-1 q-mt-sm")
                compare_row = ui.row().classes("items-center gap-1 q-mt-sm")
                hook_row = ui.row().classes("items-center gap-1 q-mt-sm").mark("hook-choices")
                hook_row.set_visibility(False)
            # 1.15.0: der Fortschritt steht direkt unter dem Player; bis 1.14 lag er ganz unten, außer Sicht
            with ui.card().classes("w-full vg-card").mark("progress-card"):
                aussehen.card_head("timelapse", "Fortschritt",
                                   "Was die App gerade macht und wie lange es noch etwa dauert. Das Protokoll "
                                   "zeigt jede Einzelheit, auch Fehler.", color="blue")
                progress = ui.linear_progress(value=0, show_value=False).props("rounded color=secondary size=8px") \
                    .mark("progress")
                step_label = ui.label("Bereit").classes("text-body2").mark("step")
                steps_box = ui.column().classes("gap-0")
                with ui.expansion("Protokoll", icon="article").classes("w-full"):
                    log_view = ui.log(max_lines=500).classes("w-full h-64 text-xs")
            # 1.7.1: Video, YouTube und MP3 in einer eigenen Karte, die auch die einfache Ansicht zeigt; bis 1.7.0 lagen
            # sie in der Karte „Neu würfeln“, und die blendet die einfache Ansicht aus
            with ui.card().classes("w-full vg-card").mark("share-card"):
                aussehen.card_head("ios_share", "Song verwenden",
                                   "Den fertigen Song als Lyric-Video, für YouTube, aufs Handy oder zum Weitermachen in "
                                   "einem anderen Programm ausgeben.", color="green")
                with ui.row().classes("gap-2"):
                    zip_button = ui.button("Als ZIP für die DAW", icon="archive", on_click=lambda: export_zip()) \
                        .props("outline no-caps").mark("zip") \
                        .tooltip("Alle Spuren einzeln (WAV) und die Noten (MIDI) in einer ZIP-Datei, zum Weitermischen "
                                 "in einem Musikprogramm wie FL Studio, Reaper oder Cubase")
                    notes_button = ui.button("Noten für Tuning-Tools", icon="queue_music",
                                             on_click=lambda: export_notes()).props("outline no-caps").mark("notes-zip") \
                        .tooltip("Die MusicXML, die NEUTRINO bekommt, die UST für OpenUtau und die Melodie als MIDI. "
                                 "Die bearbeitete Aufnahme kommt unter Gesang als eigene Gesangsspur zurück.")
                    video_button = ui.button("Lyric-Video (MP4)", icon="movie", on_click=lambda: make_video()) \
                        .props("outline no-caps").mark("video") \
                        .tooltip("Der Song mit dem Text zum Mitlesen als Video, z. B. für YouTube (braucht ffmpeg). "
                                 "Wie es aussieht, stellst du im Tab „Video“ ein.")
                    preview_button = ui.button("Video-Vorschau (10 s)", icon="preview",
                                               on_click=lambda: make_video(preview=True)) \
                        .props("outline no-caps").mark("video-preview").bind_visibility_from(settings, "music_video") \
                        .tooltip("Zehn Sekunden ab dem ersten Refrain, in wenigen Sekunden fertig: so siehst du "
                                 "Szene, Text und Bewegung, bevor das ganze Video entsteht")
                    youtube_button = ui.button("Fertig für YouTube", icon="smart_display",
                                               on_click=lambda: make_youtube()).props("outline no-caps") \
                        .mark("youtube").tooltip("MP3, Video, Titelbild und Beschreibung zusammen in einem Ordner "
                                                 "(ohne KI)")
                    mp3_button = ui.button("MP3 aufs Handy", icon="download", on_click=lambda: download_mp3()) \
                        .props("outline no-caps").mark("mp3-download") \
                        .tooltip("Lädt den Song auf dieses Gerät (Downloads)")
                    mp3_button.set_visibility(remote)
                    versions_button = ui.button("Off-Vocal + A-cappella", icon="mic_off",
                                                on_click=lambda: make_versions()).props("outline no-caps") \
                        .mark("make-versions") \
                        .tooltip("Macht den Song ohne Gesang (zum Mitsingen, für Cover) und den Gesang allein, so laut "
                                 "wie im Song. Seit 1.16.0 nur auf Knopfdruck: bei jedem Song kostete das ein Viertel "
                                 "der Zeit (immer: Mix › Zusätzliche Dateien).")
                    versions_button.set_visibility(False)
                    folder_button = ui.button("Ausgabeordner öffnen", icon="folder",
                                              on_click=lambda: media.open_folder(settings.output_dir())) \
                        .props("flat no-caps").tooltip("Öffnet den Ordner, in dem der Song mit allen Spuren liegt")
                    folder_button.set_visibility(not remote)          # er ginge am PC auf, nicht auf dem Handy
            with ui.card().classes("w-full vg-card") as reroll_card:
                with aussehen.card_head("casino", "Neu würfeln",
                                        "Nur der gewählte Teil wird neu, der Rest des Songs bleibt, wie er ist. Rechts "
                                        "wählst du, ob im ganzen Song oder nur in einer Sektion."):
                    where = ui.select({"": "im ganzen Song", **{k: f"nur {t}" for k, t in labels.SECTIONS.items()}},
                                      value="").props("dense outlined dark").classes("w-40").mark("reroll-where") \
                        .tooltip("Wo der neue Teil gilt: überall oder z. B. nur im Refrain")
                with ui.row().classes("gap-1"):
                    reroll_buttons = {}
                    for part, text in labels.PARTS.items():
                        button = ui.button(text, icon="casino", on_click=lambda _, p=part: reroll(p)) \
                            .props("outline no-caps dense").mark(f"reroll-{part}")
                        if part in labels.PART_HINTS:
                            button.tooltip(labels.PART_HINTS[part])
                        reroll_buttons[part] = button
                aussehen.eyebrow("Mehr Ideen")
                with ui.row().classes("w-full items-center gap-2"):
                    hooks_button = ui.button("3 Refrain-Melodien zur Auswahl", icon="queue_music",
                                             on_click=lambda: hooks()).props("outline no-caps dense").mark("hooks") \
                        .tooltip("Drei neue Melodien für den Refrain, kurz zum Anhören; der Rest des Songs bleibt")
                    remix_style = ui.select(list(STYLES), label="Remix als").props("dense outlined dark") \
                        .classes("w-48").mark("remix-style")
                    remix_button = ui.button("Remix", icon="shuffle", on_click=lambda: make_remix()) \
                        .props("outline no-caps dense").mark("remix") \
                        .tooltip("Derselbe Song mit Band, Tempo und Klang eines anderen Stils: Melodie, Text, Akkorde "
                                 "und Stimme bleiben. Der ursprüngliche Stil bringt den Song zurück.")
                aussehen.eyebrow("Stimme und Geschmack")
                with ui.row().classes("w-full items-center gap-2"):
                    cast_button = ui.button("Stimmen-Casting", icon="groups", on_click=lambda: cast_voices()) \
                        .props("outline no-caps dense").mark("casting") \
                        .tooltip("Jede installierte NEUTRINO-Stimme singt den Refrain, kurz zum Anhören. Die "
                                 "Lieblingsstimme merkt sich die App für den Stil.")
                    cast_row = ui.row().classes("items-center gap-1")
                    duel_button = ui.button("Hör-Duell", icon="hearing", on_click=lambda: open_duel()) \
                        .props("outline no-caps dense").mark("duel") \
                        .tooltip("Derselbe Refrain zweimal, mit und ohne eine Funktion, blind: was dir besser "
                                 "gefällt, übernimmt die App als deine Einstellung")
                aussehen.explain("Refrain-Melodien: drei Vorschläge anhören und einen nehmen. Remix: derselbe Song in "
                                 "einem anderen Stil. Casting: alle Stimmen singen den Refrain vor. Hör-Duell: blind "
                                 "vergleichen, die App lernt, was dir gefällt.")
            with ui.card().classes("w-full vg-card") as notes_card:
                with aussehen.card_head("piano", "Noten",
                                        "Alle Töne des Songs, jede Farbe ein Instrument. Ein Klick auf eine Farbe "
                                        "blendet die Spur aus, ein Klick in die Noten springt im Song dorthin."):
                    ui.switch("Gesang bearbeiten", on_change=lambda e: roll.set_editable(e.value)) \
                        .props("dense").mark("edit-melody") \
                        .tooltip("Töne der Gesangsmelodie nach oben oder unten ziehen, oder anklicken und mit den "
                                 "Pfeiltasten verschieben (mit Umschalt um eine Oktave). Am rechten Rand gezogen "
                                 "oder mit Pfeil links/rechts wird ein Ton kürzer oder länger. Doppelklick auf einen "
                                 "Ton: nur seine Phrase neu singen, mit anderem StyleShift oder anderer Stimme.")
                legend = ui.row().classes("gap-1")
                roll = PianoRoll().classes("w-full")
                with ui.row().classes("items-center gap-1") as edit_row:
                    edits_label = ui.label().classes("text-caption").mark("edits")
                    # 1.7.1: eigener Name; bis 1.7.0 hieß er wie der Knopf Video-Vorschau, der dann ohne geänderte
                    # Töne immer ausgegraut war
                    listen_button = ui.button("Vorschau", icon="hearing", on_click=lambda: listen()) \
                        .props("outline dense no-caps").mark("preview-edits") \
                        .tooltip("Die geänderten Stellen sofort anhören, mit einem Synth statt Gesang")
                    resing_button = ui.button("Neu singen", icon="record_voice_over", on_click=lambda: resing()) \
                        .props("unelevated dense no-caps color=secondary").mark("resing") \
                        .tooltip("Derselbe Song mit den geänderten Tönen; was sich nicht geändert hat, bleibt")
                    ui.button("Änderungen verwerfen", icon="undo", on_click=lambda: drop_edits()) \
                        .props("flat dense no-caps").mark("drop-edits")
            with ui.card().classes("w-full vg-card").mark("phrase-repair-card"):
                aussehen.card_head("healing", "Eine Gesangsphrase reparieren",
                                   "Klingt eine Zeile schief? Nur sie neu singen lassen; Stimme und StyleShift lassen "
                                   "sich mit NEUTRINO ändern. Der bisherige Song bleibt erhalten.", color="amber")
                phrase_select = ui.select({}, label="Phrase", on_change=lambda: select_phrase()) \
                    .classes("w-full").mark("repair-phrase")
                phrase_status = ui.label("Erst einen Song mit Gesang erzeugen.") \
                    .classes("text-caption").mark("repair-status")
                with ui.row().classes("w-full items-center gap-4"):
                    repair_voice = ui.select([], label="Stimme").classes("col").mark("repair-voice")
                    repair_shift = ui.number("StyleShift", value=0, min=-6, max=6, step=1, precision=0) \
                        .classes("w-32").mark("repair-shift") \
                        .tooltip("Minus = dunkler und ruhiger, plus = heller und kräftiger")
                repair_button = ui.button("Nur diese Phrase neu singen", icon="record_voice_over",
                                          on_click=lambda: repair_phrase()) \
                    .props("unelevated no-caps color=secondary").mark("repair-phrase-start")
                for control in (phrase_select, repair_voice, repair_shift, repair_button):
                    control.set_enabled(False)

        # ── Rechts: Einstellungen und Verlauf, mit Seitenleiste ───────────────────────
        # 1.15.0: die Tabs stehen untereinander links in der Karte; bis 1.14 liefen zehn Tabs nebeneinander über den
        # Rand, und Verlauf und Pfade waren erst mit dem Pfeil zu erreichen
        with ui.card().classes("vg-settings").style("flex: 6; min-width: 520px").mark("settings-card"):
            refresh_simple = refresh_text = refresh_werkstatt = lambda: None    # bis die Tabs stehen
            with ui.element("div").classes("vg-rail"), ui.element("div").classes("vg-rail-inner"):
                with ui.tabs().props("vertical dense no-caps").classes("w-full") as tabs:
                    tab_items = {}
                    for name, (icon, text, about) in aussehen.TABS.items():
                        tab_items[name] = ui.tab(name, label=text, icon=icon).mark(f"tab-{name}")
                        aussehen.tip(tab_items[name], about, delay=700)
            tabs.on_value_change(lambda e: refresh_text() if e.value == "Text" else
                                 refresh_simple() if e.value == "Einfach" else
                                 refresh_werkstatt() if e.value == "Werkstatt" else None)
            with ui.column().classes("vg-settings-body"):
                search_box = einstellungssuche.search_box(lambda name: panel_box.set_value(name))     # 1.17.0
                with ui.tab_panels(tabs, value="Einfach" if settings.simple_view else "Song") \
                        .classes("w-full bg-transparent") as panel_box:
                    with ui.tab_panel("Einfach"):
                        refresh_simple = einfach.simple_panel(settings, lambda: _singers(settings),
                                                              lambda: generate(), lambda: open_duel(),
                                                              lambda: open_text_builder(), lambda: hooks(),
                                                              lambda: panel_box.set_value("Werkstatt"))
                    # 1.13.0: die Song-Werkstatt, in beiden Ansichten
                    with ui.tab_panel("Werkstatt"):
                        aussehen.intro("Werkstatt")
                        refresh_werkstatt = werkstatt_gui.werkstatt_panel(settings, werkstatt_gui.Werkzeuge(
                            job=job, set_busy=lambda busy: set_busy(busy), play=lambda name, path: play(name, path),
                            generate=lambda **kwargs: generate(**kwargs), singers=lambda: _singers(settings),
                            save_settings=lambda: save_settings(), host=dialog_host,
                            changed=lambda: (refresh_text(), refresh_simple())))
                    with ui.tab_panel("Song"):
                        aussehen.intro("Song")
                        panels.song_panel(settings, picker, lambda new: assign(settings, new))
                    with ui.tab_panel("Text"):
                        aussehen.intro("Text")
                        ui.button("Text-Baukasten", icon="edit_note", on_click=lambda: open_text_builder()) \
                            .props("unelevated no-caps color=secondary").mark("text-builder-open") \
                            .tooltip("Japanischen Text aus fertigen Zeilen zusammensetzen: Thema, Stimmung, Titelwort")
                        refresh_text = panels.text_panel(settings)
                    with ui.tab_panel("Band"):
                        aussehen.intro("Band")
                        panels.band_panel(settings)
                    with ui.tab_panel("Gesang"):
                        aussehen.intro("Gesang")
                        singer_select, duet_select, support_select = panels.voice_panel(settings, _singers(settings),
                                                                                         picker)
                    with ui.tab_panel("Mix"):
                        aussehen.intro("Mix")
                        panels.mix_panel(settings)
                    with ui.tab_panel("Video"):
                        aussehen.intro("Video")
                        panels.video_panel(settings, picker)
                    with ui.tab_panel("Verlauf"):
                        aussehen.intro("Verlauf")
                        with ui.row().classes("w-full items-center flex-wrap gap-2"):
                            library_search = ui.input(placeholder="Suchen: Name, Notiz, Stil, Seed, Datum") \
                                .props("dense outlined clearable").classes("col min-w-40").mark("library-search") \
                                .on_value_change(lambda: show_history())
                            library_favorites = ui.switch("★", on_change=lambda: show_history()).props("dense") \
                                .mark("library-favorites").tooltip("Nur Favoriten zeigen")
                            library_sort = ui.select(history.SORTS, value="neu", on_change=lambda: show_history()) \
                                .props("dense outlined").classes("w-44").mark("library-sort")
                            # 1.12.0 (FIR-78): nach Stil und Stimme filtern
                            library_style = ui.select({"": "alle Stile"}, value="",
                                                      on_change=lambda: show_history()) \
                                .props("dense outlined").classes("w-44").mark("library-style")
                            library_singer = ui.select({"": "alle Stimmen"}, value="",
                                                       on_change=lambda: show_history()) \
                                .props("dense outlined").classes("w-40").mark("library-singer")
                        history_legend()
                        history_box = ui.column().classes("w-full")
                    with ui.tab_panel("Pfade"):
                        aussehen.intro("Pfade")
                        with aussehen.group("Was die App gefunden hat", "fact_check",
                                            "NEUTRINO, Instrumente, Klänge und Helfer auf diesem PC.", opened=True,
                                            color="green"):
                            paths_status = ui.column().classes("gap-0")
                        panels.paths_panel(settings, picker, lambda: show_status(), lambda: tidy(),
                                           lambda: show_help())
                aussehen.end_of_tabs()

    def toggle_help() -> None:
        """1.15.0: Erklärtexte ein- oder ausblenden (settings.show_help)."""
        settings.show_help = not settings.show_help
        show_help()
        save_settings()
        ui.notify("Erklärungen sind an: unter jedem Schalter steht, was er macht." if settings.show_help else
                  "Erklärungen sind aus. Die Maus auf einem Schalter zeigt sie als Tooltip; die Glühbirne oben holt "
                  "sie zurück.", type="info")

    def show_help() -> None:
        body.classes(remove="vg-no-help") if settings.show_help else body.classes(add="vg-no-help")
        help_button.props(f"icon={'lightbulb' if settings.show_help else 'lightbulb_outline'} "
                          f"color={'amber' if settings.show_help else 'grey-5'}")

    # ── Song erzeugen ──────────────────────────────────────────────────────────────
    async def reroll(part: str) -> None:
        kind = where.value
        result = state["result"]
        if kind and result is not None and kind not in result.settings.active_sections:
            ui.notify(f"Im Song gibt es keine Sektion {labels.SECTIONS.get(kind, kind)}.", type="warning")
            return
        await generate(f"{part}:{kind}" if kind else part)

    async def generate(part: Optional[str] = None, n: Optional[int] = None, same_song: bool = False,
                       draft: bool = False, reopened: Optional[history.Entry] = None) -> None:
        """reopened: ein Song aus dem Verlauf, dessen Gesang project.unpack zurückgelegt hat; er kommt nicht noch
        einmal in den Verlauf."""
        if job.blocked():
            return
        current = settings.model_copy(deep=True)
        if reopened is not None:
            current = current.with_updates(reuse_steps=True)
        result = state["result"]
        if part is not None or same_song:
            if result is None:
                ui.notify("Erst einen Song erzeugen, dann einzelne Teile neu würfeln.", type="warning")
                return
            current = current.with_updates(seed=result.seed, variations=result.settings.variations,
                                           taste_snapshot=result.settings.taste_snapshot, **_same_voice(result))
        elif current.seed is None:
            current = current.with_updates(variations={}, melody_edits={}, melody_lengths={}, phrase_fixes={},
                                           remix_from="", remix_bpm=0)
        save_settings()
        import speicher
        tight = speicher.low_space(current.output_dir())
        if tight:
            ui.notify(tight, type="warning", timeout=10000)
        # 1.11.0: Text, den der Ablauf nicht singt ([Sprechen] ohne Sprechteil, [Chorus 4] bei drei Refrains), fiel bis
        # 1.10 still weg. Jetzt sagt es die App vor dem Erzeugen; der Song entsteht trotzdem.
        lost = lyric_helper.unused_notes(current)
        if lost:
            ui.notify("Nicht alles aus deinem Text wird gesungen: " + " ".join(lost), type="warning",
                      multi_line=True, timeout=15000, close_button="OK")
        simple = settings.simple_view
        if simple:
            current = qualitaet.apply(current)      # die Stufe der einfachen Ansicht; die Schalter bleiben
        if draft:
            current, n = pipeline.draft_settings(current), 1
        n = 1 if simple and not draft else n or int(count.value or 1)
        job.start(einfach.run_kind(settings, settings.quality) if simple and not draft and not part else
                  laufzeit.kind(current, n if not part else 1, draft))
        set_busy(True)
        try:
            if n > 1 or part:
                results = await run.io_bound(pipeline.generate_variants, current, n, (part,) if part else (),
                                             job.report)
            else:
                results = [await run.io_bound(pipeline.generate_song, current, job.report, None, reopened is None)]
        except cancel.Cancelled:
            job.report(job.fraction, CANCELLED)
            ui.notify("Abgebrochen. Fertige Schritte bleiben und werden beim nächsten Mal übernommen.", type="warning")
            results = None
        except Exception as e:  # noqa: BLE001 – jeder Fehler gehört ins Protokoll und auf den Schirm
            log.exception("Song fehlgeschlagen: %s", e)
            job.report(job.fraction, JOB_FAILED)
            ui.notify(f"Fehler: {e}", type="negative", multi_line=True)
            results = None
        finally:
            job.running = False
            set_busy(False)
        results = [r for r in results or [] if r is not None]   # None: abgebrochen, weil die App schließt
        if not results:
            if job.message not in (CANCELLED, JOB_FAILED):
                job.report(job.fraction, JOB_EMPTY)
                show_steps()
            return
        job.finish()
        if settings.done_notice:
            laufzeit.notify("Vloid Songs", f"{len(results)} Fassungen fertig" if len(results) > 1 else
                            f"Song fertig: {results[0].settings.style}, Seed {results[0].seed}", job.elapsed)
        chosen = pipeline.best(results)
        if reopened is not None:
            chosen.history = reopened.audio
        state["result"] = chosen
        settings.variations = chosen.settings.variations
        settings.melody_edits = chosen.settings.melody_edits
        settings.melody_lengths = chosen.settings.melody_lengths
        settings.phrase_fixes = chosen.settings.phrase_fixes
        await show_result(chosen)
        show_history()
        if len(results) > 1:
            panel_box.set_value("Verlauf")
            if chosen.rating:
                ui.notify(f"{len(results)} Fassungen im Verlauf. Geladen ist die beste: {chosen.rating.describe()}",
                          type="positive")
            else:
                ui.notify(f"{len(results)} Fassungen im Verlauf: anhören und die beste behalten", type="positive")

    def open_album() -> None:
        async def choose_folder() -> None:
            path = await picker(folder=True)
            if path:
                texts.set_value(path)

        async def start() -> None:
            dialog.close()
            await make_album(int(count_input.value or 10), list(style_select.value or [settings.style]),
                             texts.value or "", name.value or "")

        with dialog_host, ui.dialog() as dialog, ui.card().classes("w-[30rem]"):
            ui.label("Album über Nacht").classes("text-h6")
            panels.hint("Jeder Song bekommt einen neuen Seed und die typischen Werte seines Stils. Alle landen im "
                        "Verlauf und nummeriert mit Wiedergabeliste im Ordner Alben; mit Bewertung der beste vorn.")
            count_input = ui.number("Wie viele Songs", value=10, min=1, max=album.MAX_SONGS, step=1, precision=0) \
                .classes("w-full").mark("album-count")
            style_select = ui.select(list(STYLES), value=[settings.style], multiple=True, label="Stile (reihum)") \
                .props("use-chips").classes("w-full").mark("album-styles")
            name = ui.input("Name (leer = Nacht und Datum)").classes("w-full").mark("album-name")
            with ui.row().classes("w-full items-end no-wrap"):
                texts = ui.input("Ordner mit Liedtexten (eine .txt pro Song, leer = der eingestellte Text)") \
                    .classes("col").mark("album-texts")
                ui.button(icon="folder_open", on_click=choose_folder).props("flat round dense").tooltip("Ordner wählen")
            ui.switch("Jeder Song in eigener Tonart und leicht anderem Tempo").bind_value(settings, "album_vary") \
                .mark("album-vary")
            with ui.row().classes("w-full justify-end"):
                ui.button("Abbrechen", on_click=dialog.close).props("flat no-caps")
                ui.button("Album starten", icon="nightlight", on_click=start) \
                    .props("unelevated no-caps color=secondary").mark("album-start")
        dialog.open()

    async def make_album(n: int, styles: list, texts: str, name: str) -> None:
        if job.blocked():
            return
        save_settings()
        current = settings.model_copy(deep=True)
        job.start(f"Album|{n}|{current.vocal_engine}")
        set_busy(True)
        try:
            made = await run.io_bound(album.make, current, n, styles, texts, job.report, name)
        except ValueError as e:
            job.report(job.fraction, JOB_FAILED)
            ui.notify(str(e), type="warning")
            made = None
        except cancel.Cancelled:
            job.report(job.fraction, CANCELLED)
            ui.notify("Album-Erzeugung abgebrochen.", type="warning")
            made = None
        except Exception as e:  # noqa: BLE001 – Fehler der Hintergrundarbeit sichtbar machen
            log.exception("Album fehlgeschlagen: %s", e)
            job.report(job.fraction, JOB_FAILED)
            ui.notify(f"Album konnte nicht erzeugt werden: {e}", type="negative", multi_line=True)
            made = None
        finally:
            job.running = False
            set_busy(False)
        if made is None:
            return
        if not made.results:
            job.report(job.fraction, JOB_EMPTY)
            show_steps()
            ui.notify(f"Kein Song fertig geworden: {made.describe()}", type="negative", multi_line=True)
            return
        job.finish()
        if settings.done_notice:
            laufzeit.notify("Vloid Songs", f"Album „{made.name}“ fertig: {made.describe()}", job.elapsed)
        chosen = made.results[0]
        state["result"] = chosen
        await show_result(chosen)
        library_search.set_value(made.name)
        library_sort.set_value("bewertung")
        panel_box.set_value("Verlauf")
        show_history()
        ui.notify(f"Album „{made.name}“ fertig: {made.describe()}", type="positive", multi_line=True)

    async def hooks() -> None:
        if job.blocked():
            return
        original = settings.model_copy(deep=True)
        current = original.model_copy(deep=True)
        result = state["result"]
        if result is not None:
            current = current.with_updates(seed=result.seed, variations=result.settings.variations,
                                           taste_snapshot=result.settings.taste_snapshot)
        if current.simple_view:
            current = qualitaet.apply(current)
        job.start()
        set_busy(True)
        try:
            choices = await run.io_bound(pipeline.hook_choices, current, 3, job.report)
        except ValueError as e:
            job.report(job.fraction, JOB_FAILED)
            ui.notify(str(e), type="warning")
            choices = None
        except cancel.Cancelled:
            job.report(job.fraction, CANCELLED)
            ui.notify("Abgebrochen.", type="warning")
            choices = None
        except Exception as e:  # noqa: BLE001 – jeder Fehler gehört ins Protokoll und auf den Schirm
            log.error("Refrain-Melodien fehlgeschlagen: %s", e)
            job.report(job.fraction, JOB_FAILED)
            ui.notify(f"Fehler: {e}", type="negative", multi_line=True)
            choices = None
        finally:
            job.running = False
            set_busy(False)
        if not choices:
            return
        hook_row.clear()
        hook_row.set_visibility(True)
        choices = pipeline.blind_hook_choices(choices)
        with hook_row:
            for position, choice in enumerate(choices, 1):
                label = f"Refrain {position}"
                with ui.button_group().props("outline"):
                    ui.button(label, icon="play_arrow",
                              on_click=lambda _, c=choice, title=label: play(title, c.preview)) \
                        .props("outline no-caps dense").mark(f"hook-play-{position}")
                    ui.button("nehmen", icon="check", on_click=lambda _, c=choice, s=original: take(c, s)) \
                        .props("outline no-caps dense color=secondary").mark(f"hook-take-{position}")
        await play("Refrain 1", choices[0].preview)

    async def make_remix() -> None:
        result = state["result"]
        if job.running or result is None:
            ui.notify("Erst einen Song erzeugen, dann davon einen Remix machen.", type="warning")
            return
        if job.blocked():
            return
        if not remix_style.value:
            ui.notify("Erst den Stil für den Remix wählen.", type="warning")
            return
        previous = settings.seed
        assign(settings, pipeline.remix(result.settings, remix_style.value))
        ui.notify(f"Remix als {settings.style}: {settings.bpm} BPM" + (
            f", Melodie und Akkorde aus {settings.remix_from}" if settings.remix_from else ""), type="info")
        await generate(n=1)
        settings.seed = previous        # „Song erzeugen“ macht danach wieder einen neuen Song

    async def cast_voices() -> None:
        if job.blocked():
            return
        current = song_now()
        job.start()
        set_busy(True)
        try:
            auditions = await run.io_bound(casting.cast, current, job.report)
        except ValueError as e:
            job.report(job.fraction, JOB_FAILED)
            ui.notify(str(e), type="warning")
            auditions = None
        except cancel.Cancelled:
            job.report(job.fraction, CANCELLED)
            ui.notify("Abgebrochen.", type="warning")
            auditions = None
        except Exception as e:  # noqa: BLE001 – jeder Fehler gehört ins Protokoll und auf den Schirm
            log.error("Stimmen-Casting fehlgeschlagen: %s", e)
            job.report(job.fraction, JOB_FAILED)
            ui.notify(f"Fehler: {e}", type="negative", multi_line=True)
            auditions = None
        finally:
            job.running = False
            set_busy(False)
        if not auditions:
            return
        cast_row.clear()
        with cast_row:
            for a in auditions:
                with ui.button_group().props("outline"):
                    ui.button(a.singer, icon="play_arrow", on_click=lambda _, a=a: play(a.singer, a.wav)) \
                        .props("outline no-caps dense").mark(f"cast-play-{a.singer}") \
                        .tooltip(a.hint or "Stimme anhören")
                    ui.button(icon="favorite", on_click=lambda _, a=a: keep_voice(a.singer)) \
                        .props("outline dense color=secondary").mark(f"cast-keep-{a.singer}") \
                        .tooltip(f"{a.singer} singt ab jetzt {current.style}")
        await play(auditions[0].singer, auditions[0].wav)

    def song_now() -> SongSettings:
        """Die Einstellungen mit dem Seed des Songs, der gerade da ist (fürs Casting und das Hör-Duell)."""
        current = settings.model_copy(deep=True)
        result = state["result"]
        if result is not None:
            current = current.with_updates(seed=result.seed, variations=result.settings.variations,
                                           taste_snapshot=result.settings.taste_snapshot, **_same_voice(result))
        return current

    def open_duel() -> None:
        save_settings()
        hoerduell.open_duel(dialog_host, settings, song_now, job, set_busy, file_url, take_duel)

    def take_duel(new: SongSettings) -> None:
        assign(settings, new)
        save_settings()
        tidy()

    def show_view() -> None:
        """Einfach: nur die Tabs Einfach, Werkstatt und Verlauf, ohne Noten, Neu würfeln, Album und Fassungen. Profi:
        alles außer Einfach."""
        simple = settings.simple_view
        for name, tab in tab_items.items():
            tab.set_visibility(name in ("Einfach", "Werkstatt", "Verlauf") if simple else name != "Einfach")
        for element in (notes_card, reroll_card, album_button, count, zip_button, notes_button,
                        search_box):
            element.set_visibility(not simple)
        if simple and panel_box.value not in ("Einfach", "Werkstatt", "Verlauf"):
            panel_box.set_value("Einfach")
        elif not simple and panel_box.value == "Einfach":
            panel_box.set_value("Song")
        if simple:
            refresh_simple()

    def open_text_builder() -> None:
        from gui import textbau
        textbau.open_builder(dialog_host, settings, lambda: (refresh_text(), refresh_simple()))

    def tidy() -> None:
        """Schalter, die im Hör-Duell keinen hörbaren Unterschied machten, ausblenden (settings.tidy_switches)."""
        hidden = hoer_duell.inaudible() if settings.tidy_switches else set()
        for candidate in hoer_duell.CANDIDATES:
            for marker in (f"switch-{candidate.field}", f"option-{candidate.field}"):     # 1.15.0: mit Erklärung
                for element in ElementFilter(marker=marker):
                    element.set_visibility(candidate.field not in hidden)

    def keep_voice(singer: str) -> None:
        casting.remember(settings, singer)
        settings.singer = singer
        save_settings()
        ui.notify(f"{singer} singt ab jetzt {settings.style}. Beim Wechsel des Stils wählt die App die gemerkte Stimme.",
                  type="positive")

    async def take(choice, original) -> None:
        """Den ganzen Song mit dieser Refrain-Melodie erzeugen."""
        if settings != original:
            hook_row.clear()
            hook_row.set_visibility(False)
            ui.notify("Die Einstellungen haben sich seit der Vorschau geändert. Bitte die Refrains erneut anhören.",
                      type="warning", multi_line=True)
            return
        settings.seed = choice.settings.seed
        settings.variations = choice.settings.variations
        settings.taste_snapshot = choice.settings.taste_snapshot
        hook_row.clear()
        hook_row.set_visibility(False)
        await generate(n=1)

    # ── Gesang bearbeiten ─────────────────────────────────────────────────────────
    repair_phrases: list = []

    def select_phrase() -> None:
        result = state["result"]
        phrase = next((p for p in repair_phrases if p.index == phrase_select.value), None)
        ready = phrase is not None and result is not None and not job.running
        for control in (repair_voice, repair_shift, repair_button):
            control.set_enabled(ready)
        if not ready:
            return
        source = result.settings
        if source.draft or source.own_vocal or source.duet_singer or source.group_vocals \
                or phrase.section in ("Rap", "Spoken"):
            for control in (repair_voice, repair_shift, repair_button):
                control.set_enabled(False)
            phrase_status.set_text("Nur einzelne synthetisierte Gesangsphrasen lassen sich reparieren; "
                                   "Entwurf, Aufnahme, Duett, Gruppe, Rap und Sprechen sind ausgeschlossen.")
            return
        phrase_status.set_text("Phrase auswählen, dann Stimme und Klang einstellen." if source.vocal_engine == "NEUTRINO"
                               else "Diese Phrase mit derselben Stimme neu singen; Stimmwechsel braucht NEUTRINO.")
        for control in (repair_voice, repair_shift):
            control.set_enabled(source.vocal_engine == "NEUTRINO")
        spb = 60 / source.bpm
        fix = next((v for k, v in sorted(source.phrase_fixes.items(), key=lambda item: float(item[0]))
                    if phrase.start - 0.05 <= float(k) * spb <= phrase.end + 0.05), {})
        singers = sorted(set(_singers(source)) | {source.singer} | {fix.get("singer") or source.singer})
        repair_voice.set_options(singers, value=fix.get("singer") or source.singer)
        repair_shift.set_value(fix.get("style_shift", source.style_shift))

    async def show_phrases(result) -> None:
        nonlocal repair_phrases
        repair_phrases = []
        phrase_select.set_options({}, value=None)
        phrase_select.set_enabled(False)
        select_phrase()
        try:
            found = await run.io_bound(pipeline.list_vocal_phrases, result) or []
        except ValueError as e:
            phrase_status.set_text(str(e))
            return
        except Exception:
            log.exception("Gesangsphrasen konnten nicht geladen werden")
            phrase_status.set_text("Gesangsphrasen konnten nicht geladen werden. Der Song kann weiter angehört werden.")
            return
        if state["result"] is not result:
            return
        repair_phrases = found
        options = {p.index: f"{p.index + 1}. {labels.SECTIONS.get(p.section, p.section)} · "
                   f"{p.start:.1f}–{p.end:.1f} s · {p.text}" for p in repair_phrases}
        phrase_select.set_options(options, value=repair_phrases[0].index if repair_phrases else None)
        phrase_select.set_enabled(bool(repair_phrases) and not job.running)
        phrase_status.set_text("Phrase auswählen, dann Stimme und Klang einstellen." if repair_phrases else
                               "Für diesen Song sind keine reparierbaren Gesangsphrasen vorhanden.")
        select_phrase()

    async def repair_phrase() -> None:
        if job.blocked():
            return
        result = state["result"]
        phrase = next((p for p in repair_phrases if p.index == phrase_select.value), None)
        if result is None or phrase is None:
            return
        source = result.settings
        if source.draft or source.own_vocal or source.duet_singer or source.group_vocals \
                or phrase.section in ("Rap", "Spoken"):
            return
        fix = {"style_shift": int(repair_shift.value or 0), "singer": repair_voice.value or source.singer}
        current = source.model_copy(deep=True)
        if source.vocal_engine == "NEUTRINO":
            spb = 60 / source.bpm
            fixes = {k: v for k, v in source.phrase_fixes.items()
                     if not phrase.start - 0.05 <= float(k) * spb <= phrase.end + 0.05}
            current.phrase_fixes = {**fixes, edit_key(phrase.start / spb): fix}
        job.start()
        set_busy(True)
        try:
            repaired = await run.io_bound(pipeline.repair_vocal_phrase, current, result, phrase.index, job.report)
            if repaired is not None:
                state["result"] = repaired
                settings.phrase_fixes = repaired.settings.phrase_fixes
                await show_result(repaired)
                show_history()
                job.report(1.0, "Phrase repariert")
        except cancel.Cancelled:
            job.report(job.fraction, CANCELLED)
            ui.notify("Reparatur abgebrochen. Der bisherige Song bleibt erhalten.", type="warning")
        except Exception as e:
            log.exception("Phrase reparieren fehlgeschlagen")
            job.report(job.fraction, JOB_FAILED)
            ui.notify(f"Phrase konnte nicht repariert werden: {e}", type="negative", multi_line=True)
        finally:
            job.running = False
            set_busy(False)

    undo_steps: list = []       # (Änderungen vorher, Längen vorher, der Ton vorher) für Strg+Z

    def remember(start: float) -> None:
        vocal = next((i for i, t in enumerate(roll.tracks) if t.get("key") == "vocals"), None)
        note = next((list(n) for n in roll.notes if n[3] == vocal and abs(n[0] - start) < 1e-3), None)
        undo_steps.append((dict(settings.melody_edits), dict(settings.melody_lengths), note))
        del undo_steps[:-50]

    def undo() -> None:
        """Strg+Z: die letzte Änderung an einem Ton zurücknehmen."""
        if not undo_steps:
            ui.notify("Keine Änderung an den Noten zum Zurücknehmen.")
            return
        edits, lengths, note = undo_steps.pop()
        settings.melody_edits, settings.melody_lengths = edits, lengths
        if note:
            roll.move(note[0], note[2])
            roll.resize(note[0], note[1])
        show_edits()

    def on_edit(e) -> None:
        result = state["result"]
        if result is None:
            return
        start, pitch = float(e.args["start"]), int(e.args["pitch"])
        remember(start)
        key = meter.get(result.settings.meter).edit_key(start * result.settings.bpm / 60)
        settings.melody_edits = {**settings.melody_edits, key: pitch}
        roll.move(start, pitch)
        show_edits()

    def on_resize(e) -> None:
        result = state["result"]
        if result is None:
            return
        start, end = float(e.args["start"]), float(e.args["end"])
        remember(start)
        bar, per_second = meter.get(result.settings.meter), result.settings.bpm / 60
        beats = bar.edit_length(start * per_second, end * per_second)
        settings.melody_lengths = {**settings.melody_lengths, bar.edit_key(start * per_second): beats}
        roll.resize(start, end)
        show_edits()

    def on_phrase(e) -> None:
        """Doppelklick auf einen Ton: seine Phrase mit anderem StyleShift oder anderer Stimme neu singen (E3)."""
        result = state["result"]
        if result is None:
            return
        found = media.phrase_at(result, float(e.args["start"]))
        if found is None:
            return
        start, end = found
        source = result.settings
        spb = 60.0 / source.bpm
        same = [k for k in source.phrase_fixes if start - 0.05 <= float(k) * spb <= end + 0.05]
        before = source.phrase_fixes.get(same[0], {}) if same else {}
        singers = sorted(set(_singers(source)) | {source.singer} | {before.get("singer") or source.singer})

        def keep(fix: Optional[dict]) -> None:
            fixes = {k: v for k, v in settings.phrase_fixes.items() if k not in same}
            if fix:
                fixes[edit_key(start / spb)] = fix
            settings.phrase_fixes = fixes
            dialog.close()
            show_edits()

        async def sing() -> None:
            phrase = next((p for p in repair_phrases if p.start - 0.05 <= start <= p.end + 0.05), None)
            if phrase is None:
                ui.notify("Für diesen Song ist keine einzelne Gesangsphrase reparierbar.", type="warning")
                return
            phrase_select.set_value(phrase.index)
            repair_voice.set_options(sorted(set(singers) | {voice.value}), value=voice.value)
            repair_shift.set_value(shift.value)
            dialog.close()
            await repair_phrase()

        with dialog_host, ui.dialog() as dialog, ui.card().classes("w-96"):
            ui.label(f"Phrase bei {start:.1f} s neu singen").classes("text-h6")
            with ui.row().classes("w-full items-center gap-4"):
                ui.label("StyleShift").classes("w-24")
                shift = ui.slider(min=-6, max=6, step=1, value=before.get("style_shift", source.style_shift)) \
                    .props("label markers").classes("col").mark("phrase-shift")
            voice = ui.select(singers, value=before.get("singer") or source.singer, label="Stimme") \
                .classes("w-full").mark("phrase-singer")
            panels.hint("Nur diese Phrase singt NEUTRINO neu, der Rest des Gesangs bleibt, wie er ist. Minus = dunkler "
                        "und ruhiger, plus = heller und kräftiger.")
            with ui.row().classes("w-full justify-end"):
                if same:
                    ui.button("Wie vorher", icon="undo", on_click=lambda: keep(None)).props("flat no-caps") \
                        .mark("phrase-reset")
                ui.button("Abbrechen", on_click=dialog.close).props("flat no-caps")
                ui.button("Neu singen", icon="record_voice_over", on_click=sing) \
                    .props("unelevated no-caps color=secondary").mark("phrase-sing")
        dialog.open()

    def show_edits() -> None:
        n = _edited(settings)
        edits_label.set_text(_edits(settings))
        edit_row.set_visibility(n > 0)
        resing_button.set_enabled(n > 0 and not job.running)
        listen_button.set_enabled(n > 0 and not job.running)

    async def listen() -> None:
        """Die geänderten Stellen sofort anhören: Synth über der Band, ohne neu zu singen."""
        result = state["result"]
        if result is None:
            return
        path = await run.io_bound(preview.render, result, dict(settings.melody_edits), dict(settings.melody_lengths))
        if path is None:
            ui.notify("Keine Änderung zum Anhören gefunden.", type="warning")
            return
        await play("Vorschau der Änderungen", path)

    async def resing() -> None:
        """Derselbe Song mit den geänderten Tönen; unveränderte Spuren werden nicht neu gerendert."""
        await generate(n=1, same_song=True)
        show_edits()

    async def drop_edits() -> None:
        undo_steps.clear()
        settings.melody_edits = {}
        settings.melody_lengths = {}
        settings.phrase_fixes = {}
        show_edits()
        result = state["result"]
        if result is not None:
            data = await run.io_bound(media.piano_roll, result)
            if data is not None:
                roll.show(data)

    roll.on("edit", on_edit)
    roll.on("resize", on_resize)
    roll.on("phrase", on_phrase)

    # ── Tastenkürzel (v6 Nr. 19) ──────────────────────────────────────────────────
    async def on_key(e) -> None:
        """Leertaste spielt oder hält an, Strg+Enter erzeugt den Song, Strg+Z nimmt die letzte Notenänderung
        zurück. Nicht beim Schreiben in einem Feld (ui.keyboard übergeht Eingaben, Listen und Knöpfe)."""
        if not settings.shortcuts or not e.action.keydown or e.action.repeat:
            return
        ctrl = e.modifiers.ctrl or e.modifiers.meta
        if e.key.code == "Space" and not ctrl:
            player.toggle()
        elif ctrl and e.key.name == "Enter":
            await generate()
        elif ctrl and e.key.code == "KeyZ" and not e.modifiers.shift:
            undo()

    ui.keyboard(on_key=on_key).mark("shortcuts")

    # ── Lyric-Video und Vergleich ─────────────────────────────────────────────────
    async def song_name(result, entry=None) -> Optional[str]:
        """1.7.0: der Name für Titelkarte und YouTube. Aus dem Verlauf (auch wenn im Ausgabeordner inzwischen ein
        anderer Song liegt, history.for_result); ohne Namen fragt ein Dialog einmal pro Song. None = abgebrochen.
        1.7.1: entry = ein Song aus dem Verlauf statt des geladenen; Enter übernimmt den Namen; der Dialog geht nur
        über seine Knöpfe zu (bis 1.7.0 schloss ein Klick daneben ihn, und das Video startete still nicht)."""
        if entry is None:
            other = history.folder_differs(result)
            if other is not None:
                ui.notify(f"Im Ausgabeordner liegt inzwischen ein anderer Song (Seed {other}), das Video zeigt ihn. "
                          "Das Video deines Songs machst du im Verlauf mit dem Film-Symbol in seiner Zeile.",
                          type="warning", multi_line=True, timeout=10000)
            entry = history.for_result(result)
            key = entry.audio if entry is not None else f"{result.output_dir}|{other or result.seed}"
        else:
            key = entry.audio
        if entry is not None and entry.label:
            return entry.label
        asked = state.setdefault("names", {})
        if key in asked:
            return asked[key]
        # 1.11.0: ein Vorschlag aus dem Text (Zeile „Titel: …“ vor der ersten Überschrift oder der Hook des Refrains)
        # steht schon im Feld und ist markiert: Enter nimmt ihn, Tippen ersetzt ihn. Bis 1.10 war das Feld leer.
        used = entry.settings if entry is not None else getattr(result, "settings", None)
        suggestion = lyric_helper.title_suggestion(getattr(used or settings, "lyrics", "") or "")
        with dialog_host, ui.dialog().props("persistent") as dialog, ui.card().classes("w-96"):
            ui.label("Wie heißt der Song?").classes("text-h6")
            name = ui.input("Name", value=suggestion).props("autofocus").classes("w-full").mark("video-name")
            name.on("focus", js_handler="(e) => e.target.select()")
            name.on("keydown.enter", lambda: dialog.submit((name.value or "").strip()))
            panels.hint(("Vorschlag aus deinem Text: Enter nimmt ihn, Tippen ersetzt ihn. " if suggestion else "")
                        + "Der Name steht groß am Anfang des Videos und bleibt im Verlauf (dort mit dem Stift "
                        "änderbar). Ohne Namen gibt es keine Titelkarte.")
            with ui.row().classes("w-full justify-end"):
                ui.button("Abbrechen", on_click=lambda: dialog.submit(None)).props("flat no-caps") \
                    .mark("video-name-cancel")
                ui.button("Ohne Namen", on_click=lambda: dialog.submit("")).props("flat no-caps") \
                    .mark("video-name-skip")
                ui.button("Weiter", icon="check", on_click=lambda: dialog.submit((name.value or "").strip())) \
                    .props("unelevated no-caps color=secondary").mark("video-name-ok")
        answer = await dialog
        try:
            dialog.delete()
        except ValueError:          # die Seite ist inzwischen zu (Fenster geschlossen, Handy weg)
            pass
        if answer is None:
            ui.notify("Abgebrochen, es entsteht kein Video.", type="info")
            return None
        asked[key] = answer
        if answer and entry is not None:
            history.set_details(entry, label=answer)
            show_history()
        return answer

    def video_failed(what: str, e: BaseException) -> None:
        """1.7.1: jeder Fehler beim Video steht auf dem Schirm und mit allen Einzelheiten im Protokoll. Bis 1.7.0
        meldete die App nur RuntimeError; alles andere verschwand im Hintergrund, und der Fortschritt sagte „Fertig“."""
        log.exception("%s fehlgeschlagen: %s", what, e)
        ui.notify(f"{what} ging nicht: {type(e).__name__}: {e}. Die Einzelheiten stehen im Protokoll unter dem "
                  "Fortschritt; Hilfe › Fehlerbericht speichern packt sie zum Mitschicken ein.", type="negative",
                  multi_line=True, timeout=0, close_button="OK")

    def video_source(entry=None) -> tuple:
        """1.7.1: (geladener Song, Eintrag im Verlauf) fürs Video. entry: ein Song aus dem Verlauf. Sonst der geladene
        Song, und ist keiner geladen (nach dem Start der App), der neueste im Verlauf. (None, None): es gibt keinen."""
        if entry is not None:
            return None, entry
        if state["result"] is not None:
            return state["result"], None
        newest = next(iter(history.entries(settings.output_dir())), None)
        if newest is not None:
            ui.notify(f"Kein Song geladen, das Video kommt vom neuesten im Verlauf: {_song_name(newest)}",
                      type="info", multi_line=True)
        return None, newest

    async def loaded(result, entry):
        """Der Song fürs Video mit dem Aussehen aus dem Tab Video (pipeline.with_look); ein Song aus dem Verlauf wird
        dafür gelesen (pipeline.from_history), das kann bei älteren Songs etwas dauern."""
        if result is None:
            job.report(0.03, "Video: lese den Song aus dem Verlauf...")
            result = await run.io_bound(pipeline.from_history, entry, settings.model_copy(deep=True), job.report)
        return pipeline.with_look(result, settings)

    async def make_video(preview: bool = False, entry=None) -> None:
        if job.running:
            ui.notify("Gerade entsteht noch etwas, das Video geht danach.", type="warning")
            return
        result, entry = video_source(entry)
        if result is None and entry is None:
            ui.notify("Erst einen Song erzeugen.", type="warning")
            return
        if job.blocked():
            return
        label = await song_name(result, entry)
        if label is None or job.running or job.blocked():
            return
        job.start()
        job.report(0.02, "Baue Video-Vorschau..." if preview else "Baue Lyric-Video...")
        set_busy(True)
        done = "Fertig"
        try:
            result = await loaded(result, entry)
            path = await run.io_bound(pipeline.lyric_video, result, None, label, preview, job.report)
        except RuntimeError as e:
            log.warning("Lyric-Video: %s", e)
            ui.notify(str(e), type="warning", multi_line=True)
            path, done = None, VIDEO_FAILED
        except cancel.Cancelled:
            ui.notify("Abgebrochen.", type="warning")
            path, done = None, CANCELLED
        except Exception as e:  # noqa: BLE001 – jeder Fehler gehört ins Protokoll und auf den Schirm
            video_failed("Die Video-Vorschau" if preview else "Das Lyric-Video", e)
            path, done = None, VIDEO_FAILED
        finally:
            job.report(1.0 if done == "Fertig" else job.fraction, done)
            job.running = False
            set_busy(False)
        if path and preview:
            media.open_folder(path)          # öffnet die Datei im Videoplayer
        elif path:
            ui.notify(f"Lyric-Video gespeichert: {path}", type="positive", multi_line=True)
            ui.download.file(path)

    async def make_youtube(entry=None) -> None:
        if job.running:
            ui.notify("Gerade entsteht noch etwas, das YouTube-Paket geht danach.", type="warning")
            return
        result, entry = video_source(entry)
        if result is None and entry is None:
            ui.notify("Erst einen Song erzeugen.", type="warning")
            return
        if job.blocked():
            return
        label = await song_name(result, entry)
        if label is None or job.running or job.blocked():
            return
        job.start()
        set_busy(True)
        try:
            result = await loaded(result, entry)
            package = await run.io_bound(youtube.make, result, label, job.report)
        except RuntimeError as e:
            log.warning("YouTube: %s", e)
            job.report(job.fraction, JOB_FAILED)
            ui.notify(str(e), type="warning", multi_line=True)
            package = None
        except cancel.Cancelled:
            job.report(job.fraction, CANCELLED)
            ui.notify("Abgebrochen.", type="warning")
            package = None
        except Exception as e:  # noqa: BLE001 – jeder Fehler gehört ins Protokoll und auf den Schirm
            video_failed("Fertig für YouTube", e)
            job.report(job.fraction, JOB_FAILED)
            package = None
        finally:
            job.running = False
            set_busy(False)
        if package:
            ui.notify(f"Fertig für YouTube: {package.describe()}", type="warning" if package.problems else "positive",
                      multi_line=True)
            media.open_folder(package.folder)

    def choose(slot: str, entry) -> None:
        state["compare"][slot] = entry
        show_compare()

    def show_compare() -> None:
        compare_row.clear()
        chosen = state["compare"]
        if not any(chosen.values()):
            return
        with compare_row:
            ui.label("Vergleich:").classes("text-caption q-mr-xs")
            for slot in ("A", "B"):
                entry = chosen[slot]
                if entry is None:
                    ui.label(f"{slot}: im Verlauf wählen").classes("text-caption text-grey-6")
                    continue
                ui.button(f"{slot}: {entry.created:%H:%M} {entry.settings.style}",
                          on_click=lambda _, sl=slot, e=entry: play(f"{sl} · {describe(e.settings)}", e.audio)) \
                    .props("outline dense no-caps").mark(f"compare-{slot}") \
                    .tooltip("Wechselt an derselben Stelle im Song")
            ui.button(icon="close", on_click=lambda: (state["compare"].update(A=None, B=None), show_compare())) \
                .props("flat round dense").mark("compare-close").tooltip("Vergleich schließen")

    async def show_result(result) -> None:
        await show_phrases(result)
        song_label.set_text(("Entwurf · " if result.settings.draft else "") + describe(result.settings))
        full_button.set_visibility(result.settings.draft)
        lyrics_view.show(await run.io_bound(media.lyrics, result) or [])
        text, warn = media.sung_by(result)
        sung_label.set_text(text)
        sung_label.set_visibility(bool(text))
        profile = await run.io_bound(media.profile, result)
        profile_label.set_text(profile)
        profile_label.set_visibility(bool(profile))
        sung_label.classes(replace="text-caption " + ("text-negative text-weight-bold" if warn else "text-grey-5"))
        text, warn = media.hearing(result)
        hearing_label.set_text(text)
        hearing_label.set_visibility(bool(text))
        hearing_label.classes(replace="text-caption " + ("text-warning" if warn else "text-grey-5"))
        import render_status
        warnings = getattr(result, "warnings", ()) or render_status.warnings(result.wav_files)
        render_label.set_text(" · ".join(warnings))
        render_label.set_visibility(bool(warnings))
        show_failures(result)
        found = show_stems(result)
        if found:
            await play(*next(iter(found.items())))
        data = await run.io_bound(media.piano_roll, result)
        if data is None:        # die App wird gerade beendet
            return
        undo_steps.clear()
        roll.show(data)
        show_edits()
        legend.clear()
        with legend:
            for i, track in enumerate(data["tracks"]):
                ui.chip(track["name"], color=track["color"], text_color="black",
                        on_click=lambda e, i=i: toggle_track(e.sender, i)).props("dense clickable")

    def show_stems(result) -> dict:
        found = media.stems(result)
        stem_row.clear()
        with stem_row:
            if found:
                ui.label("Anhören:").classes("text-caption self-center q-mr-xs")
            for name, path in found.items():
                ui.button(name, on_click=lambda _, n=name, p=path: play(n, p)) \
                    .props("dense no-caps " + ("unelevated" if name == "Mix" else "outline")) \
                    .mark(f"stem-{name}")
        versions_button.set_visibility(pipeline.can_make_versions(result))
        return found

    def show_failures(result) -> None:
        """1.16.0 (Nr. 23): welche Bausteine beim Song ausgefallen sind, mit Grund und Knopf."""
        failures = list(getattr(result, "failures", ()) or ()) if settings.show_failures else []
        ausfall.rows(failure_box, failures, settings)

    async def make_versions() -> None:
        """1.16.0 (Nr. 22): Off-Vocal und A-cappella für den Song, der gerade in der App ist."""
        result = state["result"]
        if job.running:
            ui.notify("Gerade entsteht noch etwas, Off-Vocal und A-cappella gehen danach.", type="warning")
            return
        if result is None or job.blocked():
            return
        job.start()
        set_busy(True)
        done = "Fertig"
        try:
            await run.io_bound(pipeline.make_versions, result, job.report)
        except RuntimeError as e:
            ui.notify(str(e), type="warning", multi_line=True)
            done = JOB_FAILED
        except cancel.Cancelled:
            ui.notify("Abgebrochen.", type="warning")
            done = CANCELLED
        finally:
            job.report(1.0 if done == "Fertig" else job.fraction, done)
            job.running = False
            set_busy(False)
        if done == "Fertig":
            show_stems(result)
            ui.notify("Off-Vocal und A-cappella sind fertig: im Player unter „Anhören“ und im Ausgabeordner.",
                      type="positive")

    async def play(name: str, path: str) -> None:
        if not os.path.exists(path):
            ui.notify("Die Datei gibt es nicht mehr.", type="warning")
            return
        loaded = await run.io_bound(media.peaks, path)
        if loaded is None:      # die App wird gerade beendet
            return
        empty_song.set_visibility(False)
        player.set_visibility(True)
        player.show(file_url(path), name, *loaded)

    def toggle_track(chip, index: int) -> None:
        hidden = set(roll.hidden)
        if index in hidden:
            hidden.discard(index)
        else:
            hidden.add(index)
        chip.classes(toggle="opacity-30")
        roll.set_hidden(list(hidden))

    def lock_seed() -> None:
        result = state["result"]
        if result is None:
            ui.notify("Erst einen Song erzeugen.", type="warning")
            return
        settings.seed = result.seed
        settings.variations = result.settings.variations
        settings.taste_snapshot = result.settings.taste_snapshot      # derselbe Song: mit demselben Geschmack
        for name, value in _same_voice(result).items():               # 1.12.0: und mit der Stimme, die ihn sang
            setattr(settings, name, value)
        ui.notify(f"Seed {result.seed} festgehalten: „Song erzeugen“ macht jetzt diesen Song mit deinen Änderungen")

    def download_mp3() -> None:
        result = state["result"]
        audio = result.audio if result is not None else None
        if not audio or not os.path.exists(audio):
            ui.notify("Noch kein Song zum Herunterladen.", type="warning")
            return
        name = f"song_{result.settings.style.replace(' ', '-')}_{result.seed}{os.path.splitext(audio)[1]}"
        ui.download.file(audio, name)

    async def export_zip() -> None:
        result = state["result"]
        if result is None:
            ui.notify("Noch kein Song zum Exportieren.", type="warning")
            return
        from exporter import exportiere_projekt
        name = f"song_{result.settings.style.replace(' ', '-')}_{result.seed}.zip"
        target = os.path.join(result.output_dir, "export", name)
        path = await run.io_bound(exportiere_projekt, result, target)
        if path is None:        # die App wird gerade beendet
            return
        ui.notify(f"ZIP gespeichert: {path}", type="positive", multi_line=True)
        ui.download.file(path)

    async def export_notes() -> None:
        result = state["result"]
        if result is None:
            ui.notify("Noch kein Song zum Exportieren.", type="warning")
            return
        from exporter import exportiere_noten
        target = os.path.join(result.output_dir, "export", f"noten_{result.seed}.zip")
        try:
            path = await run.io_bound(exportiere_noten, result, target)
        except FileNotFoundError as e:
            ui.notify(str(e), type="warning")
            return
        if path is None:
            return
        ui.notify(f"Noten gespeichert: {path}", type="positive", multi_line=True)
        ui.download.file(path)

    # ── Fortschritt, Protokoll, Speichern ──────────────────────────────────────────
    def set_busy(busy: bool) -> None:
        phrase_select.set_enabled(not busy and bool(repair_phrases))
        for control in (repair_voice, repair_shift, repair_button):
            control.set_enabled(not busy and phrase_select.value is not None)
        if not busy:
            select_phrase()
        stop_button.set_visibility(busy)
        stop_button.set_enabled(True)
        if not busy:
            cancel.reset()
        for button in (generate_button, draft_button, full_button, album_button, zip_button, notes_button, video_button,
                       preview_button, youtube_button, hooks_button, cast_button, duel_button, remix_button,
                       versions_button, *reroll_buttons.values()):
            button.set_enabled(not busy)
        resing_button.set_enabled(not busy and _edited(settings) > 0)
        listen_button.set_enabled(not busy and _edited(settings) > 0)
        show_steps()

    def show_steps() -> None:
        progress.set_value(job.fraction)
        if job.running:
            left = job.remaining
            step_label.set_text(f"{job.message} ({job.elapsed:.0f} s{', ' + left if left else ''})")
        elif job.steps:
            done = job.message if job.message in (CANCELLED, VIDEO_FAILED, JOB_FAILED, JOB_EMPTY) else "Fertig"
            step_label.set_text(f"{done} nach {job.elapsed:.0f} s")
        steps_box.clear()
        with steps_box:
            for message, seconds in job.steps[-8:]:
                ui.label(f"{message}  {seconds:.1f} s").classes("text-caption text-grey-5")

    def tick() -> None:
        while not logs.lines.empty():
            log_view.push(logs.lines.get_nowait())
        if job.running:
            show_steps()
        aussehen.recount()
        save_settings()

    def save_settings() -> None:
        current = settings.model_dump()
        if current == state["saved"]:
            return
        try:
            settings.save()
            state["saved"] = current
        except OSError as e:
            log.warning("Einstellungen nicht gespeichert: %s", e)

    def show_status() -> None:
        import band_library
        import sample_library
        import sound_library
        from renderer import engine_name
        from vocal_synthesizer import neutrino_info
        paths_status.clear()
        with paths_status:
            ui.label(neutrino_info(settings.neutrino_dir())).classes("text-caption").mark("neutrino-info")
            ui.label(f"Instrumente mit {engine_name()}").classes("text-caption")
            ui.label(sound_library.status()).classes("text-caption").mark("sound-library")
            ui.label(sample_library.status()).classes("text-caption").mark("sample-library")
            ui.label(band_library.status()).classes("text-caption").mark("band-library")
            ui.label(rating.status()).classes("text-caption").mark("rating-status")
            ui.label(polish.status(settings)).classes("text-caption").mark("polish-status")
        singer_select.set_options(sorted(set(_singers(settings)) | {settings.singer}), value=settings.singer)
        duet_select.set_options(panels.duet_options(_singers(settings), settings), value=settings.duet_singer)
        support_select.set_options(panels.support_options(_singers(settings), settings), value=settings.support_singer)
        show_history()

    # ── Verlauf ──────────────────────────────────────────────────────────────────────
    def clear_history_filters() -> None:
        library_search.set_value("")
        library_favorites.set_value(False)
        library_style.set_value("")
        library_singer.set_value("")
        show_history()

    def show_history() -> None:
        every = history.entries(settings.output_dir())
        styles, singers = history.choices(every)
        for select, found, everything in ((library_style, styles, "alle Stile"),
                                          (library_singer, singers, "alle Stimmen")):
            keep = select.value if select.value in found else ""
            select.set_options({"": everything, **{name: name for name in found}}, value=keep)
        entries = history.find(every, library_search.value or "", bool(library_favorites.value),
                               library_sort.value or "neu", style=library_style.value or "",
                               singer=library_singer.value or "")
        history_box.clear()
        with history_box:
            if not every:
                ui.label("Noch keine Songs im Verlauf. Erzeuge einen Song, um ihn hier wiederzufinden.") \
                    .classes("text-grey-5").mark("library-no-songs")
                return
            ui.label(f"{len(entries)} von {len(every)} Songs angezeigt").classes("text-caption text-grey-5") \
                .mark("library-count")
            kept = f"Die {settings.history_keep} neuesten Songs bleiben" if settings.history_keep else "Alle Songs bleiben"
            panels.hint(f"{kept}; mit Stern markierte, benannte und Album-Songs immer.")
            if not entries:
                ui.label("Keine Songs für diese Suche oder Filter gefunden.").classes("text-grey-5") \
                    .mark("library-empty")
                ui.button("Suche und Filter zurücksetzen", icon="filter_alt_off", on_click=clear_history_filters) \
                    .props("flat no-caps").mark("library-clear-filters")
                return
            with ui.scroll_area().classes("w-full").style("height: 60vh"):
                for nr, entry in enumerate(entries, 1):
                    with ui.row().classes("w-full items-center flex-wrap gap-1 vg-history-row"):
                        ui.button(icon="play_arrow", on_click=lambda _, e=entry: play(_song_name(e), e.audio)) \
                            .props('flat round dense aria-label="Song abspielen"').mark("history-play") \
                            .tooltip("Song abspielen")
                        with ui.column().classes("col min-w-40 gap-0"):
                            if entry.label:
                                ui.label(entry.label).classes("text-body2 text-weight-medium").mark("history-name")
                            sang = f" · {entry.settings.singer}" if entry.settings.singer else ""     # 1.12.0
                            ui.label(f"{entry.created:%d.%m. %H:%M}  {describe(entry.settings)}{sang}") \
                                .classes("text-caption text-grey-5" if entry.label else "text-body2")
                            extra = " · ".join(x for x in (entry.album and f"Album {entry.album}", entry.note) if x)
                            if extra:
                                ui.label(extra).classes("text-caption text-grey-5 ellipsis").mark("history-note")
                        found = rating.Rating.from_dict(entry.rating) if entry.rating else None
                        if found:
                            ui.badge(f"{found.overall:.1f}", color="deep-purple").mark("history-rating") \
                                .tooltip(found.describe())
                        for slot in ("A", "B"):
                            ui.button(slot, on_click=lambda _, sl=slot, e=entry: choose(sl, e)) \
                                .props("flat dense round size=sm").mark(f"history-{slot}-{nr}") \
                                .tooltip(f"Als {slot} vergleichen: im Player zwischen A und B wechseln")
                        ui.button(icon="edit", on_click=lambda _, e=entry: edit(e)) \
                            .props("flat round dense color=grey").mark("history-edit") \
                            .tooltip("Name und Notiz")
                        ui.button(icon="star" if entry.favorite else "star_border",
                                  on_click=lambda _, e=entry: favorite(e)) \
                            .props('flat round dense color=amber aria-label="Favorit umschalten"') \
                            .mark("history-favorite").tooltip("Favorit umschalten")
                        thumbs_menu(entry, nr)
                        ui.button(icon="movie", on_click=lambda _, e=entry: make_video(entry=e)) \
                            .props("flat round dense color=grey").mark("history-video") \
                            .tooltip("Lyric-Video von diesem Song, so wie es gerade im Tab Video eingestellt ist")
                        ui.button(icon="info_outline", on_click=lambda _, e=entry: song_info(e)) \
                            .props("flat round dense color=grey").mark("history-info") \
                            .tooltip("Was steckt in diesem Song? Gewürfeltes, Schalter, was heute anders ist")
                        ui.button(icon="settings_backup_restore", on_click=lambda _, e=entry: restore(e)) \
                            .props("flat round dense").tooltip("Einstellungen dieses Songs übernehmen") \
                            .mark("history-restore")
                        if project.available(entry.audio):
                            ui.button(icon="folder_open", on_click=lambda _, e=entry: reopen(e)) \
                                .props("flat round dense").mark("history-reopen") \
                                .tooltip("Wieder öffnen: der Gesang bleibt, Band und Mix entstehen neu; danach "
                                         "lässt sich der Song weiter bearbeiten")
                        ui.button(icon="delete", on_click=lambda _, e=entry: remove(e)) \
                            .props('flat round dense color=grey aria-label="Song löschen"').mark("history-delete") \
                            .tooltip("Song löschen")

    def song_info(entry) -> None:
        einfach.song_info(dialog_host, entry, settings, einfach.switch_names(ui.context.client))

    def favorite(entry) -> None:
        history.set_favorite(entry, not entry.favorite)
        show_history()

    def thumbs_menu(entry, nr: int) -> None:
        """1.5.0 (C3): Daumen für Klang, Melodie, Stimme und Groove; die Würfel lernen daraus (geschmack.py). Das Menü
        bleibt offen, bis alle Daumen gesetzt sind."""
        buttons = {}

        def look() -> tuple:
            thumbs = entry.thumbs or {}
            up, down = sum(v > 0 for v in thumbs.values()), sum(v < 0 for v in thumbs.values())
            if up and up >= down:
                return "thumb_up", "green"
            return ("thumb_down", "red") if down else ("thumbs_up_down", "grey")

        def paint() -> None:
            icon, color = look()
            main.props(f"icon={icon} color={color}")
            for aspect, (up, down) in buttons.items():
                vote = (entry.thumbs or {}).get(aspect, 0)
                up.props("color=" + ("green" if vote > 0 else "grey"))
                down.props("color=" + ("red" if vote < 0 else "grey"))

        def thumb(aspect: str, direction: int) -> None:
            vote = (entry.thumbs or {}).get(aspect, 0)
            history.set_thumb(entry, aspect, 0 if vote == direction else direction)
            paint()

        icon, color = look()
        with ui.button(icon=icon).props(f"flat round dense color={color}").mark(f"history-thumbs-{nr}") \
                .tooltip("Daumen für Klang, Melodie, Stimme und Groove") as main:
            with ui.menu().props("auto-close=false"), ui.column().classes("q-pa-sm gap-1"):
                panels.hint("Was dir gefällt, würfelt die App öfter, was nicht, seltener.")
                for aspect, text in geschmack.ASPECTS.items():
                    with ui.row().classes("items-center no-wrap gap-1"):
                        ui.label(text).classes("w-20")
                        buttons[aspect] = (
                            ui.button(icon="thumb_up", on_click=lambda _, a=aspect: thumb(a, 1))
                            .props("flat round dense").mark(f"thumb-up-{aspect}-{nr}").tooltip("gefällt mir"),
                            ui.button(icon="thumb_down", on_click=lambda _, a=aspect: thumb(a, -1))
                            .props("flat round dense").mark(f"thumb-down-{aspect}-{nr}")
                            .tooltip("gefällt mir nicht"))
        paint()

    def restore(entry) -> None:
        assign(settings, entry.restore(settings))
        ui.notify("Einstellungen samt Seed übernommen: „Song erzeugen“ macht diesen Song noch einmal",
                  type="positive")

    async def reopen(entry) -> None:
        if job.blocked():
            return
        restored = entry.restore(settings)
        ok, message = await run.io_bound(project.unpack, entry.audio, restored.with_updates(reuse_steps=True),
                                         restored.output_dir())
        ui.notify(message, type="positive" if ok else "warning")
        assign(settings, restored)
        await generate(n=1, reopened=entry)

    def edit(entry) -> None:
        def save() -> None:
            history.set_details(entry, name.value or "", note.value or "")
            dialog.close()
            show_history()

        with dialog_host, ui.dialog() as dialog, ui.card().classes("w-96"):
            ui.label("Song benennen").classes("text-h6")
            name = ui.input("Name", value=entry.label).props("autofocus").classes("w-full").mark("edit-name")
            note = ui.textarea("Notiz", value=entry.note).classes("w-full").mark("edit-note")
            panels.hint("Songs mit Namen bleiben immer im Verlauf.")
            with ui.row().classes("w-full justify-end"):
                ui.button("Abbrechen", on_click=dialog.close).props("flat no-caps")
                ui.button("Speichern", icon="save", on_click=save).props("unelevated no-caps color=secondary") \
                    .mark("edit-save")
        dialog.open()

    def remove(entry) -> None:
        def really() -> None:
            history.delete(entry)
            dialog.close()
            show_history()

        with dialog_host, ui.dialog() as dialog, ui.card():
            ui.label(f"„{_song_name(entry)}“ löschen? Der Song ist dann aus dem Verlauf weg.")
            with ui.row().classes("w-full justify-end"):
                ui.button("Behalten", on_click=dialog.close).props("flat no-caps").mark("delete-keep")
                ui.button("Löschen", icon="delete", on_click=really).props("unelevated no-caps color=negative") \
                    .mark("delete-confirm")
        dialog.open()

    # ── Abbrechen, Weitermachen, Start ────────────────────────────────────────────
    def stop() -> None:
        cancel.request()
        stop_button.set_enabled(False)
        step_label.set_text("Breche ab...")

    def offer_resume() -> None:
        found = resume.pending() if settings.reuse_steps and not job.running else None
        resume_box.clear()
        if found is None:
            return
        saved, started = found
        when = f"am {started:%d.%m. um %H:%M}" if started else "beim letzten Mal"
        with resume_box, ui.card().classes("w-full bg-deep-purple-10").mark("resume"):
            ui.label(f"Der Song {when} ist nicht fertig geworden ({describe(saved)}). Weitermachen? "
                     "Was schon fertig war, wird übernommen.").classes("text-body2")
            with ui.row().classes("gap-2"):
                ui.button("Weitermachen", icon="play_arrow", on_click=lambda: continue_song(saved)) \
                    .props("unelevated no-caps color=secondary").mark("resume-continue")
                ui.button("Verwerfen", icon="close", on_click=lambda: drop_resume()) \
                    .props("flat no-caps").mark("resume-drop")

    async def continue_song(saved: SongSettings) -> None:
        resume_box.clear()
        assign(settings, saved.with_updates(**{f: getattr(settings, f) for f in history.MACHINE_FIELDS}))
        await generate(n=1)

    def drop_resume() -> None:
        resume.finish()
        resume_box.clear()

    def show_overview() -> None:
        with dialog_host:
            dialogs.overview().open()

    def open_update() -> None:
        with dialog_host:
            dialogs.update_dialog(state.get("update")).open()

    async def look_for_update() -> None:
        found = await run.io_bound(updates.available)
        if found:
            state["update"] = found
            update_button.set_text(f"Update {found.version}")
            update_button.set_visibility(True)

    def on_start() -> None:
        if settings.setup_wizard and not einrichten.wizard_done():
            with dialog_host:
                dialogs.setup_wizard(settings, picker, show_status).open()
        elif settings.update_check:
            news = updates.unseen_changes()
            if news:
                with dialog_host:
                    dialogs.whats_new(news, on_overview=lambda: show_overview()).open()
        if settings.update_check:
            ui.timer(3.0, look_for_update, once=True)

    ui.timer(0.3, tick)
    show_help()
    show_status()
    show_edits()
    tidy()
    show_view()
    offer_resume()
    on_start()


# 1.15.0: was die Knöpfe in jeder Zeile des Verlaufs machen, mit denselben Symbolen
HISTORY_BUTTONS = (
    ("play_arrow", "abspielen"), ("compare_arrows", "A und B: zwei Songs an derselben Stelle vergleichen"),
    ("edit", "Name und Notiz"), ("star", "Favorit, bleibt immer"),
    ("thumbs_up_down", "Daumen: die App lernt, was dir gefällt"), ("movie", "Lyric-Video"),
    ("info_outline", "was steckt im Song"), ("settings_backup_restore", "Einstellungen samt Seed übernehmen"),
    ("folder_open", "wieder öffnen und weiter bearbeiten"), ("delete", "löschen"),
)


def history_legend() -> None:
    """Die Legende über dem Verlauf; der Schalter „Erklärungen“ blendet sie aus."""
    with ui.row().classes("w-full items-center gap-x-4 gap-y-1 vg-help q-my-xs").mark("history-legend"):
        for icon, text in HISTORY_BUTTONS:
            with ui.row().classes("items-center no-wrap gap-1"):
                ui.icon(icon, size="16px").classes("text-grey-5")
                ui.label(text)


def _same_voice(result) -> dict:
    """1.12.0: derselbe Song (neu gewürfelte Teile, „Richtig machen“, Seed festhalten) singt mit der Stimme, die ihn
    gesungen hat; mit „Stimme je Song abwechseln“ ist das nicht unbedingt die in den Einstellungen gewählte."""
    used = getattr(result, "settings", None)
    if used is None:
        return {}
    return {"singer": used.singer, "support_singer": used.support_singer}


def describe(s: SongSettings) -> str:
    rerolled = ", ".join(f"{_part_name(p)} {n}×" for p, n in sorted(s.variations.items()))
    blended = f" + {round(s.blend_share * 100)} % {s.blend_style}" if s.style_blend and s.blend_style else ""
    return (f"{s.style}{blended} · {s.bpm} BPM · {s.key} {labels.SCALES.get(s.scale, s.scale)} · Seed {s.seed}"
            + (f" · neu gewürfelt: {rerolled}" if rerolled else "")
            + (f" · {_edits(s)}" if _edited(s) else ""))


def _song_name(entry: history.Entry) -> str:
    return entry.label or describe(entry.settings)


def _edited(s: SongSettings) -> int:
    """Zahl der von Hand geänderten Töne (Höhe oder Länge) und neu gesungenen Phrasen."""
    return len(set(s.melody_edits) | set(s.melody_lengths)) + len(s.phrase_fixes)


def _edits(s: SongSettings) -> str:
    tones, phrases = len(set(s.melody_edits) | set(s.melody_lengths)), len(s.phrase_fixes)
    parts = ([("1 Ton geändert" if tones == 1 else f"{tones} Töne geändert")] if tones else []) + \
        ([("1 Phrase neu gesungen" if phrases == 1 else f"{phrases} Phrasen neu gesungen")] if phrases else [])
    return ", ".join(parts)


def _part_name(key: str) -> str:
    """Name zum Anzeigen: melody:Chorus → Melodie (Refrain)."""
    part, _, kind = key.partition(":")
    name = labels.PARTS.get(part, part)
    return f"{name} ({labels.SECTIONS.get(kind, kind)})" if kind else name


def _singers(settings: SongSettings) -> list:
    from vocal_synthesizer import installed_singers
    try:
        return installed_singers(settings.neutrino_dir())
    except Exception:  # noqa: BLE001
        return []

