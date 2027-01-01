# aussehen.py – Das Aussehen der App (1.15.0): Farben, Karten, Gruppen und Erklärtexte an einer Stelle
#
# Bis 1.14 stand das Aussehen verteilt in jedem Modul (bg-grey-9, text-subtitle1 …), und was ein Schalter macht,
# verriet nur ein Tooltip, den erst die Maus zeigt. Jetzt:
#   - STYLE legt Farben, Abstände und Rundungen einmal fest; die alten Klassen (bg-grey-9, bg-grey-10) bekommen die
#     neuen Farben mit, so sehen auch Werkstatt, Hör-Duell und Dialoge gleich aus.
#   - card_head, intro, group, option, slider_row und explain bauen die Bausteine; jeder hat seine Erklärung sichtbar
#     dabei (Klasse vg-help). Der Schalter „Erklärungen“ oben (settings.show_help) blendet sie alle aus oder ein.
#   - TABS sagt für jeden Tab Symbol, Namen und was man dort macht; daraus entstehen die Seitenleiste, die Einleitung
#     oben in jedem Tab und der Überblick im Hilfe-Menü.
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Callable, Optional

from nicegui import ui
from nicegui.elements.tooltip import Tooltip

# Tab → (Symbol, Name in der Seitenleiste, was man dort macht)
TABS = {
    "Einfach": ("auto_awesome", "Einfach",
                "Das Wichtigste auf einer Seite: Stil, Stimmung, Stimme, Länge, Qualität und Text. Ein Knopf macht "
                "den ganzen Song."),
    "Werkstatt": ("construction", "Werkstatt",
                  "Den Song selbst bauen: Schritt für Schritt und Part für Part, mit Fragen, Hörproben und Duellen."),
    "Song": ("music_note", "Song",
             "Die Grundlagen des Songs: Stil, Tonart, Tempo, Takt, Ablauf, Melodie, Akkorde, Vorbilder und Vorlagen."),
    "Text": ("notes", "Text",
             "Der japanische Liedtext und wie er gesungen wird: Silben, Lesungen der Kanji und Reime."),
    "Band": ("piano", "Band",
             "Wer mitspielt, wie laut, wo im Raum und in welcher Spielweise; dazu Klang und Lebendigkeit der Band."),
    "Gesang": ("mic", "Gesang",
               "Wer singt und wie: Stimme, Duett, Chor, Atmer, Effekte und wie lebendig der Gesang klingt."),
    "Mix": ("tune", "Mix",
            "Wie laut und wie druckvoll der fertige Song klingt und welche Dateien zusätzlich entstehen."),
    "Video": ("movie", "Video",
              "Wie das Lyric-Video aussieht: Szene, Bewegung, Text, Bilder aus dem Text und eine eigene Figur."),
    "Verlauf": ("history", "Verlauf",
                "Alle bisherigen Songs: anhören, vergleichen, benennen, bewerten, als Video ausgeben und wieder öffnen."),
    "Pfade": ("folder", "Pfade & App",
              "Wo NEUTRINO, Klänge und Songs liegen, welche Zusatz-Klänge und KI-Helfer an sind und wie sich die App "
              "verhält."),
}

# Ein Tipp unter der Einleitung eines Tabs
TIPS = {
    "Werkstatt": "Oben rechts wählst du, ob die Werkstatt fragt (Fragen an) oder ob du gleich alle Regler siehst.",
    "Song": "Der Zauberstab neben dem Stil setzt Tempo, Tonart, Ablauf und Lautstärken auf typische Werte.",
    "Text": "Ohne Japanischkenntnisse: der Text-Baukasten setzt einen Text aus fertigen Zeilen zusammen.",
    "Band": "Gruppen klappen per Klick auf; rechts steht, wie viele ihrer Schalter an sind.",
    "Gesang": "Die meisten Schalter wirken mit NEUTRINO; was eine andere Engine braucht, steht dabei.",
    "Mix": "Für YouTube und Spotify ist −14 LUFS richtig: lauter regeln die Seiten sowieso herunter.",
    "Video": "Mit „Video-Vorschau (10 s)“ links siehst du in wenigen Sekunden, wie es aussieht.",
    "Verlauf": "Mit A und B vergleichst du zwei Songs an derselben Stelle; der Stern schützt einen Song vor dem "
               "Aufräumen.",
    "Pfade": "Was hier noch fehlt, lädt Hilfe › Einrichten nach.",
}

STYLE = """
:root {
  --vg-bg: #0e0d16;
  --vg-bg-2: #13121e;
  --vg-surface: #191826;
  --vg-surface-2: #201f30;
  --vg-surface-3: #29283d;
  --vg-border: rgba(255, 255, 255, .07);
  --vg-border-strong: rgba(255, 255, 255, .14);
  --vg-text: #ecebf5;
  --vg-muted: #a7a5bd;
  --vg-faint: #7a7892;
  --vg-primary: #8b6cf6;
  --vg-accent: #ff4f8b;
  --vg-good: #4ade80;
  --vg-radius: 16px;
  --vg-radius-sm: 10px;
  --vg-shadow: 0 10px 30px rgba(0, 0, 0, .28);
  --vg-gradient: linear-gradient(135deg, #ff4f8b 0%, #b05cf0 55%, #7c5cf6 100%);
}
body.body--dark {
  background:
    radial-gradient(1100px 560px at 6% -12%, rgba(168, 85, 247, .16), transparent 60%),
    radial-gradient(900px 520px at 100% -8%, rgba(255, 79, 139, .11), transparent 55%),
    var(--vg-bg);
  background-attachment: fixed;
  color: var(--vg-text);
}
body, .q-field, .q-btn, .q-tab__label, .q-item {
  font-family: "Segoe UI Variable Text", "Segoe UI", Roboto, system-ui, -apple-system, "Yu Gothic UI", Meiryo,
               "Noto Sans JP", sans-serif;
}
::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-thumb { background: rgba(255, 255, 255, .12); border-radius: 10px; border: 2px solid transparent;
                            background-clip: padding-box; }
::-webkit-scrollbar-track { background: transparent; }

/* Karten: alle, auch die alten mit bg-grey-9 und bg-grey-10 (Werkstatt, Hör-Duell, Dialoge) */
.q-card { border-radius: var(--vg-radius) !important; }
.q-card--dark, .q-card.bg-grey-9 { background: var(--vg-surface) !important; border: 1px solid var(--vg-border);
                                   box-shadow: var(--vg-shadow); }
.q-dialog .q-card { background: var(--vg-surface-2) !important; border: 1px solid var(--vg-border-strong); }
/* Quasars Farbklassen (bg-grey-9 …) stehen in NiceGUI in einer eigenen !important-Ebene; gegen die gewinnt nur
   !important aus einer früher angelegten Ebene, darum „theme“. */
@layer theme {
  .bg-grey-9 { background: var(--vg-surface) !important; }
  .bg-grey-10 { background: var(--vg-surface-2) !important; }
  .q-dialog .q-card.bg-grey-9 { background: var(--vg-surface-2) !important; }
  /* Meldungen unten: dunkel wie die Karten, die Art (Info, Erfolg, Warnung, Fehler) zeigt der farbige Rand */
  .q-notification.bg-info, .q-notification.bg-positive, .q-notification.bg-warning, .q-notification.bg-negative,
  .q-notification.bg-dark, .q-notification.bg-grey-8 { background: #262438 !important; }
  .q-notification.text-dark { color: var(--vg-text) !important; }
  /* Handy: die Bereiche als waagerechte Leiste statt untereinander (Quasar setzt display:block !important) */
  @media (max-width: 760px) {
    .vg-rail .q-tabs--vertical, .vg-rail .q-tabs--vertical .q-tabs__content { display: flex !important; }
  }
}
.q-notification { border-radius: 12px !important; border: 1px solid var(--vg-border-strong);
                  border-left: 4px solid var(--vg-primary); box-shadow: 0 10px 30px rgba(0, 0, 0, .45); }
.q-notification.bg-positive { border-left-color: #34d399; }
.q-notification.bg-warning { border-left-color: #fbbf24; }
.q-notification.bg-negative { border-left-color: #f87171; }
.q-notification.bg-info .q-notification__icon { color: #a78bfa; }
.q-notification.bg-positive .q-notification__icon { color: #34d399; }
.q-notification.bg-warning .q-notification__icon { color: #fbbf24; }
.q-notification.bg-negative .q-notification__icon { color: #f87171; }
.vg-card { padding: 18px 20px !important; gap: 12px; }

/* Kopfzeile */
.vg-header { background: rgba(14, 13, 22, .78) !important; backdrop-filter: blur(14px);
             border-bottom: 1px solid var(--vg-border); min-height: 64px; }
.vg-logo { width: 36px; height: 36px; border-radius: 10px; box-shadow: 0 4px 16px rgba(255, 79, 139, .35); }
.vg-brand { font-size: 19px; font-weight: 700; letter-spacing: .2px; line-height: 1.1;
            background: var(--vg-gradient); -webkit-background-clip: text; background-clip: text; color: transparent; }
.vg-brand-sub { font-size: 11.5px; color: var(--vg-muted); line-height: 1.1; }
/* ohne color (color=None), sonst gewinnt Quasars .bg-primary aus seiner !important-Ebene */
.q-btn.vg-cta { background: var(--vg-gradient) !important; color: #fff !important;
               border-radius: 12px !important; font-weight: 600;
               box-shadow: 0 6px 22px rgba(255, 79, 139, .30); }
.q-btn.vg-cta.q-btn--disabled { box-shadow: none; }

/* Knöpfe, Felder, Umschalter */
.q-btn:not(.q-btn--round) { border-radius: var(--vg-radius-sm); }
.q-btn--outline:before { border-color: var(--vg-border-strong) !important; }
.q-btn--outline:hover:before { border-color: rgba(255, 255, 255, .32) !important; }
.q-btn--outline { background: rgba(255, 255, 255, .025); }
.q-field--outlined .q-field__control { border-radius: var(--vg-radius-sm); }
.q-field--outlined .q-field__control:before { border-color: var(--vg-border-strong); }
.q-field--dark .q-field__control, .q-field--outlined.q-field--dark .q-field__control { background: rgba(0, 0, 0, .14); }
.q-btn-toggle { border-radius: 12px; border: 1px solid var(--vg-border-strong); background: rgba(255, 255, 255, .03); }
.q-btn-toggle .q-btn { border-radius: 10px !important; padding: 4px 13px; }
.q-chip { border-radius: 8px; }
.q-menu { border-radius: 12px; border: 1px solid var(--vg-border-strong); background: var(--vg-surface-2) !important; }
.q-tooltip { font-size: 12.5px; max-width: 340px; line-height: 1.4; background: #2d2b44; border-radius: 8px;
             padding: 7px 10px; }
.q-linear-progress { border-radius: 6px; }

/* Kartenkopf: Symbol, Titel, Erklärung */
.vg-card-head { display: flex; align-items: center; gap: 12px; width: 100%; }
.vg-bubble { width: 36px; height: 36px; border-radius: 11px; display: grid; place-items: center; flex-shrink: 0;
             background: rgba(139, 108, 246, .17); color: #c9bbff; font-size: 20px; }
.vg-bubble.pink { background: rgba(255, 79, 139, .16); color: #ff9cbf; }
.vg-bubble.green { background: rgba(74, 222, 128, .14); color: #86efac; }
.vg-bubble.amber { background: rgba(251, 191, 36, .14); color: #fcd34d; }
.vg-bubble.blue { background: rgba(96, 165, 250, .15); color: #93c5fd; }
.vg-card-title { font-size: 15.5px; font-weight: 600; line-height: 1.25; }
.vg-card-about { font-size: 12.5px; color: var(--vg-muted); line-height: 1.4; }

/* Seitenleiste der Einstellungen */
.vg-settings { padding: 0 !important; flex-direction: row !important; flex-wrap: nowrap; align-items: stretch; }
.vg-rail { width: 98px; flex-shrink: 0; padding: 10px 6px; border-right: 1px solid var(--vg-border);
           background: rgba(0, 0, 0, .16); border-radius: var(--vg-radius) 0 0 var(--vg-radius); }
.vg-rail-inner { position: sticky; top: 76px; }
.vg-rail .q-tab { border-radius: 12px; min-height: 60px; padding: 6px 2px; margin: 2px 0; color: var(--vg-muted);
                  justify-content: center; }
.vg-rail .q-tab--active { background: rgba(139, 108, 246, .2); color: #fff; }
.vg-rail .q-tab--active .q-icon { color: #d7ccff; }
.vg-rail .q-tab__label { font-size: 11.5px; white-space: normal; line-height: 1.15; text-align: center; }
.vg-rail .q-tab__indicator { display: none; }
.vg-rail .q-tabs__content { flex-wrap: nowrap; }
.vg-settings-body { flex: 1 1 auto; min-width: 0; padding: 14px 18px 18px; }
.vg-settings-body > .q-tab-panels > .q-panel > .q-tab-panel { padding: 4px 2px; }

/* Einleitung oben in jedem Tab (vg-hero: dieselbe Box, die sich nicht ausblendet) */
.vg-intro, .vg-hero { display: flex; gap: 12px; align-items: flex-start; padding: 14px 16px; border-radius: 14px;
            background: linear-gradient(135deg, rgba(255, 79, 139, .09), rgba(139, 108, 246, .11));
            border: 1px solid rgba(139, 108, 246, .24); margin-bottom: 10px; width: 100%; }
.vg-intro-title { font-size: 16px; font-weight: 600; line-height: 1.25; }
.vg-intro-text { font-size: 13px; color: #cfcde2; line-height: 1.45; }
.vg-intro-tip { font-size: 12.5px; color: var(--vg-muted); line-height: 1.4; margin-top: 4px; }

/* Die drei Schritte der einfachen Ansicht */
.vg-step { border: 1px solid var(--vg-border); border-radius: 14px; background: var(--vg-surface-2); padding: 14px 16px;
           width: 100%; gap: 10px; }
.vg-step-number { width: 28px; height: 28px; border-radius: 50%; display: grid; place-items: center; flex-shrink: 0;
                  background: var(--vg-gradient); color: #fff; font-weight: 700; font-size: 14px; }
.vg-step-title { font-size: 15px; font-weight: 600; }

/* Stil als Kachel (stilkacheln.py); --tile ist die Farbe des Stils */
.vg-tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(176px, 1fr)); gap: 8px; width: 100%; }
.vg-tile { position: relative; display: flex; align-items: center; gap: 10px; padding: 10px 11px; min-height: 58px;
           border-radius: 12px; cursor: pointer; border: 1px solid var(--vg-border);
           background: linear-gradient(120deg, color-mix(in srgb, var(--tile) 13%, transparent), transparent 75%),
                       var(--vg-surface);
           transition: border-color .15s, transform .15s, box-shadow .15s; }
.vg-tile:hover { border-color: color-mix(in srgb, var(--tile) 55%, transparent); transform: translateY(-1px); }
.vg-tile:focus-visible, .vg-hit:focus-visible { outline: 2px solid var(--vg-primary); outline-offset: 2px; }
.vg-tile.on { border-color: var(--tile); box-shadow: 0 0 0 1px var(--tile), 0 8px 22px
              color-mix(in srgb, var(--tile) 24%, transparent);
              background: linear-gradient(120deg, color-mix(in srgb, var(--tile) 30%, transparent), transparent 90%),
                          var(--vg-surface); }
.vg-tile-icon { font-size: 22px; color: var(--tile); flex-shrink: 0; }
.vg-tile-text { min-width: 0; padding-right: 16px; }
.vg-tile-name { font-size: 13.5px; font-weight: 600; line-height: 1.2; }
.vg-tile-feel { font-size: 11.5px; color: var(--vg-muted); line-height: 1.25; margin-top: 2px; }
.vg-tile-bpm { position: absolute; top: 7px; right: 9px; font-size: 10.5px; color: var(--vg-faint);
               font-variant-numeric: tabular-nums; }

/* Einstellungen suchen (einstellungssuche.py) */
.vg-search { position: relative; width: 100%; margin-bottom: 8px; z-index: 6; }
.vg-hits { position: absolute; top: 46px; left: 0; right: 0; padding: 6px; border-radius: 12px;
           background: var(--vg-surface-3); border: 1px solid var(--vg-border-strong);
           box-shadow: 0 16px 40px rgba(0, 0, 0, .5); }
.vg-hit { padding: 7px 10px; border-radius: 8px; cursor: pointer; }
.vg-hit:hover { background: rgba(139, 108, 246, .2); }
.vg-hit-title { font-size: 13.5px; font-weight: 500; }
.vg-hit-place { font-size: 11.5px; color: var(--vg-muted); }
@keyframes vg-found { 0%, 60% { background: rgba(139, 108, 246, .32); box-shadow: 0 0 0 6px rgba(139, 108, 246, .32); }
                      100% { background: transparent; box-shadow: 0 0 0 6px transparent; } }
.vg-found { animation: vg-found 2.5s ease-out; border-radius: 6px; }

/* Der Songtitel bekommt die ganze Breite, die Knöpfe stehen darunter */
.vg-song-head { flex-wrap: wrap; row-gap: 10px; }
.vg-song-head > .col { flex: 1 1 calc(100% - 60px); }

/* Noch kein Song: unter dem Hinweis bleibt die Karte leer, ohne Platz für Player und Liedtext */
.vg-empty:not(.hidden) ~ * { display: none; }

/* Breites Fenster: Player und Fortschritt bleiben stehen, während man rechts durch die Einstellungen scrollt */
.vg-main > .nicegui-column > .nicegui-column:empty { display: none; }
@media (min-width: 1100px) {
  .vg-left { position: sticky; top: 80px; max-height: calc(100vh - 92px); overflow-y: auto; overflow-x: hidden;
             flex-wrap: nowrap; }
  .vg-left > * { flex-shrink: 0; }
}

/* Gruppen zum Auf- und Zuklappen */
.vg-group { border: 1px solid var(--vg-border); border-radius: 14px; background: var(--vg-surface-2);
            margin: 8px 0; overflow: hidden; width: 100%; }
.vg-group.q-expansion-item--expanded { border-color: rgba(139, 108, 246, .38); }
.vg-group > .q-expansion-item__container > .q-item { padding: 10px 12px; min-height: 58px; }
.vg-group > .q-expansion-item__container > .q-expansion-item__content { padding: 2px 16px 14px; }
.vg-group-title { font-size: 14.5px; font-weight: 600; line-height: 1.25; }
.vg-group-about { font-size: 12.5px; color: var(--vg-muted); line-height: 1.35; }
.vg-count { font-size: 11.5px; color: var(--vg-muted); background: rgba(255, 255, 255, .06); border-radius: 999px;
            padding: 2px 9px; white-space: nowrap; }
.vg-count.on { color: #d7ccff; background: rgba(139, 108, 246, .2); }

/* Ein Schalter mit seiner Erklärung darunter */
.vg-option { padding: 8px 0 9px; border-bottom: 1px solid var(--vg-border); }
.vg-option:last-child { border-bottom: none; }
.vg-option .q-toggle__label { font-weight: 500; }
.vg-help { font-size: 12.5px; color: var(--vg-muted); line-height: 1.42; }
.vg-option > .vg-help { padding-left: 44px; }
.vg-option > .vg-help.vg-row-help { padding-left: 2px; margin-top: -4px; }
.vg-label { font-size: 13.5px; font-weight: 500; }
.vg-eyebrow { font-size: 11.5px; font-weight: 600; text-transform: uppercase; letter-spacing: .08em;
              color: var(--vg-faint); margin-top: 10px; }
body.vg-no-help .vg-help, body.vg-no-help .vg-intro { display: none !important; }
body:not(.vg-no-help) .vg-tip-dup { display: none !important; }

/* Status und Hinweise */
.vg-status { font-size: 12.5px; color: var(--vg-muted); }
.vg-empty { display: flex; align-items: center; gap: 10px; color: var(--vg-muted); font-size: 13px; padding: 6px 0; }

/* Verlauf: jede Zeile eine kleine Karte */
.vg-history-row { padding: 6px 8px; border-radius: 12px; border: 1px solid transparent; }
.vg-history-row:hover { background: rgba(255, 255, 255, .035); border-color: var(--vg-border); }

/* Schmale Fenster und Handys: die Seitenleiste liegt oben und lässt sich wischen */
@media (max-width: 760px) {
  .vg-settings { flex-direction: column !important; }
  .vg-rail { width: 100%; border-right: none; border-bottom: 1px solid var(--vg-border);
             border-radius: var(--vg-radius) var(--vg-radius) 0 0; padding: 6px; }
  .vg-rail-inner { position: static; }
  .vg-rail .q-tabs--vertical .q-tabs__content { flex-direction: row !important; overflow-x: auto; }
  .vg-rail .q-tab { flex: 0 0 auto; }
  .vg-rail .q-tab { min-width: 74px; min-height: 52px; }
  .vg-settings-body { padding: 10px 10px 14px; }
  .vg-option > .vg-help { padding-left: 0; }
  .vg-brand-sub { display: none; }
  .vg-wrap-phone { flex-wrap: wrap !important; }
  .vg-wrap-phone > .col { flex: 1 1 200px; }
  .vg-wrap-phone > .q-btn { width: 100%; }
  .vg-tiles { grid-template-columns: 1fr 1fr; }
  .vg-tile { padding: 8px; gap: 8px; }
  .vg-tile-bpm { display: none; }
  .vg-tile-text { padding-right: 0; }
  .vg-card-head, .vg-step > .nicegui-row { flex-wrap: wrap !important; }
  .vg-card-head > .nicegui-column { flex: 1 1 70%; }
  .vg-step .vg-cta { flex: 1 1 100%; }
}
"""

_groups: dict = {}          # Client-ID → [Group]: ihre Zähler „3 von 7 an“ frischt recount() auf
_entries: dict = {}         # Client-ID → [Entry]: das Verzeichnis für die Suche (einstellungssuche.py)
_tab: dict = {}             # Client-ID → der Tab, der gerade gebaut wird (intro() setzt ihn)
_stack: list = []           # die Gruppe, die gerade gebaut wird (option() meldet sich bei ihr)


def setup() -> None:
    """Farben, Schrift und Standard-Aussehen der Felder; einmal pro Seite."""
    ui.add_css(STYLE)
    for kind in (ui.input, ui.select, ui.number):
        kind.default_props("outlined dense")
    ui.textarea.default_props("outlined")


@dataclass
class Entry:
    """Ein Eintrag der Suche: Schalter, Regler oder Gruppe mit Erklärung und Ort."""
    title: str
    about: str
    tab: str
    group: Optional["Group"]
    group_title: str
    element: object


def _register(title: str, about: str, element, group: Optional["Group"] = None) -> None:
    try:
        client = ui.context.client.id
    except RuntimeError:
        return
    tab = _tab.get(client)
    if tab in (None, "Einfach", "Werkstatt") or not title:
        return                      # Dialoge und die Werkstatt, die sich immer neu baut: dorthin springt die Suche nicht
    group = group or (_stack[-1] if _stack else None)
    own = group is not None and group.expansion is element
    _entries.setdefault(client, []).append(Entry(title, about, tab, group, "" if own or group is None else group.title,
                                                 element))


def entries(client_id) -> list:
    return list(_entries.get(client_id, []))


def end_of_tabs() -> None:
    """Die Tabs stehen: was jetzt noch gebaut wird (Dialoge), gehört nicht in die Suche."""
    _tab.pop(ui.context.client.id, None)


def tip(element, text: str, duplicate: bool = False, delay: int = 0):
    """Tooltip; duplicate: er sagt dasselbe wie die sichtbare Erklärung und erscheint nur, wenn die Erklärungen aus
    sind. delay: erst nach so vielen Millisekunden (für Knöpfe, über die die Maus oft nur wandert)."""
    if not text:
        return element
    tooltip = Tooltip(text)
    tooltip.props["target"] = f"#{element.html_id}"
    if duplicate:
        tooltip.classes("vg-tip-dup")
    if delay:
        tooltip.props["delay"] = delay
    return element


def bubble(icon: str, color: str = "") -> None:
    with ui.element("div").classes(f"vg-bubble {color}".strip()):
        ui.icon(icon)


def card_head(icon: str, title: str, about: str = "", color: str = "", marker: Optional[str] = None):
    """Kopf einer Karte: Symbol, Titel und darunter in einem Satz, wozu sie da ist. Rückgabe: die Zeile, damit rechts
    noch Knöpfe hineinpassen (with row: …)."""
    with ui.row().classes("vg-card-head no-wrap") as row:
        bubble(icon, color)
        with ui.column().classes("gap-0 col min-w-0"):
            title_label = ui.label(title).classes("vg-card-title")
            if marker:
                title_label.mark(marker)
            if about:
                ui.label(about).classes("vg-card-about vg-help")
    return row


def intro(tab: str, extra: str = "") -> None:
    """Die Einleitung oben in einem Tab: was man hier macht (aus TABS), dazu ein Tipp."""
    icon, name, about = TABS[tab]
    _tab[ui.context.client.id] = tab
    extra = extra or TIPS.get(tab, "")
    with ui.element("div").classes("vg-intro").mark(f"intro-{tab}"):
        bubble(icon, "pink")
        with ui.column().classes("gap-0 col"):
            ui.label(name).classes("vg-intro-title")
            ui.label(about).classes("vg-intro-text")
            if extra:
                ui.label(extra).classes("vg-intro-tip")


def explain(text: str):
    """Eine Erklärung in kleiner Schrift, die der Schalter „Erklärungen“ ausblendet."""
    return ui.label(text).classes("vg-help w-full")


def eyebrow(text: str):
    return ui.label(text).classes("vg-eyebrow")


class Group:
    """Eine Gruppe zum Aufklappen: Symbol, Titel, ein Satz, wozu sie da ist, und rechts wie viele ihrer Schalter an
    sind. with Group(...): baut den Inhalt."""

    def __init__(self, title: str, icon: str, about: str = "", opened: bool = False, marker: Optional[str] = None,
                 color: str = "") -> None:
        self.title = title
        self.items: list = []            # (Objekt, Feld) der Schalter in der Gruppe
        self.expansion = ui.expansion(value=opened).classes("vg-group").props("expand-separator")
        if marker:
            self.expansion.mark(marker)
        with self.expansion.add_slot("header"):
            with ui.row().classes("w-full items-center no-wrap gap-3"):
                bubble(icon, color)
                with ui.column().classes("gap-0 col min-w-0"):
                    ui.label(title).classes("vg-group-title")
                    if about:
                        ui.label(about).classes("vg-group-about")
                self.badge = ui.label("").classes("vg-count")
                self.badge.set_visibility(False)
        _register(title, about, self.expansion, self)
        try:
            client = ui.context.client
            _groups.setdefault(client.id, []).append(self)
        except RuntimeError:
            pass

    def __enter__(self) -> "Group":
        self.expansion.default_slot.__enter__()
        _stack.append(self)
        return self

    def __exit__(self, *args) -> None:
        _stack.remove(self)
        self.expansion.default_slot.__exit__(*args)
        self.count()

    def count(self) -> None:
        if not self.items:
            return
        on = sum(bool(getattr(target, attr, False)) for target, attr in self.items)
        text = f"{on} von {len(self.items)} an"
        if self.badge.text != text:
            self.badge.set_text(text)
            self.badge.classes(add="on" if on else "", remove="" if on else "on")
        if not self.badge.visible:
            self.badge.set_visibility(True)


@contextmanager
def group(title: str, icon: str, about: str = "", opened: bool = False, marker: Optional[str] = None,
          color: str = ""):
    with Group(title, icon, about, opened, marker, color) as g:
        yield g


def recount() -> None:
    """Die Zähler aller Gruppen dieser Seite auf den Stand der Einstellungen bringen (im Takt der Seite)."""
    try:
        client = ui.context.client
    except RuntimeError:
        return
    for g in _groups.get(client.id, []):
        g.count()


def forget(client_id) -> None:
    _groups.pop(client_id, None)
    _entries.pop(client_id, None)
    _tab.pop(client_id, None)


def counted(target, attr: str) -> None:
    """Ein Schalter, der nicht über option() entsteht, zählt trotzdem in seiner Gruppe mit."""
    if _stack:
        _stack[-1].items.append((target, attr))


def option(target, attr: str, text: str, about: str = "", marker: Optional[str] = None,
           on_change: Optional[Callable] = None, dense: bool = True, value=None):
    """Ein Schalter mit seiner Erklärung darunter (sichtbar, solange die Erklärungen an sind; sonst als Tooltip).
    Die Hülle heißt option-<Feld>, der Schalter selbst switch-<Feld> (oder marker), wie bis 1.14."""
    with ui.column().classes("vg-option w-full gap-0").mark(f"option-{attr}") as box:
        switch = ui.switch(text)
        if value is None:
            switch.bind_value(target, attr)
        else:
            switch.value = value
        if dense:
            switch.props("dense")
        switch.mark(marker or f"switch-{attr}")
        if on_change is not None:
            switch.on_value_change(on_change)
        if about:
            tip(switch, about, duplicate=True)
            ui.label(about).classes("vg-help")
    _register(text, about, box)
    if _stack and value is None and isinstance(getattr(target, attr, None), bool):
        _stack[-1].items.append((target, attr))
    return switch


def slider_row(target, attr: str, text: str, lo: float, hi: float, step: float, about: str = "",
               marker: Optional[str] = None, label_width: str = "w-36", props: str = "label", row_marker=None):
    """Ein Regler mit Namen links und Erklärung darunter."""
    with ui.column().classes("vg-option w-full gap-0") as box:
        if row_marker:
            box.mark(row_marker)
        with ui.row().classes("w-full items-center no-wrap gap-4"):
            name = ui.label(text).classes(f"{label_width} vg-label")
            slider = ui.slider(min=lo, max=hi, step=step).bind_value(target, attr).props(props).classes("col")
            if marker:
                slider.mark(marker)
        if about:
            tip(name, about, duplicate=True)
            tip(slider, about, duplicate=True)
            ui.label(about).classes("vg-help vg-row-help")
    _register(text, about, box)
    return slider


def whole_number(target, attr: str, label: str, lo: int, hi: int):
    """1.16.0 (Nr. 9): ein Zahlenfeld, das die Einstellung erst ändert, wenn die Zahl passt. Bis 1.15 schickte das
    Feld „Tempo (BPM)“ beim Tippen von „80“ zuerst die „8“, und die Einstellung lehnte sie ab (Fehler im Protokoll).
    Jetzt bleibt eine halb getippte Zahl nur im Feld. Verlässt man es, gilt die nächste erlaubte Zahl (ui.number
    begrenzt auf lo bis hi); ein leeres Feld zeigt wieder den gültigen Wert."""
    def accepted(value):
        try:
            number = int(round(float(value)))
        except (TypeError, ValueError):
            return getattr(target, attr)
        return number if lo <= number <= hi else getattr(target, attr)

    field = ui.number(label, min=lo, max=hi, step=1, precision=0).bind_value(target, attr, forward=accepted)

    def settle() -> None:
        if accepted(field.value) != field.value:
            field.set_value(getattr(target, attr))
    field.on("blur", settle)
    return field
