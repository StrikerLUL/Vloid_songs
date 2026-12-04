# werkstatt.py – Die Song-Werkstatt (1.13.0): den Song Schritt für Schritt und Part für Part selbst bauen
#
# Die Werkstatt ist ein geführter Weg durch das, was die App schon kann, nur Part für Part statt auf einen Schlag:
# Idee, Stil, Aufbau, dann jeder Part (Strophe, Refrain …) mit Energie, Akkorden, Melodie, Instrumenten und Text,
# danach Gesang, Mix und der fertige Song. Sie arbeitet direkt auf den Einstellungen (SongSettings): was hier entsteht,
# steht auch in den Tabs der Profi-Ansicht, und „Song erzeugen“ macht genau diesen Song.
#
# Neu dazu kommt:
#  - Skizze in Sekunden (skizze): ein Part oder der ganze Song mit dem SoundFont, die Gesangsmelodie als Synth, ohne
#    Gesang und Mix. compose() dauert etwa eine Sekunde, das Rendern eines Refrains etwa eine halbe.
#  - Varianten je Part (varianten): drei neue Fassungen eines Teils (Melodie, Schlagzeug, Bass …) nur in dieser
#    Sektionsart, als Skizze neben der jetzigen; „nehmen“ übernimmt ihren Zähler (settings.variations).
#  - Besetzung je Part (settings.part_instruments, orchestrator._keep_chosen): wer in diesem Vorkommen spielt.
#  - Sperren (reroll_unlocked): gesperrte Parts bleiben, wenn der Rest neu gewürfelt wird.
#  - Text je Part (part_text, with_part_text): der Text eines Vorkommens als eigener Block wie [Verse 2].
#  - Umbauen ohne Verluste (rearranged): verschieben, löschen, verdoppeln; Text, Energie und Besetzung gehen mit.
#  - Rückgängig (Rueckgaengig), Baupläne speichern und laden, Parts aus einem anderen Bauplan holen (take_part).
import json
import logging
import os
import re
from dataclasses import dataclass, field
from typing import Callable, Optional

from pydantic import BaseModel, ConfigDict, Field

import config
import spannung
from lyrics import _HEADER, OCCURRENCE, kind_of, normalize_section
from settings import INSTRUMENTS, REROLLABLE, SongSettings

log = logging.getLogger(__name__)

ProgressFn = Callable[[float, str], None]

# Die Schritte des Assistenten: (Schlüssel, Name)
STEPS = (("idee", "Idee"), ("stil", "Stil und Klang"), ("aufbau", "Aufbau"), ("parts", "Part für Part"),
         ("gesang", "Gesang"), ("mix", "Mix"), ("fertig", "Fertig"))
STEP_KEYS = tuple(key for key, _ in STEPS)

# Überschriften, die die Werkstatt für neue Textblöcke schreibt (lyrics.normalize_section liest sie wieder)
HEADERS = {"Verse": "Verse", "PreChorus": "Pre-Chorus", "Chorus": "Chorus", "Bridge": "Bridge", "Rap": "Rap",
           "Spoken": "Sprechen"}
CHORD_KINDS = ("Verse", "PreChorus", "Chorus", "Bridge")
FOLDER_NAME = "Werkstatt"           # im Datenordner: Baupläne; im Ausgabeordner: Skizzen
CURRENT_FILE = "Werkstatt.json"     # im Datenordner: wo die Werkstatt zuletzt stand
DRAFT_VERSION = 1
UNDO_STEPS = 30

# Felder, die nicht in einen Bauplan und nicht ins Rückgängig gehören: Pfade dieses Rechners und Bedienung der App
NOT_IN_DRAFT = ("neutrino_pfad", "soundfont_pfad", "output_ordner", "vst_path", "cabinet_ir", "motif_folder",
                "reference_folder", "voicevox_url", "reuse_steps", "log_file", "update_check", "setup_wizard",
                "done_notice", "show_karaoke", "lyric_hints", "shortcuts", "simple_view", "tidy_switches",
                "remote_lan", "video_links", "local_cache", "history_keep", "keep_projects", "werkstatt_profi",
                "werkstatt_fragen", "quality", "draft", "show_help")

# Vorlagen für den Aufbau, zusätzlich zu Kurz, Standard und Lang (gui.labels.STRUCTURES)
STRUCTURES = {
    "Kurz": ["Intro", "Verse", "PreChorus", "Chorus", "Outro"],
    "Standard": ["Intro", "Verse", "PreChorus", "Chorus", "Verse", "PreChorus", "Chorus", "Bridge", "Chorus", "Outro"],
    "Refrain zuerst": ["Chorus", "Verse", "PreChorus", "Chorus", "Verse", "PreChorus", "Chorus", "Bridge", "Chorus",
                       "Outro"],
    "Mit Solo": ["Intro", "Verse", "PreChorus", "Chorus", "Verse", "PreChorus", "Chorus", "Solo", "Bridge", "Chorus",
                 "Outro"],
    "Mit Rap": ["Intro", "Verse", "PreChorus", "Chorus", "Rap", "PreChorus", "Chorus", "Bridge", "Chorus", "Outro"],
    "Mit Drop": ["Intro", "Verse", "PreChorus", "Chorus", "Drop", "Verse", "PreChorus", "Chorus", "Drop", "Outro"],
    "Lang": ["Intro", "Build-up", "Verse", "PreChorus", "Chorus", "Verse", "PreChorus", "Chorus", "Bridge", "Drop",
             "Chorus", "Chorus", "Outro"],
}
# Was die einfache Werkstatt zum Anhängen anbietet; die Profi-Werkstatt bietet alle Sektionsarten
SIMPLE_KINDS = ("Intro", "Verse", "PreChorus", "Chorus", "Bridge", "Solo", "Outro")
# Ein Satz je Stil für die Auswahl im Schritt „Stil und Klang“
STYLE_BLURBS = {
    "J-Pop Energy": "schnell und hell, volle Band mit Synths: der klassische Vocaloid-Pop",
    "Dark Vocaloid": "düster, Moll, harte Synths und Gitarren",
    "Kawaii Chiptune": "verspielt und sehr hell, Klänge wie aus alten Spielkonsolen",
    "Rock": "Gitarren und Schlagzeug, kräftig und direkt",
    "Ballade": "langsam, Klavier und Streicher, viel Raum für die Stimme",
    "City Pop": "Groove der 80er, Septakkorde, glänzender Bass",
    "Future Bass": "breite Synth-Akkorde, Drops und wummernder Bass",
    "Drum and Bass": "sehr schnelles Schlagzeug und rollender Bass",
    "Lo-Fi": "entspannt, warm und leise knisternd",
    "Idol-Pop": "fröhlich zum Mitklatschen, eingängiger Refrain",
    "Wafuu-Rock": "Rock mit japanischer Färbung",
    "Electro-Swing": "Swing-Rhythmus, Bläser und elektronischer Beat",
    "Hyperpop": "überdreht, verzerrt, sehr hell und schnell",
}
# Spielen Akkorde (Begleitung); daraus nimmt die Besetzung „schlank“ das erste, das im Part spielt
HARMONY = ("piano", "guitar", "synth", "strings")
# Besetzungen der einfachen Werkstatt (besetzung)
LINEUPS = {"stil": "wie der Stil", "voll": "volle Band", "schlank": "schlank", "ohne_drums": "ohne Schlagzeug",
           "begleitung": "nur Begleitung", "a_cappella": "nur Gesang"}
SKETCH_TAIL = 1.0          # so lange klingt eine Skizze nach dem Part aus (Sekunden)
SKETCH_LEAD_LUFS = -17.0   # die Gesangsmelodie als Synth, so laut wie sonst der Gesang
EDGE = 0.25                # Schläge: so knapp vor dem Ende eines Parts zählt ein Ton schon zum nächsten


# ── Parts: die Sektionen des Ablaufs mit ihrem Vorkommen ──────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Part:
    index: int              # Stelle in settings.active_sections
    kind: str
    occurrence: int         # 1 = erste Strophe, 2 = zweite …

    @property
    def key(self) -> str:
        """„Chorus#2“ wie in settings.tension und settings.part_instruments."""
        return spannung.key(self.kind, self.occurrence)

    @property
    def sung(self) -> bool:
        return bool(config.SECTION_CONFIG.get(self.kind, {}).get("has_vocals", True))


def parts(settings) -> list:
    """Die Parts des Ablaufs in der Reihenfolge des Songs."""
    seen, out = {}, []
    for index, kind in enumerate(settings.active_sections):
        seen[kind] = seen.get(kind, 0) + 1
        out.append(Part(index, kind, seen[kind]))
    return out


def part_name(kind: str, occurrence: int = 1, total: int = 1) -> str:
    """„Refrain 2“; der einzige seiner Art ohne Nummer („Bridge“)."""
    from gui.labels import SECTIONS
    name = SECTIONS.get(kind, kind)
    return f"{name} {occurrence}" if total > 1 or occurrence > 1 else name


def names(settings) -> dict:
    """{Schlüssel: Name} aller Parts, z. B. {„Verse#1“: „Strophe 1“, „Bridge#1“: „Bridge“}."""
    counts = {kind: settings.active_sections.count(kind) for kind in settings.active_sections}
    return {p.key: part_name(p.kind, p.occurrence, counts[p.kind]) for p in parts(settings)}


def split_key(key: str) -> tuple:
    kind, _, number = key.partition("#")
    return kind, int(number or 1)


def bars_of(settings, kind: str) -> int:
    """Takte der Sektionsart, wie im Tab Ablauf eingestellt (lange Texte machen sie beim Komponieren länger)."""
    return settings.section_bars.get(kind, config.SECTION_CONFIG.get(kind, {}).get("bars", 4))


def seconds_of(settings, kind: str) -> float:
    """Ungefähr so lange dauert ein Part dieser Art (wie song_plan.build_plan: langsame Songs halbieren lange
    Sektionen, 6/8 zählt punktierte Viertel)."""
    from song_plan import SLOW_BPM
    bars = bars_of(settings, kind)
    if settings.meter == "6/8":
        return bars * 2 * 60.0 / settings.bpm
    beats = 3 if settings.meter == "3/4" else 4
    if settings.bpm < SLOW_BPM and bars >= 8:
        bars //= 2
    return bars * beats * 60.0 / settings.bpm


def duration(settings) -> float:
    """Ungefähre Länge des Songs in Sekunden (ohne das Zwischenspiel, das die App selbst einfügt)."""
    return sum(seconds_of(settings, kind) for kind in settings.active_sections)


def clock(seconds: float) -> str:
    seconds = max(0, int(round(seconds)))
    return f"{seconds // 60}:{seconds % 60:02d}"


# ── Text je Part ───────────────────────────────────────────────────────────────────────────────────────────────────
@dataclass
class Block:
    """Ein Abschnitt des Liedtexts: die Überschrift (leer für den Text davor) und die Zeilen darunter, wie getippt."""
    header: str
    lines: list = field(default_factory=list)

    @property
    def key(self) -> str:
        """„Verse#2“; leer für den Text vor der ersten Überschrift."""
        found = _HEADER.match(self.header.strip()) if self.header else None
        if not found:
            return ""
        name = normalize_section(found.group(1))
        kind, _, number = name.partition(OCCURRENCE)
        return spannung.key(kind, int(number or 1))

    @property
    def text(self) -> str:
        return "\n".join(_trim(self.lines))


def _trim(lines: list) -> list:
    lines = [line.rstrip() for line in lines]
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def split_blocks(text: str) -> list:
    """Der Liedtext in Blöcken; der erste hat keine Überschrift (Text davor, z. B. „Titel: …“)."""
    blocks = [Block("")]
    for raw in (text or "").splitlines():
        if _HEADER.match(raw.strip()):
            blocks.append(Block(raw.strip()))
        else:
            blocks[-1].lines.append(raw)
    return blocks


def join_blocks(blocks: list) -> str:
    out = []
    head = _trim(blocks[0].lines) if blocks else []
    if head:
        out += head + [""]
    for block in blocks[1:]:
        out.append(block.header)
        out += _trim(block.lines)
        out.append("")
    return "\n".join(out).rstrip("\n") + ("\n" if out else "")


def part_text(lyrics: str, kind: str, occurrence: int = 1) -> tuple:
    """(Text, eigen): der Text, den dieses Vorkommen singt. eigen=False: ein späteres Vorkommen ohne eigenen Block
    singt den Text des ersten. Mehrere Blöcke mit derselben Überschrift zählen zusammen (wie lyrics.sung_lines)."""
    blocks = split_blocks(lyrics)
    own = [b.text for b in blocks[1:] if b.key == spannung.key(kind, occurrence) and b.text]
    if own:
        return "\n".join(own), True
    if occurrence > 1:
        first = [b.text for b in blocks[1:] if b.key == spannung.key(kind, 1) and b.text]
        return "\n".join(first), False
    return "", False


def with_part_text(lyrics: str, kind: str, occurrence: int, text: str, order: Optional[list] = None) -> str:
    """Der Liedtext mit text als Text dieses Vorkommens. Leer nimmt den eigenen Block heraus: ein späteres Vorkommen
    singt dann wieder den Text des ersten. order: der Ablauf, damit ein neuer Block an seiner Stelle im Song steht."""
    key = spannung.key(kind, occurrence)
    blocks = split_blocks(lyrics)
    body = [line.rstrip() for line in (text or "").strip("\n").splitlines()]
    mine = [i for i, b in enumerate(blocks) if i and b.key == key]
    if not "".join(body).strip():
        blocks = [b for i, b in enumerate(blocks) if i not in mine]
        return join_blocks(blocks)
    if mine:
        blocks[mine[0]].lines = body
        blocks = [b for i, b in enumerate(blocks) if i not in mine[1:]]
        return join_blocks(blocks)
    header = f"[{HEADERS.get(kind, kind)}{f' {occurrence}' if occurrence > 1 else ''}]"
    new = Block(header, body)
    where = _position(key, order or [])
    at = next((i for i, b in enumerate(blocks) if i and _position(b.key, order or []) > where), len(blocks))
    blocks.insert(at, new)
    return join_blocks(blocks)


def _position(key: str, order: list) -> float:
    """Wo das Vorkommen key im Ablauf steht; nicht darin: ganz hinten."""
    if not key:
        return -1.0
    kind, number = split_key(key)
    seen = 0
    for i, name in enumerate(order):
        if name == kind:
            seen += 1
            if seen == number:
                return float(i)
    return float("inf")


TITLE_PREFIX = "Titel: "


def title_of(lyrics: str) -> str:
    """Der Name aus der Zeile „Titel: …“ vor der ersten Überschrift (wie lyric_helper.title_suggestion sie liest)."""
    from lyric_helper import _TITLE_LINE
    for line in split_blocks(lyrics)[0].lines:
        found = _TITLE_LINE.match(line)
        if found:
            return found.group(1).strip()
    return ""


def with_title(lyrics: str, title: str) -> str:
    """Der Liedtext mit der Zeile „Titel: …“ vor der ersten Überschrift; leer nimmt sie heraus. Video, YouTube und die
    Frage nach dem Namen schlagen ihn dann vor (lyric_helper.title_suggestion)."""
    from lyric_helper import _TITLE_LINE
    blocks = split_blocks(lyrics)
    head = [line for line in blocks[0].lines if not _TITLE_LINE.match(line)]
    title = (title or "").strip()
    blocks[0].lines = ([TITLE_PREFIX + title] if title else []) + _trim(head)
    return join_blocks(blocks)


def part_text_built(settings, theme: str, mood: str, hook: str, part: "Part") -> tuple:
    """Ein Text für diesen einen Part aus dem Text-Baukasten, mit Übersetzung fürs Video.
    Rückgabe: ({Feld: Wert}, das Titelwort, das der Baukasten genommen hat). ValueError, wenn es keine Zeilen gibt."""
    import textbaukasten
    word = textbaukasten.title_word(hook) if hook else None
    base = settings.with_updates(numbered_lyrics=True) if part.occurrence > 1 else settings
    try:
        song = textbaukasten.build(base, theme, mood, word)
    except (KeyError, ValueError) as e:
        raise ValueError(f"Text nicht gebaut: {e}") from e
    found = next((t for t in song.parts if t.kind == part.kind and (t.number == part.occurrence
                                                                     or t.kind == "Chorus")), None)
    if found is None:
        raise ValueError("Für diesen Part hat der Baukasten keine Zeilen.")
    text = "\n".join(f"{line.text}\n> {line.german}" for line in found.lines if line is not None)
    updates = {"lyrics": with_part_text(settings.lyrics, part.kind, part.occurrence, text,
                                        list(settings.active_sections))}
    if part.occurrence > 1:
        updates["numbered_lyrics"] = True
    return updates, song.hook.text


def text_check(settings, kind: str, text: str) -> list:
    """lyric_helper.Line je gesungener Zeile dieses Parts: Silben, Platz und ob sie passt."""
    from lyric_helper import check
    found = check(settings, f"[{HEADERS.get(kind, kind)}]\n{text}")
    return [line for sec in found if sec.kind == kind for line in sec.lines]


# ── Umbauen: verschieben, löschen, einfügen, verdoppeln ────────────────────────────────────────────────────────────
def rearranged(settings, order: list, notes: Optional[dict] = None) -> tuple:
    """
    Ein neuer Ablauf aus dem alten. order: je neuer Stelle der Index eines alten Parts (verschieben, verdoppeln) oder
    der Name einer neuen Sektionsart. Energie, Besetzung, Text und Notizen bleiben bei ihrem Part, auch wenn er jetzt
    die zweite statt der ersten Strophe ist. Rückgabe: ({Feld: Wert} für with_updates, neue Notizen).
    """
    old = parts(settings)
    old_points = {p.key: p for p in spannung.points(settings)}
    kinds = [old[x].kind if isinstance(x, int) else x for x in order]
    if not kinds:
        raise ValueError("Der Song braucht mindestens einen Part.")
    texts = {p.key: part_text(settings.lyrics, p.kind, p.occurrence)[0] for p in old if p.sung}
    tension, instruments, new_notes = {}, {}, {}
    seen, new_texts = {}, {}
    for x, kind in zip(order, kinds):
        seen[kind] = seen.get(kind, 0) + 1
        key = spannung.key(kind, seen[kind])
        if not isinstance(x, int):
            continue
        source = old[x]
        point = old_points.get(source.key)
        if point is not None and point.drawn:
            tension[key] = point.value
        if source.key in settings.part_instruments:
            instruments[key] = list(settings.part_instruments[source.key])
        if notes and notes.get(source.key):
            new_notes[key] = notes[source.key]
        if source.key in texts:
            new_texts[key] = texts[source.key]
    lyrics = settings.lyrics
    for key in {p.key for p in old if p.sung}:
        kind, number = split_key(key)
        lyrics = with_part_text(lyrics, kind, number, "")        # erst alle Blöcke der Parts heraus …
    for key, text in new_texts.items():                           # … dann jeder an seine neue Stelle
        kind, number = split_key(key)
        first = new_texts.get(spannung.key(kind, 1), "")
        if number == 1 or text != first:
            lyrics = with_part_text(lyrics, kind, number, text, kinds)
    # gezeichnete Punkte bleiben nur, wo sie vom neuen Normalwert abweichen (wie spannung.draw)
    normal = dict(spannung.normals(kinds, settings.mood))
    tension = {k: v for k, v in tension.items() if k in normal and abs(v - normal[k]) > 0.01}
    return {"active_sections": kinds, "tension": tension, "part_instruments": instruments, "lyrics": lyrics}, new_notes


def carried(settings, order: list, data: dict) -> dict:
    """data je Part („Verse#2“: …) für den neuen Ablauf aus rearranged: jeder Wert bleibt bei seinem Part (wie die
    Notizen). Was neu dazukommt, hat nichts; ein verdoppelter Part bekommt dasselbe."""
    old = parts(settings)
    seen, out = {}, {}
    for x in order:
        kind = old[x].kind if isinstance(x, int) else x
        seen[kind] = seen.get(kind, 0) + 1
        if isinstance(x, int) and old[x].key in data:
            out[spannung.key(kind, seen[kind])] = data[old[x].key]
    return out


def from_template(settings, kinds: list) -> list:
    """order für rearranged: eine Vorlage des Aufbaus; was es schon gibt (zweite Strophe …), behält seinen Text."""
    old = {p.key: p.index for p in parts(settings)}
    seen, order = {}, []
    for kind in kinds:
        seen[kind] = seen.get(kind, 0) + 1
        order.append(old.get(spannung.key(kind, seen[kind]), kind))
    return order


def insert_at(settings) -> int:
    """Wohin ein neuer Part kommt: ans Ende, aber vor ein Outro am Schluss."""
    sections = settings.active_sections
    return len(sections) - 1 if len(sections) > 1 and sections[-1] == "Outro" else len(sections)


def moved(settings, index: int, step: int) -> list:
    """order für rearranged: der Part an index eine Stelle früher (step=-1) oder später (+1)."""
    order = list(range(len(settings.active_sections)))
    target = index + step
    if 0 <= target < len(order):
        order[index], order[target] = order[target], order[index]
    return order


def removed(settings, index: int) -> list:
    return [i for i in range(len(settings.active_sections)) if i != index]


def doubled(settings, index: int) -> list:
    """Der Part noch einmal direkt dahinter, mit Text, Energie und Besetzung."""
    order = list(range(len(settings.active_sections)))
    return order[:index + 1] + [index] + order[index + 1:]


def inserted(settings, kind: str, at: Optional[int] = None) -> list:
    order: list = list(range(len(settings.active_sections)))
    order.insert(len(order) if at is None else max(0, min(at, len(order))), kind)
    return order


# ── Akkorde ────────────────────────────────────────────────────────────────────────────────────────────────────────
def chord_bank(kind: str) -> str:
    """Von welcher Sektionsart dieser Part seine Akkorde nimmt (Intro und Outro vom Refrain …)."""
    from song_plan import SHARED_PROGRESSION
    return SHARED_PROGRESSION.get(kind, kind)


def chord_names(progression: str, key: str, mode: str) -> str:
    """„IV | V | iii | vi“ in C-Dur → „F | G | Em | Am“; Akkordnamen bleiben, wie sie sind."""
    from song_plan import custom_chord
    from theory import flat_key, is_minor, key_pc, spelled
    tonic = key_pc(key)
    flats = flat_key(tonic, is_minor(mode))
    out = []
    for bar in progression.split("|"):
        names_ = []
        for token in bar.split():
            try:
                names_.append(spelled(custom_chord(token, tonic, tonic).name, flats))
            except ValueError:
                names_.append(token)
        out.append(" ".join(names_))
    return " | ".join(out)


def chord_choices(settings, kind: str) -> list:
    """[(Stufen, Namen in der Tonart)]: die Akkordfolgen, aus denen der Stil für diesen Part würfelt."""
    import style_dna
    from styles import progressions_for
    from theory import is_minor
    bank = chord_bank(kind)
    mode_class = "minor" if is_minor(settings.scale) else "major"
    split = settings.jpop_idol_split
    found = (settings.style_chords and style_dna.progressions(settings.style, mode_class, bank, split)) or \
        progressions_for(settings.style, mode_class, bank)
    return [(p, chord_names(p, settings.key, settings.scale)) for p in dict.fromkeys(found)]


# ── Besetzung je Part ──────────────────────────────────────────────────────────────────────────────────────────────
def lineup(name: str, playing: list, used: list, sung: bool = True) -> Optional[list]:
    """Die Instrumente einer Besetzung der einfachen Werkstatt (LINEUPS); None = wie der Stil.
    playing: wer jetzt im Part spielt, used: wer irgendwo im Song spielt."""
    if name == "stil":
        return None
    pool = list(playing) or list(used)
    harmony = next((i for i in HARMONY if i in pool), next((i for i in HARMONY if i in used), None))
    if name == "voll":
        out = [i for i in INSTRUMENTS if i in used or i in playing]
        return [i for i in out if i != "melody"] if sung else out
    if name == "schlank":
        return [i for i in INSTRUMENTS if i in ("bass", "drums", harmony)]
    if name == "ohne_drums":
        return [i for i in pool if i not in ("drums", "perc")]
    if name == "begleitung":
        return [harmony] if harmony else []
    if name == "a_cappella":
        return []
    raise ValueError(f"Unbekannte Besetzung: {name}")


def with_instruments(settings, key: str, chosen: Optional[list]) -> dict:
    """settings.part_instruments mit dieser Besetzung für den Part key; None nimmt sie heraus (wie der Stil)."""
    out = {k: v for k, v in settings.part_instruments.items() if k != key}
    if chosen is not None:
        out[key] = [i for i in INSTRUMENTS if i in chosen]
    return out


# ── Neu würfeln mit Sperren ────────────────────────────────────────────────────────────────────────────────────────
ASPECTS = {"melody": "Melodie", "chords": "Akkorde", "drums": "Schlagzeug", "band": "Band"}


def reroll_parts(settings, kind: str, aspects: tuple = tuple(ASPECTS)) -> list:
    """Die Teile (settings.REROLLABLE) einer Sektionsart, die neu gewürfelt werden können: Melodie nur mit Gesang
    oder im Solo, Akkorde nur ohne eigene Akkorde, „band“ sind alle Instrumente außer dem Schlagzeug."""
    sung = config.SECTION_CONFIG.get(kind, {}).get("has_vocals", True)
    out = []
    for part in REROLLABLE:
        aspect = part if part in ("melody", "chords", "drums") else "band"
        if aspect not in aspects:
            continue
        if part == "melody" and not sung and kind != "Solo":
            continue
        if part == "chords" and (kind not in CHORD_KINDS or settings.custom_chords.get(kind)):
            continue
        out.append(f"{part}:{kind}")
    return out


def reroll_unlocked(settings, locked: set, aspects: tuple = tuple(ASPECTS), keep: Optional[list] = None):
    """Alle Parts, deren Sektionsart nicht gesperrt ist, neu würfeln (nur aspects). Geänderte Töne in gesperrten
    Parts bleiben; keep: [(Anfang, Ende in Schlägen)] dieser Parts. Rückgabe: SongSettings."""
    out = settings
    for kind in dict.fromkeys(settings.active_sections):
        if kind in locked:
            continue
        for part in reroll_parts(settings, kind, aspects):
            out = out.rerolled(part)
    if out.melody_edits != settings.melody_edits or out.melody_lengths != settings.melody_lengths:
        def inside(beat: str) -> bool:
            return any(a <= float(beat) < b for a, b in keep or ())
        out = out.with_updates(melody_edits={k: v for k, v in settings.melody_edits.items() if inside(k)},
                               melody_lengths={k: v for k, v in settings.melody_lengths.items() if inside(k)})
    return out


# ── Analyse: was im Song wirklich passiert (compose in einem Werkstatt-Ordner) ─────────────────────────────────────
@dataclass
class PartInfo:
    key: str
    kind: str
    occurrence: int
    index: Optional[int]        # Stelle in settings.active_sections; None: von der App eingefügt (Zwischenspiel)
    start: float                # Sekunden
    end: float
    beats: tuple                # (Anfang, Ende) in Schlägen, für geänderte Töne
    energy: float
    feel: str                   # "breakdown", "halftime" oder ""
    chords: list                # Akkordnamen der ersten Takte, Wiederholungen zusammengefasst
    progression: str            # Akkordfolge der Sektionsart in Stufen
    playing: list               # Instrumente, die hier spielen
    lowest: int = 0             # tiefster und höchster Ton der Gesangsmelodie (0: kein Gesang)
    highest: int = 0

    @property
    def seconds(self) -> float:
        return self.end - self.start


@dataclass
class Analyse:
    seed: int
    folder: str
    parts: list
    length: float
    used: list                  # Instrumente, die irgendwo im Song spielen
    key_change: int = 0
    character: str = ""

    def part(self, key: str) -> Optional[PartInfo]:
        return next((p for p in self.parts if p.key == key), None)


def work_folder(settings, name: str = "") -> str:
    """Der Werkstatt-Ordner im Ausgabeordner (Skizzen und ihre Noten); name: Unterordner (Varianten)."""
    out = settings.output_dir()
    os.makedirs(out, exist_ok=True)
    folder = os.path.join(out, FOLDER_NAME, name) if name else os.path.join(out, FOLDER_NAME)
    os.makedirs(folder, exist_ok=True)
    return folder


def ensure_seed(settings) -> SongSettings:
    """Die Werkstatt braucht einen festen Seed, damit der Song zwischen zwei Skizzen derselbe bleibt. Ein neuer Song
    merkt sich dabei den Geschmack wie pipeline.generate_song."""
    if settings.seed is not None:
        return settings
    import pipeline
    return pipeline.with_taste(settings).with_updates(seed=pipeline.new_seed())


def _sketch_settings(settings, folder: str) -> SongSettings:
    return settings.with_updates(output_ordner=folder, draft=True, reuse_steps=False)


def analyse(settings, folder: Optional[str] = None) -> Analyse:
    """Komponiert den Song (ohne Gesang, Rendern und Mix) im Werkstatt-Ordner und sagt je Part, was dort passiert.
    Die MIDI-Dateien liegen danach in folder (für skizze)."""
    import pipeline
    from theory import flat_key, is_minor, spelled
    if settings.seed is None:
        raise ValueError("Die Werkstatt braucht einen festen Seed (ensure_seed).")
    folder = folder or work_folder(settings)
    tracks, seed = pipeline.compose(_sketch_settings(settings, folder))
    plan = tracks["plan"]
    spb = plan.seconds_per_beat
    order = {p.key: p.index for p in parts(settings)}
    vocal = tracks.get("vocal_melody") or []
    infos = []
    for sec in plan.sections:
        key = spannung.key(sec.kind, sec.occurrence)
        t0, t1 = sec.start * spb, sec.end * spb
        names_, previous = [], None
        flats = flat_key(sec.tonic, is_minor(sec.mode))
        for slot in sec.chords:
            name = spelled(slot.chord.name, flats)
            if name != previous:
                names_.append(name)
            previous = name
        # was knapp vor dem nächsten Part anfängt (Auftakt, Lauf, Becken), gehört zu dem
        a, b = t0 - 0.05 * spb, t1 - EDGE * spb
        sung = [n.pitch for n in vocal if a <= n.start < b] if sec.has_vocals else []
        infos.append(PartInfo(
            key=key, kind=sec.kind, occurrence=sec.occurrence, index=order.get(key), start=t0, end=t1,
            beats=(sec.start, sec.end), energy=round(sec.energy, 2), feel=sec.feel or "", chords=names_[:8],
            progression=str(plan.progressions.get(sec.kind, "")),
            playing=[i for i in INSTRUMENTS if any(a <= n.start < b for n in tracks.get(i) or [])],
            lowest=min(sung, default=0), highest=max(sung, default=0)))
    used = [i for i in INSTRUMENTS if tracks.get(i)]
    character = tracks.get("character")
    return Analyse(seed=seed, folder=folder, parts=infos, length=plan.total_beats * spb, used=used,
                   key_change=getattr(plan, "key_change", 0),
                   character=character.describe() if character is not None else "")


# ── Skizze: hören in Sekunden ──────────────────────────────────────────────────────────────────────────────────────
def skizze(settings, key: Optional[str] = None, folder: Optional[str] = None,
           progress: Optional[ProgressFn] = None) -> tuple:
    """
    Ein Part (key, z. B. „Chorus#1“) oder ohne key der ganze Song als Skizze: komponiert wie der richtige Song, die
    Instrumente mit dem SoundFont, die Gesangsmelodie als Synth, Lautstärken aus dem Mix. Rückgabe: (WAV, Analyse).
    """
    report = progress or (lambda fraction, message: None)
    folder = folder or work_folder(settings)
    report(0.1, "Komponiere für die Skizze...")
    found = analyse(settings, folder)
    if key is None:
        t0, t1 = 0.0, found.length
    else:
        info = found.part(key)
        if info is None:
            raise ValueError(f"Den Part {key} gibt es im Song nicht.")
        t0, t1 = info.start, info.end
    report(0.5, "Spiele die Skizze...")
    path = os.path.join(folder, f"skizze_{(key or 'song').replace('#', '_')}.wav")
    _render_window(settings, folder, t0, t1, path)
    report(1.0, "Skizze fertig")
    return path, found


def _cut(path: str, t0: float, t1: float):
    """Die Spuren einer MIDI-Datei zwischen t0 und t1 (Sekunden), ab 0; Töne, die vorher anfangen und hineinklingen,
    setzen bei 0 ein. None ohne Töne."""
    import pretty_midi
    if not os.path.exists(path):
        return None
    try:
        source = pretty_midi.PrettyMIDI(path)
    except Exception as e:  # noqa: BLE001 – eine kaputte Datei fehlt in der Skizze, mehr nicht
        log.warning("Skizze: %s nicht lesbar (%s)", os.path.basename(path), e)
        return None
    out = pretty_midi.PrettyMIDI()
    for inst in source.instruments:
        new = pretty_midi.Instrument(program=inst.program, is_drum=inst.is_drum, name=inst.name)
        for n in inst.notes:
            if n.start >= t1 or n.end <= t0 + 0.05:
                continue
            new.notes.append(pretty_midi.Note(n.velocity, n.pitch, max(0.0, n.start - t0),
                                              min(n.end, t1 + SKETCH_TAIL) - t0))
        latest = {}
        for cc in sorted(inst.control_changes, key=lambda c: c.time):
            if cc.time <= t0:
                latest[cc.number] = cc
            elif cc.time < t1:
                new.control_changes.append(pretty_midi.ControlChange(cc.number, cc.value, cc.time - t0))
        new.control_changes[:0] = [pretty_midi.ControlChange(cc.number, cc.value, 0.0) for cc in latest.values()]
        if new.notes:
            out.instruments.append(new)
    return out if out.instruments else None


def _render_window(settings, folder: str, t0: float, t1: float, path: str) -> None:
    import numpy as np
    import pretty_midi
    import soundfile as sf

    from mixer import DEFAULT_LEVELS, _loudness
    from renderer import SAMPLE_RATE, render_midi
    from settings import DEFAULT_VOLUMES
    from synth_engine import SAMPLE_RATE as SYNTH_RATE
    from synth_engine import render_notes
    length = int((t1 - t0 + SKETCH_TAIL) * SAMPLE_RATE)
    mix = np.zeros((2, length), dtype=np.float32)
    solo = [ch for ch in INSTRUMENTS + ("vocals",) if settings.channels[ch].solo]

    def level(ch: str) -> Optional[float]:
        data = settings.channels[ch]
        if not data.enabled or data.mute or (solo and ch not in solo) or data.volume <= 0:
            return None
        return DEFAULT_LEVELS.get(ch, -24.0) + 20 * np.log10(data.volume / DEFAULT_VOLUMES.get(ch, 0.8))

    def add(audio, target: Optional[float]) -> None:
        stem = np.zeros_like(mix)
        stem[:, :min(length, audio.shape[1])] = audio[:2, :length]
        loud = _loudness(stem)
        if target is not None and np.isfinite(loud):
            mix[:] += stem * 10 ** ((target - loud) / 20)

    for inst in INSTRUMENTS:
        target = level(inst)
        cut = _cut(os.path.join(folder, f"{inst}.mid"), t0, t1) if target is not None else None
        if cut is not None:
            add(render_midi(cut, settings.soundfont_file()), target)
    target = level("vocals")
    lead = _cut(os.path.join(folder, "vocal_melody.mid"), t0, t1) if target is not None else None
    if lead is not None:
        notes = [pretty_midi.Note(105, n.pitch, n.start, n.end) for i in lead.instruments for n in i.notes]
        audio = render_notes(notes, "lead", int(length * SYNTH_RATE / SAMPLE_RATE))
        if SYNTH_RATE != SAMPLE_RATE:
            from scipy.signal import resample_poly
            audio = resample_poly(audio, SAMPLE_RATE, SYNTH_RATE, axis=1).astype(np.float32)
        add(audio, SKETCH_LEAD_LUFS + target - DEFAULT_LEVELS["vocals"])
    fade = min(int(SKETCH_TAIL * SAMPLE_RATE), length)
    mix[:, length - fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    peak = float(np.max(np.abs(mix))) or 1.0
    sf.write(path, (mix * min(1.0, 0.89 / peak)).T, SAMPLE_RATE)


# ── Varianten je Part ──────────────────────────────────────────────────────────────────────────────────────────────
@dataclass
class Variante:
    label: str                  # „jetzt“, „A“, „B“, „C“
    path: str
    updates: dict               # {Feld: Wert}, die diese Fassung übernehmen (variations, melody_edits …)


VARIANT_LABELS = ("A", "B", "C", "D", "E")


def varianten(settings, part: str, key: str, count: int = 3, progress: Optional[ProgressFn] = None) -> list:
    """
    count neue Fassungen eines Teils (part aus settings.REROLLABLE, z. B. "melody" oder "drums") in der Sektionsart
    des Parts key, dazu die jetzige; jede als Skizze dieses Parts, gleich laut. Rückgabe: [Variante], die jetzige zuerst.
    """
    report = progress or (lambda fraction, message: None)
    kind, _ = split_key(key)
    target = f"{part}:{kind}"
    if target not in reroll_parts(settings, kind, tuple(ASPECTS)):
        raise ValueError("Diesen Teil kann die App in diesem Part nicht neu würfeln"
                         + (" (eigene Akkorde sind eingetragen)." if part == "chords" else "."))
    steps = count + 1
    report(0.0, "Skizze der jetzigen Fassung...")
    now, _ = skizze(settings, key, work_folder(settings, "jetzt"))
    out = [Variante("jetzt", now, {})]
    current = settings
    for i in range(count):
        report((i + 1) / steps, f"Variante {VARIANT_LABELS[i]} von {count}...")
        current = current.rerolled(target)
        path, _ = skizze(current, key, work_folder(settings, f"variante_{VARIANT_LABELS[i]}"))
        out.append(Variante(VARIANT_LABELS[i], path, {name: getattr(current, name) for name in
                                                      ("variations", "melody_edits", "melody_lengths", "phrase_fixes")}))
    _same_loudness([v.path for v in out])
    report(1.0, "Varianten fertig")
    return out


def _same_loudness(paths: list) -> None:
    """Alle Skizzen so laut wie die leiseste: sonst klingt die lautere besser, nur weil sie lauter ist."""
    import numpy as np
    import soundfile as sf

    from hoer_duell import _loudness
    found = []
    for path in paths:
        data, rate = sf.read(path, dtype="float32", always_2d=True)
        level = _loudness(data, rate)
        if not np.isfinite(level):
            return
        found.append((path, data, rate, level))
    if not found:
        return
    target = min(level for *_, level in found)
    for path, data, rate, level in found:
        sf.write(path, data * 10 ** ((target - level) / 20), rate)


# ── Rückgängig ─────────────────────────────────────────────────────────────────────────────────────────────────────
META_KEY = "__werkstatt__"         # unter diesem Schlüssel merkt sich das Rückgängig die Werkstatt


class Rueckgaengig:
    """Die letzten Änderungen der Werkstatt am Song (Ablauf, Akkorde, Varianten, Besetzung, Text …)."""

    def __init__(self, most: int = UNDO_STEPS) -> None:
        self.most = most
        self.stack: list = []

    def push(self, settings, label: str, meta: Optional["Werkstatt"] = None) -> None:
        """Merkt den Song vor einer Änderung; mit meta auch die Werkstatt (Antworten, Thema, Notizen …)."""
        data = song_fields(settings)
        if meta is not None:
            data[META_KEY] = meta.model_dump()
        self.stack.append((label, data))
        del self.stack[:-self.most]

    def pop(self) -> Optional[tuple]:
        return self.stack.pop() if self.stack else None

    def __len__(self) -> int:
        return len(self.stack)

    @property
    def last(self) -> str:
        return self.stack[-1][0] if self.stack else ""


def song_fields(settings) -> dict:
    """Was den Song ausmacht, ohne Pfade und Bedienung der App (NOT_IN_DRAFT)."""
    return settings.model_dump(exclude=set(NOT_IN_DRAFT))


def restore(target: SongSettings, data: dict) -> None:
    """Werte in das bestehende Objekt zurückschreiben (die Bindungen der Oberfläche bleiben, wie page.assign)."""
    from settings import ChannelSettings
    data = {k: v for k, v in data.items() if k != META_KEY}
    source = SongSettings._validate_leniently({**target.model_dump(), **data})
    for name in data:
        if name == "channels":
            for ch, values in source.channels.items():
                for attr in ChannelSettings.model_fields:
                    setattr(target.channels[ch], attr, getattr(values, attr))
        elif name in SongSettings.model_fields:
            setattr(target, name, getattr(source, name))


# ── Baupläne ───────────────────────────────────────────────────────────────────────────────────────────────────────
class Werkstatt(BaseModel):
    """Was die Werkstatt sich neben den Einstellungen merkt."""
    model_config = ConfigDict(validate_assignment=True, extra="ignore")

    name: str = ""                     # Name des Bauplans (beim Speichern)
    step: int = Field(0, ge=0, le=len(STEPS) - 1)
    selected: int = Field(0, ge=0)     # der gewählte Part im Schritt „Part für Part“
    theme: str = "liebe"               # Thema des Texts (textbaukasten.THEMES)
    text_mood: str = "bittersüß"       # textbaukasten.MOODS
    hook: str = ""                     # Titelwort des Refrains (leer: eins vom Thema)
    idea: str = ""                     # worum es geht, in eigenen Worten
    locked: list[str] = Field(default_factory=list)       # gesperrte Sektionsarten
    notes: dict[str, str] = Field(default_factory=dict)   # Notiz je Part („Verse#2“)
    # 1.14.0: die Antworten auf die Fragen (werkstatt_fragen.py): {„idee.thema“: {„key“: …, „label“: …}};
    # Fragen zu einem Part mit seinem Schlüssel davor: „Verse#1/part.gefuehl“
    antworten: dict[str, dict[str, str]] = Field(default_factory=dict)


def folder() -> str:
    return os.path.join(config.DATA_DIR, FOLDER_NAME)


def _clean(name: str) -> str:
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", (name or "")).strip().strip(".")


def draft_names() -> list:
    if not os.path.isdir(folder()):
        return []
    return sorted(os.path.splitext(f)[0] for f in os.listdir(folder()) if f.endswith(".json"))


def save(name: str, settings, meta: Werkstatt) -> str:
    """Speichert den Song (ohne Pfade) und die Werkstatt unter name im Datenordner; Rückgabe: der Dateiname."""
    clean = _clean(name)
    if not clean:
        raise ValueError("Der Bauplan braucht einen Namen.")
    os.makedirs(folder(), exist_ok=True)
    data = {"version": DRAFT_VERSION, "werkstatt": meta.model_copy(update={"name": clean}).model_dump(),
            "song": song_fields(settings)}
    path = os.path.join(folder(), clean + ".json")
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(path + ".tmp", path)
    log.info("Bauplan der Werkstatt gespeichert: %s", path)
    return clean


def load(name: str, current: SongSettings) -> tuple:
    """(Einstellungen, Werkstatt) eines gespeicherten Bauplans; Pfade und Bedienung bleiben wie in current."""
    path = os.path.join(folder(), _clean(name) + ".json")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    song = {k: v for k, v in (data.get("song") or {}).items() if k in SongSettings.model_fields and k not in NOT_IN_DRAFT}
    settings = SongSettings._validate_leniently({**current.model_dump(), **song})
    try:
        meta = Werkstatt.model_validate(data.get("werkstatt") or {})
    except Exception:  # noqa: BLE001 – eine kaputte Werkstatt-Angabe kostet nur sie, nicht den Song
        meta = Werkstatt(name=_clean(name))
    return settings, meta


def delete(name: str) -> None:
    try:
        os.remove(os.path.join(folder(), _clean(name) + ".json"))
    except FileNotFoundError:
        pass


def remember(meta: Werkstatt) -> None:
    """Wo die Werkstatt steht (Schritt, Part, Thema, Sperren …), für den nächsten Start."""
    try:
        os.makedirs(config.DATA_DIR, exist_ok=True)
        path = os.path.join(config.DATA_DIR, CURRENT_FILE)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(meta.model_dump(), f, ensure_ascii=False)
        os.replace(path + ".tmp", path)
    except OSError as e:
        log.warning("Werkstatt nicht gemerkt: %s", e)


def last() -> Werkstatt:
    try:
        with open(os.path.join(config.DATA_DIR, CURRENT_FILE), "r", encoding="utf-8") as f:
            return Werkstatt.model_validate(json.load(f))
    except Exception:  # noqa: BLE001 – keine oder kaputte Datei: von vorn
        return Werkstatt()


def fresh(settings) -> dict:
    """{Feld: Wert} für „Neu anfangen“: neuer Seed, nichts Gewürfeltes, Geändertes oder Gezeichnetes, kein Text.
    Stil, Tempo, Tonart, Stimme und Mix bleiben."""
    import pipeline
    base = settings.with_updates(seed=None, variations={}, taste_snapshot=[])
    seed = pipeline.new_seed()
    return {"seed": seed, "variations": {}, "melody_edits": {}, "melody_lengths": {}, "phrase_fixes": {},
            "custom_chords": {}, "tension": {}, "part_instruments": {}, "lyrics": "", "melody_midi": "",
            "remix_from": "", "remix_bpm": 0, "taste_snapshot": pipeline.with_taste(base).taste_snapshot}


# ── Parts aus einem anderen Bauplan holen ──────────────────────────────────────────────────────────────────────────
TAKE = {"text": "Text", "energy": "Energie", "instruments": "Besetzung", "chords": "Akkorde", "melody": "Melodie"}


def take_part(settings, source: SongSettings, source_key: str, target_key: str, what: set,
              melody_folder: Optional[str] = None) -> tuple:
    """
    Übernimmt aus dem Part source_key des Songs source in den Part target_key: Text, Energie, Besetzung, Akkorde
    (die eigenen oder die, die der Song dort spielt) und die Melodie (als eigene Melodie dieser Sektionsart,
    in die Tonart des Songs gerückt). Rückgabe: ({Feld: Wert}, [Hinweise]).
    """
    skind, snumber = split_key(source_key)
    tkind, tnumber = split_key(target_key)
    updates, notes = {}, []
    if "text" in what:
        text, _ = part_text(source.lyrics, skind, snumber)
        if text:
            if tnumber > 1:
                updates["numbered_lyrics"] = True
            updates["lyrics"] = with_part_text(settings.lyrics, tkind, tnumber, text, list(settings.active_sections))
        else:
            notes.append("Der Part hat keinen Text.")
    if "energy" in what:
        point = next((p for p in spannung.points(source) if p.key == source_key), None)
        if point is not None:
            updates["tension"] = spannung.draw(settings, target_key, point.value)
    if "instruments" in what:
        updates["part_instruments"] = with_instruments(settings, target_key, source.part_instruments.get(source_key))
    found = None
    if "chords" in what or "melody" in what:
        if source.seed is None:
            notes.append("Der Bauplan hat keinen festen Seed: Akkorde und Melodie lassen sich nicht holen.")
        else:
            import tempfile
            with tempfile.TemporaryDirectory() as scratch:
                found = _source_part(source, source_key, scratch, melody_folder if "melody" in what else None,
                                     settings)
    from theory import is_minor
    other_mode = is_minor(source.scale) != is_minor(settings.scale)
    if "chords" in what and found is not None:
        own = source.custom_chords.get(skind) or source.custom_chords.get(chord_bank(skind)) or found["progression"]
        if own and tkind in CHORD_KINDS:
            updates["custom_chords"] = {**settings.custom_chords, tkind: moved_chords(own, source, settings)}
            if other_mode:
                notes.append("Der Bauplan steht in Dur und der Song in Moll (oder umgekehrt): die Akkorde sind in die "
                             "Paralleltonart gerückt.")
        elif own:
            notes.append("Eigene Akkorde gibt es nur für Strophe, Pre-Chorus, Refrain und Bridge.")
    if "melody" in what and found is not None:
        if not config.SECTION_CONFIG.get(tkind, {}).get("has_vocals", True):
            notes.append("Eine Melodie lässt sich nur in einen Part mit Gesang holen.")
        elif found.get("melody"):
            updates["melody_midi"], updates["melody_midi_section"] = found["melody"], tkind
            if settings.melody_midi and settings.melody_midi_section != tkind:
                notes.append("Die eigene Melodie galt bisher für eine andere Sektion; jetzt gilt sie hier.")
        else:
            notes.append("Der Part hat keine Gesangsmelodie.")
    return updates, notes


def shift_between(source, target) -> int:
    """So viele Halbtöne rückt ein Part von source nach target (-6 bis 5). Dur nach Moll landet in der
    Paralleltonart (D-Dur nach a-Moll wie nach C-Dur), damit die Töne in der Tonleiter bleiben."""
    from theory import is_minor, key_pc
    home = key_pc(target.key)
    if is_minor(target.scale) and not is_minor(source.scale):
        home += 3
    elif is_minor(source.scale) and not is_minor(target.scale):
        home -= 3
    return (home - key_pc(source.key) + 6) % 12 - 6


def moved_chords(progression: str, source, target) -> str:
    """Eine Akkordfolge von source für target: Stufen bleiben, wenn beide Dur oder beide Moll sind; sonst (und für
    Akkordnamen) werden es Akkordnamen in der Tonart von target."""
    from song_plan import custom_chord
    from theory import is_minor, key_pc, parse_roman
    same = is_minor(source.scale) == is_minor(target.scale)
    tonic, shift = key_pc(source.key), shift_between(source, target)
    bars = []
    for bar in progression.split("|"):
        out = []
        for token in bar.split():
            if same:
                try:
                    parse_roman(token, 0)
                    out.append(token)
                    continue
                except ValueError:
                    pass
            try:
                out.append(custom_chord(token, tonic, tonic).transposed(shift).name)
            except ValueError:
                out.append(token)
        bars.append(" ".join(out))
    return " | ".join(bars)


def _source_part(source: SongSettings, key: str, scratch: str, melody_folder: Optional[str], target) -> dict:
    """Akkordfolge und (mit melody_folder) die Gesangsmelodie eines Parts als MIDI, in die Tonart von target."""
    import pretty_midi
    found = analyse(source, scratch)
    info = found.part(key)
    if info is None:
        return {}
    out = {"progression": info.progression}
    if melody_folder is None:
        return out
    path = os.path.join(scratch, "vocal_melody.mid")
    if not os.path.exists(path):
        return out
    notes = [n for i in pretty_midi.PrettyMIDI(path).instruments for n in i.notes
             if info.start - 1e-3 <= n.start < info.end]
    if not notes:
        return out
    shift = shift_between(source, target)
    midi = pretty_midi.PrettyMIDI(initial_tempo=source.bpm)
    lead = pretty_midi.Instrument(program=0, name="Melodie")
    for n in notes:
        lead.notes.append(pretty_midi.Note(100, n.pitch + shift, n.start - info.start, n.end - info.start))
    midi.instruments.append(lead)
    os.makedirs(melody_folder, exist_ok=True)
    name = _clean(f"{source.style} {source.seed} {key.replace('#', ' ')}") or "melodie"
    out_path = os.path.join(melody_folder, f"{name}.mid")
    midi.write(out_path)
    out["melody"] = out_path
    return out


# ── Was fehlt noch? ────────────────────────────────────────────────────────────────────────────────────────────────
@dataclass
class Hinweis:
    text: str
    step: str                   # STEP_KEYS: wohin „hingehen“ führt
    key: str = ""               # der Part, um den es geht
    serious: bool = False       # True: das klingt sonst sicher anders als gedacht


def hinweise(settings, analysis: Optional[Analyse] = None) -> list:
    """Was vor dem fertigen Song noch fehlt oder auffällt; leer, wenn alles passt."""
    from lyric_helper import check, unused_notes
    out = []
    if not title_of(settings.lyrics):
        out.append(Hinweis("Der Song hat noch keinen Namen: er steht dann im Video, auf YouTube und im Verlauf.",
                           "idee"))
    if "Chorus" not in settings.active_sections:
        out.append(Hinweis("Der Ablauf hat keinen Refrain. Das geht, aber die meisten Songs leben von ihm.", "aufbau"))
    labels = names(settings)
    texts = split_blocks(settings.lyrics)
    for p in parts(settings):
        if not p.sung or p.kind in ("Rap", "Spoken"):
            continue
        if not any(b.key.partition("#")[0] == p.kind and b.text for b in texts[1:]):
            out.append(Hinweis(f"{labels[p.key]} hat keinen Text: die App singt dort einen Beispieltext.", "parts",
                               p.key, True))
    for sec in check(settings):
        heavy = [line for line in sec.lines if line.status == "zu viel"]
        if heavy and sec.kind:
            number = int(sec.name.split(OCCURRENCE)[1]) if OCCURRENCE in sec.name else 1
            key = spannung.key(sec.kind, number)
            name = labels.get(key, part_name(sec.kind, number))
            out.append(Hinweis(f"{name}: {len(heavy)} Zeile(n) haben mehr Silben, als in ihre Phrase passen.",
                               "parts", key if key in labels else "", True))
    for note in unused_notes(settings):
        out.append(Hinweis(note, "parts"))
    if settings.melody_midi and not os.path.exists(settings.melody_midi):
        out.append(Hinweis("Die eigene Melodie gibt es nicht mehr; die App komponiert dort wieder.", "parts"))
    length = analysis.length if analysis is not None else duration(settings)
    if length < 75:
        out.append(Hinweis(f"Der Song ist mit etwa {clock(length)} sehr kurz.", "aufbau"))
    elif length > 6 * 60:
        out.append(Hinweis(f"Der Song ist mit etwa {clock(length)} lang; NEUTRINO braucht dann länger.", "aufbau"))
    return out


def sung_kinds(settings) -> list:
    return [k for k in dict.fromkeys(settings.active_sections) if config.SECTION_CONFIG.get(k, {}).get("has_vocals")]


def kind_label(kind: str) -> str:
    from gui.labels import SECTIONS
    return SECTIONS.get(kind_of(kind), kind)
