# werkstatt_fragen.py – Die Werkstatt fragt (1.14.0): eine Frage nach der anderen statt vieler Regler
#
# Jeder Schritt der Werkstatt (werkstatt.STEPS) beginnt mit ein paar Fragen in Alltagssprache: worum es geht, wie man
# sich danach fühlen soll, wo man den Song hört, wie lang er wird, wer singt … Jede Antwort stellt etwas ein (Wirkung:
# Felder der SongSettings und der Werkstatt) und sagt in einem Satz, was. „Entscheide du“ nimmt die empfohlene Antwort
# und sagt, warum. Im Schritt „Part für Part“ fragt die Werkstatt jeden Part einzeln (Gefühl, Besetzung, Text) und
# lässt bei Melodie, Akkorden und Rhythmus zwei Fassungen gegeneinander antreten (Duell), bis eine übrig ist.
#
# Die Antworten merkt sich die Werkstatt (Werkstatt.antworten), auch im Bauplan. Sie sind ein Protokoll: was wirklich
# gilt, steht in den Einstellungen; die Regler bleiben unter „Feinschliff“. Die Antworten zum Aufbau wirken zusammen:
# die Länge wählt eine Vorlage, Anfang, Höhepunkt und Ende formen sie danach um, egal in welcher Reihenfolge man sie
# beantwortet (jede Umformung ist wiederholbar, ohne doppelt zu wirken).
import random
from dataclasses import dataclass, field
from typing import Callable, Optional

import spannung
import textbaukasten
import werkstatt as ws
from settings import INSTRUMENTS, MASTER_TARGETS, SongSettings

KEEP = "behalten"            # Antwort im Duell, wenn die jetzige Fassung gewinnt
OWN = "eigen"                # Antwort, wenn jemand selbst etwas schreibt


# ── Bausteine ──────────────────────────────────────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Antwort:
    key: str
    label: str
    blurb: str = ""
    icon: str = ""


@dataclass
class Wirkung:
    """Was eine Antwort einstellt. updates: Felder der SongSettings, dazu „volumes“: {Spur: Lautstärke};
    meta: Felder der Werkstatt; says: ein Satz, was sich geändert hat."""
    updates: dict = field(default_factory=dict)
    meta: dict = field(default_factory=dict)
    says: str = ""


@dataclass
class Lage:
    """Wonach eine Frage fragt: der Song, die Werkstatt, der Part (im Schritt „Part für Part“) und was die Seite weiß."""
    settings: SongSettings
    meta: ws.Werkstatt
    part: Optional[ws.Part] = None
    analyse: Optional[ws.Analyse] = None
    singers: tuple = ()
    alle: bool = False                  # alle Stile zeigen statt der passenden

    @property
    def name(self) -> str:
        return ws.names(self.settings).get(self.part.key, "") if self.part is not None else ""


@dataclass(frozen=True)
class Frage:
    key: str                            # „idee.thema“, je Part „part.gefuehl“
    step: str                           # werkstatt.STEP_KEYS
    short: str                          # kurzer Name für Zusammenfassung und Steckbrief
    text: str                           # die Frage; {part} wird der Name des Parts
    why: str                            # warum die Werkstatt das wissen will
    answers: Callable                   # (Lage) -> [Antwort]
    apply: Callable                     # (Lage, Schlüssel der Antwort, eigener Text) -> Wirkung
    recommend: Callable                 # (Lage) -> (Schlüssel, Grund)
    when: Callable = lambda lage: True  # gilt die Frage hier?
    free: str = ""                      # Beschriftung für eine eigene Antwort (leer: keine)
    free_lines: bool = False            # die eigene Antwort hat mehrere Zeilen (Text)
    profi: bool = False                 # nur in der Profi-Werkstatt
    listen: str = ""                    # danach anhören: „chorus“, „part“ oder „song“
    duel: str = ""                      # „melody“, „chords“, „drums“: die Antwort entsteht im Duell der Fassungen

    def ask(self, lage: Lage) -> str:
        return self.text.replace("{part}", lage.name)


def _answer(key: str, lage: Lage) -> Optional[dict]:
    return lage.meta.antworten.get(record_key(key, lage))


def record_key(key: str, lage: Lage) -> str:
    """Unter diesem Schlüssel steht die Antwort in Werkstatt.antworten."""
    return f"{lage.part.key}/{key}" if lage.part is not None and key.startswith("part.") else key


def _chosen(key: str, lage: Lage) -> str:
    found = _answer(key, lage)
    return found.get("key", "") if found else ""


# ── Schritt 1: Idee ────────────────────────────────────────────────────────────────────────────────────────────────
THEME_ICONS = {"liebe": "favorite", "abschied": "waving_hand", "sommer": "wb_sunny", "nacht": "nightlight",
               "traum": "flight_takeoff", "online": "smartphone", "kampf": "local_fire_department", "winter": "ac_unit"}
# Woran die Werkstatt in einer eigenen Idee das Thema des Texts erkennt
THEME_WORDS = {
    "liebe": ("lieb", "herz", "kuss", "küss", "schwarm", "crush", "verliebt", "sehnsucht", "date"),
    "abschied": ("abschied", "tschüss", "erinner", "vermiss", "verlor", "trauer", "vorbei", "lebewohl", "allein"),
    "sommer": ("sommer", "strand", "feuerwerk", "sonne", "meer", "ferien", "hitze", "festival"),
    "nacht": ("nacht", "regen", "stadt", "tokyo", "tokio", "shibuya", "neon", "straße", "bahn"),
    "traum": ("traum", "träum", "aufbruch", "zukunft", "flieg", "ziel", "hoffnung", "wunsch", "neuanfang"),
    "online": ("online", "handy", "bildschirm", "chat", "internet", "nachricht", "einsam", "game", "zocken", "app"),
    "kampf": ("kampf", "mut", "stark", "kämpf", "sieg", "held", "wut", "stolz", "nie aufgeben"),
    "winter": ("winter", "schnee", "kalt", "eis", "weihnacht", "dezember", "frost"),
}
# (Beschriftung, Satz, Stimmung des Texts, Stimmung der Musik 0..1, Farbe: Dur oder Moll, Symbol)
FEELINGS = {
    "aufgedreht": ("glücklich und aufgedreht", "zum Tanzen und Mitsingen", "hell", 0.8, "major", "celebration"),
    "verliebt": ("verliebt und warm", "weich, mit einem Lächeln", "hell", 0.45, "major", "favorite"),
    "bittersuess": ("bittersüß", "schön und ein bisschen wehmütig", "bittersüß", 0.5, "minor", "filter_drama"),
    "traurig": ("traurig", "leise, zum Mitfühlen", "traurig", 0.25, "minor", "water_drop"),
    "kraftvoll": ("wütend und kraftvoll", "laut, mit Kampfgeist", "bittersüß", 0.9, "minor", "bolt"),
    "unheimlich": ("unheimlich", "düster und geheimnisvoll", "traurig", 0.6, "minor", "dark_mode"),
}
# Namen zum Aussuchen, je Thema (dazu das Titelwort)
TITLE_IDEAS = {
    "liebe": ("Herzklopfen", "Nur ein Blick", "Roter Faden"),
    "abschied": ("Letzter Zug", "Bis irgendwann", "Leerer Bahnsteig"),
    "sommer": ("Feuerwerk über dem Fluss", "Sommerende", "Blaue Stunde"),
    "nacht": ("Regen in Shibuya", "Neonlicht", "Letzte Bahn"),
    "traum": ("Über den Wolken", "Morgenrot", "Papierflieger"),
    "online": ("Akku leer", "Offline", "Pixelherz"),
    "kampf": ("Unzerbrechlich", "Gegen den Sturm", "Funkenflug"),
    "winter": ("Erster Schnee", "Weißer Atem", "Wintersterne"),
}


def guess_theme(idea: str) -> Optional[str]:
    """Das Thema des Texts, das am besten zu einer eigenen Idee passt; None, wenn kein Wort passt."""
    low = (idea or "").lower()
    hits = {theme: sum(low.count(w) for w in words) for theme, words in THEME_WORDS.items()}
    best = max(hits, key=hits.get)
    return best if hits[best] else None


def _themen(lage: Lage) -> list:
    return [Antwort(key, name, ", ".join(textbaukasten.plain(w.text) for w in textbaukasten.TITLE_WORDS[key][:2]),
                    THEME_ICONS.get(key, "")) for key, name in textbaukasten.THEMES.items()]


def _thema(lage: Lage, key: str, own: str) -> Wirkung:
    if key == OWN:
        idea = own.strip()
        if not idea:
            raise ValueError("Schreib kurz, worum es gehen soll.")
        theme = guess_theme(idea)
        if theme is None:
            return Wirkung(meta={"idea": idea}, says=f"Deine Idee ist gemerkt. Für den Text nehme ich das Thema "
                                                     f"„{textbaukasten.THEMES[lage.meta.theme]}“; das kannst du ändern.")
        return Wirkung(meta={"idea": idea, "theme": theme, "hook": ""},
                       says=f"Deine Idee ist gemerkt. Für den Text passt am besten „{textbaukasten.THEMES[theme]}“.")
    return Wirkung(meta={"theme": key, "hook": ""}, says=f"Der Text wird von {textbaukasten.THEMES[key]} erzählen.")


def _thema_tipp(lage: Lage) -> tuple:
    rng = random.Random(lage.settings.seed or 0)
    return rng.choice(list(textbaukasten.THEMES)), "Zufall – lass dich überraschen, ändern geht immer."


def _gefuehle(lage: Lage) -> list:
    return [Antwort(key, label, blurb, icon) for key, (label, blurb, _, _, _, icon) in FEELINGS.items()]


def _gefuehl(lage: Lage, key: str, own: str) -> Wirkung:
    label, _, text_mood, mood, _, _ = FEELINGS[key]
    return Wirkung(updates={"mood": mood}, meta={"text_mood": text_mood},
                   says=f"Gefühl: {label}. Der Text wird {text_mood}, die Musik "
                        f"{'wilder' if mood > 0.6 else 'ruhiger' if mood < 0.4 else 'ausgewogen'}.")


def _gefuehl_tipp(lage: Lage) -> tuple:
    mood = lage.meta.text_mood
    if mood == "hell":
        return "aufgedreht", "Der Text ist schon hell gestimmt."
    if mood == "traurig":
        return "traurig", "Der Text ist schon traurig gestimmt."
    return "bittersuess", "Bittersüß passt zu fast jedem Vocaloid-Song."


def _hooks(lage: Lage) -> list:
    words = textbaukasten.TITLE_WORDS.get(lage.meta.theme, [])[:6]
    return [Antwort(w.text, textbaukasten.plain(w.text), w.german, "") for w in words] + \
        [Antwort("", "Entscheide du beim Text", "die App nimmt eins zum Thema", "casino")]


def _hook(lage: Lage, key: str, own: str) -> Wirkung:
    if key == OWN:
        word = textbaukasten.title_word(own)
        if word is None:
            raise ValueError("Das Wort fürs Refrain muss japanisch sein (oder eins aus der Liste).")
        return Wirkung(meta={"hook": word.text}, says=f"Im Refrain kommt „{textbaukasten.plain(word.text)}“ immer "
                                                      f"wieder.")
    if not key:
        return Wirkung(meta={"hook": ""}, says="Das Titelwort sucht die App beim Text aus.")
    word = textbaukasten.title_word(key)
    german = f" ({word.german})" if word is not None else ""
    return Wirkung(meta={"hook": key}, says=f"Im Refrain kommt „{textbaukasten.plain(key)}“{german} immer wieder.")


def _hook_tipp(lage: Lage) -> tuple:
    words = textbaukasten.TITLE_WORDS.get(lage.meta.theme, [])
    return (words[0].text, "Das bekannteste Wort zum Thema.") if words else ("", "")


def title_ideas(settings, meta) -> list:
    """Namen zum Aussuchen: das Titelwort auf Deutsch und Japanisch, dazu ein paar zum Thema."""
    out = []
    word = textbaukasten.title_word(meta.hook) if meta.hook else None
    if word is not None:
        out += [word.german[:1].upper() + word.german[1:], textbaukasten.plain(word.text)]
    out += list(TITLE_IDEAS.get(meta.theme, ()))
    return list(dict.fromkeys(t for t in out if t))[:5]


def _titel_liste(lage: Lage) -> list:
    return [Antwort(f"t{n}", title, "", "") for n, title in enumerate(title_ideas(lage.settings, lage.meta))] + \
        [Antwort("spaeter", "Später entscheiden", "ein Name ist nicht nötig, um zu bauen", "schedule")]


def _titel(lage: Lage, key: str, own: str) -> Wirkung:
    if key == OWN:
        title = own.strip()
        if not title:
            raise ValueError("Schreib einen Namen.")
    elif key == "spaeter":
        return Wirkung(says="Den Namen kannst du später im Feinschliff eintragen.")
    else:
        ideas = title_ideas(lage.settings, lage.meta)
        title = ideas[int(key[1:])] if key[1:].isdigit() and int(key[1:]) < len(ideas) else ""
    return Wirkung(updates={"lyrics": ws.with_title(lage.settings.lyrics, title)}, says=f"Der Song heißt „{title}“.")


def _titel_tipp(lage: Lage) -> tuple:
    return ("t0", "Nach dem Wort, das im Refrain wiederkommt.") if lage.meta.hook else \
        ("t0", "Ein Name, der zum Thema passt.")


# ── Schritt 2: Stil und Klang ──────────────────────────────────────────────────────────────────────────────────────
# (Beschriftung, Satz, Symbol, Stile in der Reihenfolge, wie gut sie passen)
PLACES = {
    "anime": ("als Anime-Opening", "schnell, mitreißend, große Gefühle", "movie",
              ("J-Pop Energy", "Wafuu-Rock", "Rock")),
    "tanzen": ("beim Tanzen", "Club, Party, laut", "nightlife",
               ("Future Bass", "Electro-Swing", "Drum and Bass", "Hyperpop")),
    "kopfhoerer": ("abends mit Kopfhörern", "ruhig, nah, zum Nachdenken", "headphones",
                   ("Lo-Fi", "Ballade", "City Pop")),
    "konzert": ("auf einem Konzert", "zum Mitklatschen und Leuchtstäbe schwenken", "groups",
                ("Idol-Pop", "J-Pop Energy", "Kawaii Chiptune")),
    "spiel": ("in einem Videospiel", "verspielt oder rasant", "sports_esports",
              ("Kawaii Chiptune", "Hyperpop", "Drum and Bass")),
    "dunkel": ("im dunklen Zimmer", "düster, spannend, ein bisschen gruselig", "dark_mode",
               ("Dark Vocaloid", "Rock", "Wafuu-Rock")),
}
# Welche Stile zu einem Gefühl passen (ergänzt die Orte)
FEELING_STYLES = {
    "aufgedreht": ("Idol-Pop", "J-Pop Energy", "Kawaii Chiptune", "Hyperpop", "Future Bass"),
    "verliebt": ("City Pop", "Ballade", "Idol-Pop", "Lo-Fi"),
    "bittersuess": ("J-Pop Energy", "Ballade", "Lo-Fi", "City Pop", "Future Bass"),
    "traurig": ("Ballade", "Lo-Fi", "Dark Vocaloid"),
    "kraftvoll": ("Rock", "Wafuu-Rock", "Dark Vocaloid", "Drum and Bass"),
    "unheimlich": ("Dark Vocaloid", "Wafuu-Rock", "Electro-Swing"),
}
SHORTLIST = 4


def _orte(lage: Lage) -> list:
    return [Antwort(key, label, blurb, icon) for key, (label, blurb, icon, _) in PLACES.items()]


def _ort(lage: Lage, key: str, own: str) -> Wirkung:
    return Wirkung(says=f"Für „{PLACES[key][0]}“ suche ich dir passende Stile heraus.")


def _ort_tipp(lage: Lage) -> tuple:
    feeling = _chosen("idee.gefuehl", lage)
    for place, (_, _, _, styles) in PLACES.items():
        if styles[0] in FEELING_STYLES.get(feeling, ()):
            return place, "Passt zu dem Gefühl, das du gewählt hast."
    return "anime", "Der klassische Ort für einen Vocaloid-Song."


def style_shortlist(lage: Lage) -> list:
    """Die Stile, die zu Ort und Gefühl passen, die besten zuerst (höchstens SHORTLIST)."""
    from styles import STYLES
    place = PLACES.get(_chosen("stil.ort", lage), ("", "", "", ()))[3]
    feeling = FEELING_STYLES.get(_chosen("idee.gefuehl", lage), ())
    score = {}
    for n, style in enumerate(place):
        score[style] = score.get(style, 0) + 3 - n * 0.4
    for n, style in enumerate(feeling):
        score[style] = score.get(style, 0) + 1.5 - n * 0.2
    ranked = [s for s in sorted(score, key=lambda s: -score[s]) if s in STYLES]
    return ranked[:SHORTLIST] or list(STYLES)[:SHORTLIST]


def style_values(settings, style: str) -> dict:
    """Stil mit Tempo, Tonart und Lautstärken, wie sie für ihn typisch sind (wie die einfache Ansicht)."""
    from preset_manager import PRESETS
    preset = PRESETS.get(style)
    if preset is None:
        return {"style": style}
    volumes = {ch: v for ch, v in preset["volumes"].items() if ch in settings.channels}
    return {"style": style, "bpm": preset["bpm"], "key": preset["key"], "scale": preset["scale"], "volumes": volumes}


def _stile(lage: Lage) -> list:
    from styles import STYLES
    found = list(STYLES) if lage.alle else style_shortlist(lage)
    if lage.settings.style not in found and not lage.alle:
        found.append(lage.settings.style)
    return [Antwort(style, style, ws.STYLE_BLURBS.get(style, ""), "") for style in found]


def _stil(lage: Lage, key: str, own: str) -> Wirkung:
    values = style_values(lage.settings, key)
    bpm = values.get("bpm", lage.settings.bpm)
    return Wirkung(updates=values, says=f"Stil {key}: {ws.STYLE_BLURBS.get(key, '')}, {bpm:g} BPM.")


def _stil_tipp(lage: Lage) -> tuple:
    found = style_shortlist(lage)
    return found[0], "Passt am besten zu Ort und Gefühl." if _chosen("stil.ort", lage) else "Ein Vorschlag."


def typical_bpm(settings) -> float:
    from preset_manager import PRESETS
    return float(PRESETS.get(settings.style, {}).get("bpm", settings.bpm))


def tempo_choices(settings) -> dict:
    """{Schlüssel: BPM}: ruhiger, typisch für den Stil, treibender."""
    typical = typical_bpm(settings)
    return {"ruhiger": max(40, min(260, round(typical * 0.85))), "typisch": round(typical),
            "treibender": max(40, min(260, round(typical * 1.1)))}


def _tempi(lage: Lage) -> list:
    found = tempo_choices(lage.settings)
    out = [Antwort("ruhiger", "etwas ruhiger", f"{found['ruhiger']} BPM: mehr Platz für lange Töne", "slow_motion_video"),
           Antwort("typisch", f"typisch für {lage.settings.style}", f"{found['typisch']} BPM", "check_circle"),
           Antwort("treibender", "treibender", f"{found['treibender']} BPM: mehr Drive", "fast_forward")]
    if round(lage.settings.bpm) not in found.values():
        out.append(Antwort("so", "so lassen", f"{lage.settings.bpm:g} BPM, wie jetzt", "pause_circle"))
    return out


def _tempo(lage: Lage, key: str, own: str) -> Wirkung:
    bpm = lage.settings.bpm if key == "so" else tempo_choices(lage.settings)[key]
    return Wirkung(updates={"bpm": int(bpm)}, says=f"Tempo {bpm:g} BPM.")


def _farben(lage: Lage) -> list:
    return [Antwort("major", "hell und strahlend", "Dur: fröhlicher, offener", "light_mode"),
            Antwort("minor", "dunkel und sehnsüchtig", "Moll: trauriger, dramatischer", "dark_mode")]


def _farbe(lage: Lage, key: str, own: str) -> Wirkung:
    return Wirkung(updates={"scale": key}, says=f"{lage.settings.key} {'Dur' if key == 'major' else 'Moll'}.")


def _farbe_tipp(lage: Lage) -> tuple:
    feeling = _chosen("idee.gefuehl", lage)
    if feeling in FEELINGS:
        return FEELINGS[feeling][4], f"Passt zu „{FEELINGS[feeling][0]}“."
    scale = lage.settings.scale if lage.settings.scale in ("major", "minor") else "minor"
    return scale, f"So ist es für {lage.settings.style} typisch."


def _mischungen(lage: Lage) -> list:
    others = [st for st in style_shortlist(lage) if st != lage.settings.style][:3]
    return [Antwort("nein", "nein, nur ein Stil", "klar und eindeutig", "block")] + \
        [Antwort(st, f"etwas {st}", ws.STYLE_BLURBS.get(st, ""), "blender") for st in others]


def _mischung(lage: Lage, key: str, own: str) -> Wirkung:
    if key == "nein":
        return Wirkung(updates={"style_blend": False}, says="Nur ein Stil.")
    return Wirkung(updates={"style_blend": True, "blend_style": key, "blend_share": 0.25},
                   says=f"Ein Viertel {key} mischt mit.")


# ── Schritt 3: Aufbau ──────────────────────────────────────────────────────────────────────────────────────────────
LENGTHS = {"kurz": ("kurz", "Kurz", "für Shorts und TikTok", "timer"),
           "normal": ("normal", "Standard", "wie die meisten Songs", "music_note"),
           "lang": ("lang", "Lang", "mit Build-up, Drop und doppeltem Schluss-Refrain", "queue_music")}
STARTS = {"intro": ("mit einem Intro", "die Band spielt sich erst warm", "piano"),
          "gesang": ("gleich mit Gesang", "die erste Strophe beginnt sofort", "mic"),
          "refrain": ("mit dem Refrain", "das Beste gleich zuerst", "star")}
PEAKS = {"bridge": ("eine Bridge", "etwas Neues, bevor der Refrain zurückkommt", "Bridge", "alt_route"),
         "solo": ("ein Solo", "die Band spielt allein", "Solo", "music_note"),
         "drop": ("ein Drop", "elektronisch, ohne Gesang, mit Wumms", "Drop", "graphic_eq"),
         "ruhig": ("ein ruhiger Moment", "fast Stille, dann knallt der letzte Refrain", "Bridge", "nights_stay"),
         "nichts": ("nichts, gleich weiter", "direkt in den letzten Refrain", "", "skip_next")}
ENDS = {"outro": ("langsam ausklingen", "ein Outro der Band", "trending_down"),
        "doppelt": ("mit einem doppelten Refrain", "der Refrain noch einmal, dann Schluss", "replay"),
        "knapp": ("kurz und knapp", "Schluss direkt nach dem letzten Refrain", "stop_circle")}
PEAK_KINDS = ("Bridge", "Solo", "Drop", "Build-up")
QUIET_PEAK = 0.2              # so ruhig ist „ein ruhiger Moment“ (unter spannung.BREAKDOWN_BELOW)


def _view(settings, kinds: list):
    return settings.model_copy(update={"active_sections": list(kinds)})


def _compose(first: list, second: list) -> list:
    """order nach order: second zählt Stellen in dem Ablauf, den first ergibt."""
    return [first[x] if isinstance(x, int) else x for x in second]


def _kinds(settings, order: list) -> list:
    return [settings.active_sections[x] if isinstance(x, int) else x for x in order]


def start_order(kinds: list, choice: str) -> list:
    """order: der Anfang des Songs wie gewählt (Intro, gleich Gesang, Refrain zuerst)."""
    order = list(range(len(kinds)))
    cut = 0
    while cut < len(kinds) - 1 and kinds[cut] in ("Intro", "Build-up"):
        cut += 1
    if cut < len(kinds) - 1 and kinds[cut] == "Chorus" and "Verse" in kinds[cut + 1:] and kinds.count("Chorus") > 1:
        cut += 1                                    # ein Refrain vorneweg gehört zum Anfang
    head, rest = order[:cut], order[cut:]
    if choice == "intro":
        intro = next((i for i in head if kinds[i] == "Intro"), "Intro")
        return [intro] + rest
    if choice == "refrain":
        chorus = next((i for i in head if kinds[i] == "Chorus"),
                      next((i for i in rest if kinds[i] == "Chorus"), "Chorus"))
        return [chorus] + rest
    return rest


def _last_chorus(kinds: list) -> Optional[int]:
    """Wo der letzte Refrain-Block beginnt (zwei Refrains am Schluss zählen zusammen)."""
    if "Chorus" not in kinds:
        return None
    at = len(kinds) - 1 - kinds[::-1].index("Chorus")
    while at > 0 and kinds[at - 1] == "Chorus":
        at -= 1
    return at


def peak_order(kinds: list, choice: str) -> list:
    """order: was vor dem letzten Refrain passiert (Bridge, Solo, Drop, ruhiger Moment oder nichts)."""
    order = list(range(len(kinds)))
    at = _last_chorus(kinds)
    if at is None:
        at = len(kinds) - 1 if len(kinds) > 1 and kinds[-1] == "Outro" else len(kinds)
    cut = at
    while cut > 0 and kinds[cut - 1] in PEAK_KINDS:
        cut -= 1
    removed = order[cut:at]
    kind = PEAKS[choice][2]
    if not kind:
        return order[:cut] + order[at:]
    same = next((i for i in removed if kinds[i] == kind), kind)
    return order[:cut] + [same] + order[at:]


def end_order(kinds: list, choice: str) -> list:
    """order: wie der Song endet (Outro, doppelter Refrain oder gleich Schluss)."""
    order = list(range(len(kinds)))
    outro = None
    while len(order) > 1 and kinds[order[-1]] == "Outro":
        outro = order.pop()
    if len(order) > 2 and kinds[order[-1]] == "Chorus" and kinds[order[-2]] == "Chorus":
        order.pop()
    if choice == "outro":
        return order + [outro if outro is not None else "Outro"]
    if choice == "doppelt":
        last = order[-1] if order and kinds[order[-1]] == "Chorus" else "Chorus"
        return order + [last]
    return order


def structure_order(lage: Lage, changed: str = "", value: str = "") -> list:
    """order für werkstatt.rearranged aus allen Antworten zum Aufbau (changed: die Frage, die gerade value bekommt)."""
    settings = lage.settings

    def answer(key: str) -> str:
        return value if key == changed else _chosen(key, lage)

    order: list = list(range(len(settings.active_sections)))
    length = answer("aufbau.laenge")
    if length in LENGTHS:
        order = ws.from_template(settings, ws.STRUCTURES[LENGTHS[length][1]])
    for key, shape in (("aufbau.anfang", start_order), ("aufbau.hoehepunkt", peak_order), ("aufbau.ende", end_order)):
        choice = answer(key)
        if choice:
            order = _compose(order, shape(_kinds(settings, order), choice))
    return order


def _structure(lage: Lage, key: str, value: str, says: str) -> Wirkung:
    order = structure_order(lage, key, value)
    updates, notes = ws.rearranged(lage.settings, order, lage.meta.notes)
    answers = ws.carried(lage.settings, order, part_answers(lage.meta))
    meta = {"notes": notes, "antworten": {**general_answers(lage.meta), **flat_part_answers(answers)}}
    peak = value if key == "aufbau.hoehepunkt" else _chosen("aufbau.hoehepunkt", lage)
    view = _view(lage.settings, updates["active_sections"]).model_copy(update={"tension": updates["tension"]})
    at = _last_chorus(updates["active_sections"])
    before = ws.parts(view)[at - 1] if at else None
    if before is not None and before.kind == "Bridge":
        if peak == "ruhig":                         # die Bridge fast still: spannung macht daraus einen Breakdown
            updates["tension"] = spannung.draw(view, before.key, QUIET_PEAK)
            updates["tension_curve"] = True
        elif peak and abs(updates["tension"].get(before.key, -1) - QUIET_PEAK) < 0.01:
            updates["tension"] = {k: v for k, v in updates["tension"].items() if k != before.key}
    length = ws.clock(ws.duration(_view(lage.settings, updates["active_sections"])))
    return Wirkung(updates=updates, meta=meta, says=f"{says} Jetzt {len(updates['active_sections'])} Parts, etwa "
                                                    f"{length}.")


def _laengen(lage: Lage) -> list:
    out = []
    for key, (label, template, blurb, icon) in LENGTHS.items():
        kinds = _kinds(lage.settings, structure_order(lage, "aufbau.laenge", key))
        out.append(Antwort(key, f"{label}, etwa {ws.clock(ws.duration(_view(lage.settings, kinds)))}", blurb, icon))
    return out


def _laenge(lage: Lage, key: str, own: str) -> Wirkung:
    return _structure(lage, "aufbau.laenge", key, f"Länge: {LENGTHS[key][0]}.")


def _anfaenge(lage: Lage) -> list:
    return [Antwort(key, label, blurb, icon) for key, (label, blurb, icon) in STARTS.items()]


def _anfang(lage: Lage, key: str, own: str) -> Wirkung:
    return _structure(lage, "aufbau.anfang", key, f"Der Song beginnt {STARTS[key][0]}.")


def _hoehepunkte(lage: Lage) -> list:
    return [Antwort(key, label, blurb, icon) for key, (label, blurb, _, icon) in PEAKS.items()]


def _hoehepunkt(lage: Lage, key: str, own: str) -> Wirkung:
    return _structure(lage, "aufbau.hoehepunkt", key, f"Vor dem letzten Refrain: {PEAKS[key][0]}.")


def _hoehepunkt_tipp(lage: Lage) -> tuple:
    style = lage.settings.style
    if style in ("Future Bass", "Drum and Bass", "Hyperpop"):
        return "drop", f"{style} lebt vom Drop."
    if style in ("Rock", "Wafuu-Rock"):
        return "solo", "Ein Gitarrensolo gehört zum Rock."
    return "bridge", "Die Bridge macht den letzten Refrain stärker."


def _enden(lage: Lage) -> list:
    return [Antwort(key, label, blurb, icon) for key, (label, blurb, icon) in ENDS.items()]


def _ende(lage: Lage, key: str, own: str) -> Wirkung:
    return _structure(lage, "aufbau.ende", key, f"Der Song endet {ENDS[key][0]}.")


# ── Schritt 4: Part für Part ───────────────────────────────────────────────────────────────────────────────────────
ENERGIES = (("ganz_ruhig", "ganz ruhig", "fast nichts, viel Luft", 0.2, "bedtime"),
            ("ruhig", "ruhig und erzählend", "die Band hält sich zurück", 0.4, "chat_bubble"),
            ("steigend", "spannend, es baut sich auf", "mehr und mehr", 0.6, "trending_up"),
            ("kraeftig", "kräftig", "volle Band, das Schlagzeug treibt", 0.8, "graphic_eq"),
            ("voll", "volle Kraft", "alles, was geht", 1.0, "local_fire_department"))
LINEUP_BLURBS = {"stil": ("so, wie der Stil es vorsieht", "auto_awesome"),
                 "voll": ("alle Instrumente des Songs", "groups"),
                 "schlank": ("Bass, Schlagzeug und ein Akkordinstrument", "tune"),
                 "ohne_drums": ("alles außer Schlagzeug", "do_not_disturb_on"),
                 "begleitung": ("nur ein Akkordinstrument", "piano"),
                 "a_cappella": ("nur die Stimme", "mic")}
DUEL_NAMES = {"melody": "Melodie", "chords": "Akkorde", "drums": "Rhythmus"}


def _normal(lage: Lage) -> float:
    return dict(spannung.normals(lage.settings.active_sections, lage.settings.mood)).get(lage.part.key, 0.6)


def _energien(lage: Lage) -> list:
    return [Antwort(key, label, blurb, icon) for key, label, blurb, _, icon in ENERGIES]


def _energie(lage: Lage, key: str, own: str) -> Wirkung:
    label, value = next((label, value) for k, label, _, value, _ in ENERGIES if k == key)
    settings = lage.settings if lage.settings.tension_curve else lage.settings.model_copy(update={"tension": {}})
    updates = {"tension": spannung.draw(settings, lage.part.key, value), "tension_curve": True}
    return Wirkung(updates=updates, says=f"{lage.name}: {label}.")


def _energie_tipp(lage: Lage) -> tuple:
    normal = _normal(lage)
    key = min(ENERGIES, key=lambda e: abs(e[3] - normal))[0]
    return key, "So viel Energie hat dieser Part an dieser Stelle im Song gewöhnlich."


def _playing(lage: Lage) -> tuple:
    found = lage.analyse.part(lage.part.key) if lage.analyse is not None else None
    used = lage.analyse.used if lage.analyse is not None else \
        [i for i in INSTRUMENTS if lage.settings.channels[i].enabled]
    return (found.playing if found is not None else []), used


def _besetzungen(lage: Lage) -> list:
    return [Antwort(key, label, *LINEUP_BLURBS[key]) for key, label in ws.LINEUPS.items()
            if key != "a_cappella" or lage.part.sung]


def _besetzung(lage: Lage, key: str, own: str) -> Wirkung:
    playing, used = _playing(lage)
    chosen = ws.lineup(key, playing, used, lage.part.sung)
    return Wirkung(updates={"part_instruments": ws.with_instruments(lage.settings, lage.part.key, chosen)},
                   says=f"{lage.name}: {ws.LINEUPS[key]}.")


def _texte(lage: Lage) -> list:
    out = [Antwort("vorschlag", "Schlag mir einen Text vor",
                   f"aus dem Text-Baukasten: {textbaukasten.THEMES.get(lage.meta.theme, '')}, {lage.meta.text_mood}",
                   "edit_note")]
    if lage.part.occurrence > 1:
        first = ws.names(lage.settings).get(spannung.key(lage.part.kind, 1), "")
        out.append(Antwort("wie_erster", f"denselben Text wie {first}", "wie ein Refrain, der wiederkommt",
                           "content_copy"))
    out.append(Antwort("spaeter", "Später", "erst einmal ohne Text weiter", "schedule"))
    return out


def _text(lage: Lage, key: str, own: str) -> Wirkung:
    p, settings = lage.part, lage.settings
    if key == OWN:
        if not own.strip():
            raise ValueError("Schreib wenigstens eine Zeile.")
        updates = {"lyrics": ws.with_part_text(settings.lyrics, p.kind, p.occurrence, own.strip(),
                                               list(settings.active_sections))}
        if p.occurrence > 1:
            updates["numbered_lyrics"] = True
        return Wirkung(updates=updates, says=f"{lage.name} hat jetzt deinen Text.")
    if key == "vorschlag":
        updates, hook = ws.part_text_built(settings, lage.meta.theme, lage.meta.text_mood, lage.meta.hook, p)
        return Wirkung(updates=updates, meta={} if lage.meta.hook else {"hook": hook},
                       says=f"{lage.name} hat einen Text. Unter „Feinschliff“ kannst du ihn ändern.")
    if key == "wie_erster":
        return Wirkung(updates={"lyrics": ws.with_part_text(settings.lyrics, p.kind, p.occurrence, "")},
                       says=f"{lage.name} singt denselben Text wie beim ersten Mal.")
    return Wirkung(says="Den Text kannst du später schreiben.")


def _text_tipp(lage: Lage) -> tuple:
    if lage.part.occurrence > 1 and lage.part.kind == "Chorus":
        return "wie_erster", "Ein Refrain wirkt, wenn man ihn wiedererkennt."
    return "vorschlag", "Ein Anfang, den du danach ändern kannst."


def _first_of_kind(lage: Lage) -> bool:
    return lage.part.occurrence == 1


def _duel_answers(lage: Lage) -> list:
    return [Antwort("duell", "Fassungen vergleichen", "zwei hören, die bessere behalten, bis eine übrig ist",
                    "compare_arrows"),
            Antwort(KEEP, "So lassen", "die jetzige ist gut", "check")]


def _duel(lage: Lage, key: str, own: str) -> Wirkung:
    return Wirkung(says="Bleibt, wie es ist.") if key == KEEP else Wirkung()


def _duel_tipp(lage: Lage) -> tuple:
    return KEEP, "Die jetzige Fassung ist schon die, die der Song gewürfelt hat."


def _melody_when(lage: Lage) -> bool:
    p = lage.part
    return _first_of_kind(lage) and (p.sung or p.kind == "Solo") and \
        f"melody:{p.kind}" in ws.reroll_parts(lage.settings, p.kind)


def _chords_when(lage: Lage) -> bool:
    p = lage.part
    return _first_of_kind(lage) and ws.chord_bank(p.kind) == p.kind and \
        f"chords:{p.kind}" in ws.reroll_parts(lage.settings, p.kind)


def _drums_when(lage: Lage) -> bool:
    return _first_of_kind(lage) and f"drums:{lage.part.kind}" in ws.reroll_parts(lage.settings, lage.part.kind)


# ── Schritt 5: Gesang ──────────────────────────────────────────────────────────────────────────────────────────────
VOICE_COLORS = {"hell": ("hell und jung", "StyleShift +2", 2, "light_mode"),
                "natuerlich": ("natürlich", "so, wie die Stimme ist", 0, "face"),
                "dunkel": ("dunkler und reifer", "StyleShift −2", -2, "nights_stay")}


def _fit(singer: str, settings) -> tuple:
    try:
        from gui.panels import voice_fit_text
        return voice_fit_text(singer, settings.style, settings.bpm)
    except Exception:  # noqa: BLE001 – ohne Angaben zur Stimme geht die Frage trotzdem
        return "", True


def _stimmen(lage: Lage) -> list:
    singers = list(dict.fromkeys([lage.settings.singer, *lage.singers]))[:8]
    return [Antwort(name, name, _fit(name, lage.settings)[0], "record_voice_over") for name in singers]


def _stimme(lage: Lage, key: str, own: str) -> Wirkung:
    return Wirkung(updates={"singer": key}, says=f"Es singt {key}.")


def _stimme_tipp(lage: Lage) -> tuple:
    current = lage.settings.singer
    if _fit(current, lage.settings)[1]:
        return current, f"{current} passt zu {lage.settings.style}."
    other = next((n for n in lage.singers if _fit(n, lage.settings)[1]), current)
    return other, f"{other} passt besser zu {lage.settings.style} und dem Tempo."


def _klaenge(lage: Lage) -> list:
    return [Antwort(key, label, blurb, icon) for key, (label, blurb, _, icon) in VOICE_COLORS.items()]


def _klang(lage: Lage, key: str, own: str) -> Wirkung:
    label, _, shift, _ = VOICE_COLORS[key]
    return Wirkung(updates={"style_shift": shift}, says=f"Die Stimme klingt {label}.")


def _dynamiken(lage: Lage) -> list:
    return [Antwort("aufdrehen", "Strophe sanft, Refrain kräftig", "die Stimme dreht im Refrain auf", "trending_up"),
            Antwort("gleich", "überall gleich", "dieselbe Farbe im ganzen Song", "horizontal_rule")]


def _dynamik(lage: Lage, key: str, own: str) -> Wirkung:
    if key == "aufdrehen":
        return Wirkung(updates={"section_style": True, "verse_style_shift": -1, "chorus_style_shift": 1},
                       says="Im Refrain dreht die Stimme auf.")
    return Wirkung(updates={"section_style": False}, says="Die Stimme klingt überall gleich.")


def _choere(lage: Lage) -> list:
    return [Antwort("solo", "nur eine Stimme", "klar und nah", "person"),
            Antwort("zweite", "eine zweite Stimme im Refrain", "voller, wie im Studio", "people"),
            Antwort("chor", "zweite Stimme und Chor zum Schluss", "der letzte Refrain wird groß", "groups")]


def _chor(lage: Lage, key: str, own: str) -> Wirkung:
    harmonies, choir = {"solo": (False, False), "zweite": (True, False), "chor": (True, True)}[key]
    label = next(a.label for a in _choere(lage) if a.key == key)
    return Wirkung(updates={"harmonies": harmonies, "final_choir": choir}, says=f"Im Refrain: {label}.")


def _atmen_liste(lage: Lage) -> list:
    return [Antwort("ja", "ja, man hört sie atmen", "lebendig, wie gesungen", "air"),
            Antwort("nein", "nein, ganz sauber", "kein Atmen zwischen den Zeilen", "block")]


def _atmen(lage: Lage, key: str, own: str) -> Wirkung:
    return Wirkung(updates={"breaths": key == "ja"}, says="Man hört sie atmen." if key == "ja" else "Ohne Atmer.")


def _duette(lage: Lage) -> list:
    others = [n for n in lage.singers if n != lage.settings.singer][:5]
    return [Antwort("", "nein, eine Stimme reicht", "", "person")] + \
        [Antwort(n, f"mit {n}", _fit(n, lage.settings)[0], "people") for n in others]


def _duett(lage: Lage, key: str, own: str) -> Wirkung:
    return Wirkung(updates={"duet_singer": key}, says=f"Duett mit {key}." if key else "Kein Duett.")


# ── Schritt 6: Mix ─────────────────────────────────────────────────────────────────────────────────────────────────
def _preset_volume(settings, channel: str) -> float:
    from preset_manager import PRESETS
    preset = PRESETS.get(settings.style)
    found = preset["volumes"].get(channel) if preset else None
    return float(found if found is not None else settings.channels[channel].volume)


def _vorne_liste(lage: Lage) -> list:
    return [Antwort("stimme", "die Stimme", "der Gesang steht vorne", "mic"),
            Antwort("ausgewogen", "alles ausgewogen", "wie es für den Stil typisch ist", "balance"),
            Antwort("band", "die Band", "der Gesang mischt sich hinein", "speaker")]


def _vorne(lage: Lage, key: str, own: str) -> Wirkung:
    base = _preset_volume(lage.settings, "vocals")
    value = {"stimme": base + 0.2, "ausgewogen": base, "band": base - 0.25}[key]
    value = round(max(0.3, min(1.5, value)), 2)
    return Wirkung(updates={"volumes": {"vocals": value}}, says=f"Gesang auf {value:g}.")


def _bass_liste(lage: Lage) -> list:
    return [Antwort("dezent", "dezent", "weniger Bass und Schlagzeug", "volume_down"),
            Antwort("stil", "wie der Stil", "so, wie er klingen soll", "check_circle"),
            Antwort("kraeftig", "kräftig", "mehr Bass und Schlagzeug, mehr Bums", "volume_up")]


def _bass(lage: Lage, key: str, own: str) -> Wirkung:
    factor = {"dezent": (0.75, 0.8), "stil": (1.0, 1.0), "kraeftig": (1.25, 1.15)}[key]
    volumes = {ch: round(max(0.0, min(1.5, _preset_volume(lage.settings, ch) * f)), 2)
               for ch, f in zip(("bass", "drums"), factor)}
    return Wirkung(updates={"volumes": volumes}, says=f"Bass {volumes['bass']:g}, Schlagzeug {volumes['drums']:g}.")


PLATFORMS = {"youtube": (-14.0, "YouTube und Spotify", "die meisten hören dort", "smart_display"),
             "apple": (-16.0, "Apple Music", "etwas leiser, mehr Dynamik", "music_note"),
             "club": (-9.0, "laut wie im Club", "so laut wie möglich", "speaker"),
             "standard": (-12.0, "egal, Standard", "ein guter Mittelweg", "tune")}


def _plattformen(lage: Lage) -> list:
    return [Antwort(key, label, blurb, icon) for key, (_, label, blurb, icon) in PLATFORMS.items()]


def _plattform(lage: Lage, key: str, own: str) -> Wirkung:
    lufs = PLATFORMS[key][0]
    return Wirkung(updates={"master_lufs": lufs}, says=f"Lautheit {MASTER_TARGETS.get(lufs, f'{lufs:g} LUFS')}.")


# ── Der Katalog ────────────────────────────────────────────────────────────────────────────────────────────────────
def _fixed(key: str, reason: str) -> Callable:
    return lambda lage: (key, reason)


def _sung_text(lage: Lage) -> bool:
    return lage.part.sung and lage.part.kind in textbaukasten.ROLES


FRAGEN = (
    Frage("idee.thema", "idee", "Thema", "Worum soll dein Song gehen?",
          "Daraus baut der Text-Baukasten später die Zeilen, und der Refrain bekommt ein Wort, das wiederkommt.",
          _themen, _thema, _thema_tipp, free="Oder in eigenen Worten: worum geht es?"),
    Frage("idee.gefuehl", "idee", "Gefühl", "Wie soll man sich nach dem Song fühlen?",
          "Das stimmt den Text und die Musik: hell oder traurig, ruhig oder wild.",
          _gefuehle, _gefuehl, _gefuehl_tipp),
    Frage("idee.hook", "idee", "Titelwort", "Welches Wort soll im Refrain immer wiederkommen?",
          "Ein Wort, das man nach einmal Hören mitsingt. Es steht am Anfang und am Ende des Refrains.",
          _hooks, _hook, _hook_tipp, free="Eigenes Wort (japanisch)"),
    Frage("idee.titel", "idee", "Name", "Wie soll der Song heißen?",
          "Der Name steht über dem Text, im Video und im Dateinamen.",
          _titel_liste, _titel, _titel_tipp, free="Eigener Name"),
    Frage("stil.ort", "stil", "Ort", "Wo hörst du den Song am liebsten?",
          "Daraus suche ich die Stile heraus, die dazu passen.", _orte, _ort, _ort_tipp),
    Frage("stil.stil", "stil", "Stil", "Welcher Stil passt zu deinem Song?",
          "Der Stil bestimmt Band, Klang und Groove. Mit ▶ hörst du den Refrain in diesem Stil.",
          _stile, _stil, _stil_tipp, listen="chorus"),
    Frage("stil.tempo", "stil", "Tempo", "Wie schnell soll er sein?",
          "Langsamer heißt mehr Platz für lange Töne und Gefühl, schneller mehr Drive.",
          _tempi, _tempo, _fixed("typisch", "So klingt der Stil am natürlichsten."), listen="chorus"),
    Frage("stil.farbe", "stil", "Klangfarbe", "Eher hell oder dunkel?",
          "Dur klingt offen und fröhlich, Moll dramatisch und sehnsüchtig.",
          _farben, _farbe, _farbe_tipp, listen="chorus"),
    Frage("stil.mischen", "stil", "Mischung", "Soll ein zweiter Stil mitmischen?",
          "Ein Viertel eines anderen Stils gibt dem Song eine eigene Farbe.",
          _mischungen, _mischung, _fixed("nein", "Ein Stil ist am klarsten."), profi=True, listen="chorus"),
    Frage("aufbau.laenge", "aufbau", "Länge", "Wie lang soll der Song werden?",
          "Die Länge bestimmt, wie viele Strophen und Refrains es gibt.",
          _laengen, _laenge, _fixed("normal", "Die meisten Songs sind etwa so lang."), listen="song"),
    Frage("aufbau.anfang", "aufbau", "Anfang", "Wie soll der Song anfangen?",
          "Die ersten Sekunden entscheiden, ob jemand weiterhört.",
          _anfaenge, _anfang, _fixed("intro", "Ein kurzes Intro zeigt gleich den Klang des Songs."), listen="song"),
    Frage("aufbau.hoehepunkt", "aufbau", "Vor dem Schluss", "Was soll vor dem letzten Refrain passieren?",
          "Etwas anderes vor dem letzten Refrain macht ihn zum Höhepunkt.",
          _hoehepunkte, _hoehepunkt, _hoehepunkt_tipp, listen="song"),
    Frage("aufbau.ende", "aufbau", "Ende", "Wie soll er enden?",
          "Ausklingen lassen oder mit einem Knall aufhören.",
          _enden, _ende, _fixed("outro", "Ein Outro lässt den Song sanft ausklingen."), listen="song"),
    Frage("part.gefuehl", "parts", "Gefühl", "Wie soll sich {part} anfühlen?",
          "Davon hängen Schlagzeug, Fills und wie voll die Band spielt ab.",
          _energien, _energie, _energie_tipp, listen="part"),
    Frage("part.besetzung", "parts", "Besetzung", "Wer soll in {part} spielen?",
          "Weniger Instrumente lassen der Stimme Platz, mehr machen den Part groß.",
          _besetzungen, _besetzung, _fixed("stil", "Der Stil weiß meistens, wer wo spielt."), listen="part"),
    Frage("part.text", "parts", "Text", "Was soll in {part} gesungen werden?",
          "Ein Vorschlag aus dem Text-Baukasten passt zu Thema, Gefühl und der Länge der Melodie.",
          _texte, _text, _text_tipp, when=_sung_text, free="Oder schreib selbst (japanisch, eine Zeile pro Phrase, "
                                                            "darunter „> Übersetzung“)", free_lines=True),
    Frage("part.melodie", "parts", "Melodie", "Welche Melodie gefällt dir besser?",
          "Du hörst zwei Fassungen und behältst die bessere, bis eine übrig ist. Sie gilt für alle Parts dieser Art.",
          _duel_answers, _duel, _duel_tipp, when=_melody_when, duel="melody"),
    Frage("part.akkorde", "parts", "Akkorde", "Welche Akkorde gefallen dir besser?",
          "Wie bei der Melodie: zwei hören, die bessere behalten. Sie gelten für alle Parts dieser Art.",
          _duel_answers, _duel, _duel_tipp, when=_chords_when, duel="chords"),
    Frage("part.rhythmus", "parts", "Rhythmus", "Welcher Schlagzeug-Rhythmus gefällt dir besser?",
          "Zwei Rhythmen hören, den besseren behalten.",
          _duel_answers, _duel, _duel_tipp, when=_drums_when, profi=True, duel="drums"),
    Frage("gesang.stimme", "gesang", "Stimme", "Wer soll singen?",
          "Jede Stimme hat ihren Umfang und ihr Lieblingstempo; „passt“ heißt: zu Stil und Tempo.",
          _stimmen, _stimme, _stimme_tipp),
    Frage("gesang.klang", "gesang", "Stimmfarbe", "Wie soll die Stimme klingen?",
          "Heller klingt jünger und strahlender, dunkler reifer und wärmer.",
          _klaenge, _klang, _fixed("natuerlich", "So klingt die Stimme am natürlichsten.")),
    Frage("gesang.dynamik", "gesang", "Refrain", "Soll die Stimme im Refrain aufdrehen?",
          "Eine sanfte Strophe macht den Refrain größer.",
          _dynamiken, _dynamik, _fixed("aufdrehen", "So klingen die meisten Vocaloid-Songs.")),
    Frage("gesang.chor", "gesang", "Stimmen", "Wie viele Stimmen sollen im Refrain singen?",
          "Eine zweite Stimme und ein Chor machen den Refrain voller.",
          _choere, _chor, _fixed("chor", "So wird der letzte Refrain zum Höhepunkt.")),
    Frage("gesang.atmen", "gesang", "Atmen", "Soll man die Stimme atmen hören?",
          "Leises Einatmen vor den Zeilen klingt lebendiger.",
          _atmen_liste, _atmen, _fixed("ja", "Es klingt wie gesungen."), profi=True),
    Frage("gesang.duett", "gesang", "Duett", "Soll eine zweite Stimme im Duett singen?",
          "Im Duett singen zwei Stimmen abwechselnd und zusammen.",
          _duette, _duett, _fixed("", "Eine Stimme ist am klarsten."), profi=True,
          when=lambda lage: len(lage.singers) > 1),
    Frage("mix.vorne", "mix", "Vorne", "Was soll man am deutlichsten hören?",
          "Die Lautstärke des Gesangs gegenüber der Band.",
          _vorne_liste, _vorne, _fixed("stimme", "Bei einem Vocaloid-Song hört man die Stimme gern vorne."),
          listen="chorus"),
    Frage("mix.bass", "mix", "Bass", "Wie viel Bass und Bums?",
          "Bass und Schlagzeug zusammen: dezent, wie der Stil oder kräftig.",
          _bass_liste, _bass, _fixed("stil", "So soll der Stil klingen."), listen="chorus"),
    Frage("mix.wo", "mix", "Lautheit", "Wo soll der Song laufen?",
          "Jede Plattform macht Songs gleich laut; so klingt er dort, wie er soll.",
          _plattformen, _plattform, _fixed("youtube", "Dort hören die meisten.")),
)
BY_KEY = {f.key: f for f in FRAGEN}
STEPS_WITH_QUESTIONS = tuple(dict.fromkeys(f.step for f in FRAGEN))


# ── Fragen stellen und beantworten ─────────────────────────────────────────────────────────────────────────────────
def fragen(step: str, lage: Lage, profi: bool = False) -> list:
    """Die Fragen eines Schritts, die hier gelten; im Schritt „Part für Part“ die zum Part in lage."""
    if step == "parts" and lage.part is None:
        return []
    return [f for f in FRAGEN if f.step == step and (profi or not f.profi) and f.when(lage)]


def answered(frage: Frage, lage: Lage) -> Optional[dict]:
    """{„key“, „label“} der Antwort auf diese Frage, None, wenn sie noch offen ist."""
    return _answer(frage.key, lage)


def first_open(questions: list, lage: Lage) -> int:
    """Stelle der ersten offenen Frage; len(questions), wenn alle beantwortet sind."""
    return next((n for n, f in enumerate(questions) if answered(f, lage) is None), len(questions))


def label_of(frage: Frage, lage: Lage, key: str, own: str = "") -> str:
    if key == OWN:
        text = " ".join(own.split())
        return text if len(text) <= 60 else text[:57] + "…"
    return next((a.label for a in frage.answers(lage) if a.key == key), key)


def beantworten(frage: Frage, lage: Lage, key: str, own: str = "", updates: Optional[dict] = None,
                label: str = "") -> Wirkung:
    """Was die Antwort key (OWN: own) einstellt, samt Eintrag in Werkstatt.antworten. updates: was dazukommt (die
    Fassung, die ein Duell gewonnen hat). ValueError, wenn die eigene Antwort nicht geht."""
    found = frage.apply(lage, key, own)
    record = {"key": key, "label": label or label_of(frage, lage, key, own)}
    answers = dict(found.meta.get("antworten", lage.meta.antworten))
    answers[record_key(frage.key, lage)] = record
    found.meta = {**found.meta, "antworten": answers}
    if updates:
        found.updates = {**found.updates, **updates}
    return found


def entscheide(frage: Frage, lage: Lage) -> tuple:
    """(Schlüssel, Grund) der Antwort, die die Werkstatt empfiehlt; eine, die es gibt."""
    key, reason = frage.recommend(lage)
    keys = [a.key for a in frage.answers(lage)]
    if key not in keys and keys:
        key = keys[0]
    return key, reason


def einsetzen(target: SongSettings, updates: dict) -> None:
    """Die Wirkung in die Einstellungen der Seite schreiben (dasselbe Objekt, die Tabs sehen es gleich)."""
    for name, value in updates.items():
        if name == "volumes":
            for ch, volume in value.items():
                if ch in target.channels:
                    target.channels[ch].volume = volume
        else:
            setattr(target, name, value)


def vorschau(settings: SongSettings, wirkung: Wirkung) -> SongSettings:
    """Eine Kopie der Einstellungen mit der Wirkung, zum Anhören, bevor man sich entscheidet."""
    copy = settings.model_copy(deep=True)
    einsetzen(copy, wirkung.updates)
    return copy


def listen_key(frage: Frage, lage: Lage) -> Optional[str]:
    """Welcher Part nach der Antwort zum Anhören passt; None: der ganze Song."""
    if frage.listen == "part" and lage.part is not None:
        return lage.part.key
    if frage.listen == "chorus" and "Chorus" in lage.settings.active_sections:
        return "Chorus#1"
    return None


def general_answers(meta) -> dict:
    return {k: v for k, v in meta.antworten.items() if "/" not in k}


def part_answers(meta) -> dict:
    """{„Verse#1“: {„part.gefuehl“: {…}}} aus den Antworten."""
    out: dict = {}
    for k, v in meta.antworten.items():
        if "/" in k:
            key, _, question = k.partition("/")
            out.setdefault(key, {})[question] = v
    return out


def flat_part_answers(data: dict) -> dict:
    return {f"{key}/{question}": v for key, found in data.items() for question, v in found.items()}


def after_rebuild(settings, order: list, meta) -> dict:
    """Werkstatt.antworten nach einem Umbau von Hand: die Antworten je Part bleiben bei ihrem Part."""
    return {**general_answers(meta), **flat_part_answers(ws.carried(settings, order, part_answers(meta)))}


def after_fresh(meta) -> dict:
    """Werkstatt.antworten nach „Neu anfangen“: Stil, Gesang und Mix bleiben, wie sie sind; der Rest ist neu."""
    return {k: v for k, v in general_answers(meta).items() if k.split(".")[0] in ("stil", "gesang", "mix")}


def fortschritt(settings, meta, singers: tuple = (), profi: bool = False, analyse=None) -> tuple:
    """(beantwortet, alle) Fragen im ganzen Song, die zu den Parts eingeschlossen."""
    done = total = 0
    for step in STEPS_WITH_QUESTIONS:
        lagen = [Lage(settings, meta, p, analyse, singers) for p in ws.parts(settings)] if step == "parts" else \
            [Lage(settings, meta, None, analyse, singers)]
        for lage in lagen:
            for f in fragen(step, lage, profi):
                total += 1
                done += answered(f, lage) is not None
    return done, total


def next_open(settings, meta, singers: tuple = (), profi: bool = False, analyse=None) -> Optional[tuple]:
    """(Schritt, Part-Index oder None) der nächsten offenen Frage im Song; None, wenn alles beantwortet ist."""
    for step in STEPS_WITH_QUESTIONS:
        if step == "parts":
            for p in ws.parts(settings):
                lage = Lage(settings, meta, p, analyse, singers)
                if first_open(fragen(step, lage, profi), lage) < len(fragen(step, lage, profi)):
                    return step, p.index
            continue
        lage = Lage(settings, meta, None, analyse, singers)
        questions = fragen(step, lage, profi)
        if first_open(questions, lage) < len(questions):
            return step, None
    return None


def steckbrief(settings, meta) -> list:
    """[(Name, Wert, Schritt)] für den Steckbrief über der Werkstatt."""
    from gui.labels import SCALES
    feeling = meta.antworten.get("idee.gefuehl", {}).get("label") or meta.text_mood
    return [("Name", ws.title_of(settings.lyrics) or "noch offen", "idee"),
            ("Thema", textbaukasten.THEMES.get(meta.theme, meta.theme), "idee"),
            ("Gefühl", feeling, "idee"),
            ("Stil", settings.style, "stil"),
            ("Tempo", f"{settings.bpm:g} BPM", "stil"),
            ("Tonart", f"{settings.key} {SCALES.get(settings.scale, settings.scale)}", "stil"),
            ("Länge", f"{len(settings.active_sections)} Parts, {ws.clock(ws.duration(settings))}", "aufbau"),
            ("Stimme", settings.singer, "gesang")]


def zusammenfassung(step: str, lage: Lage, profi: bool = False) -> list:
    """[(Frage, Antwort oder None)] eines Schritts für die Übersicht nach der letzten Frage."""
    return [(f, answered(f, lage)) for f in fragen(step, lage, profi)]


# ── Duell: zwei Fassungen hören, die bessere bleibt ────────────────────────────────────────────────────────────────
@dataclass
class Duell:
    """Die Fassungen treten nacheinander gegen die bisher beste an: jetzt gegen A, die bessere gegen B …"""
    labels: list
    champion: str = ""
    round: int = 1

    def __post_init__(self):
        if not self.champion and self.labels:
            self.champion = self.labels[0]

    @property
    def rounds(self) -> int:
        return max(0, len(self.labels) - 1)

    @property
    def done(self) -> bool:
        return self.round > self.rounds

    def pair(self) -> Optional[tuple]:
        return None if self.done else (self.champion, self.labels[self.round])

    def pick(self, label: str) -> None:
        pair = self.pair()
        if pair is None or label not in pair:
            raise ValueError(f"{label} ist in dieser Runde nicht dabei.")
        self.champion = label
        self.round += 1
