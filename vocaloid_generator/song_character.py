# song_character.py – Jeder Song bekommt ein eigenes Gesicht (1.4.0)
#
# Zwei Songs im selben Stil hatten bis 1.3 dieselben Klänge, dieselben Grooves und dieselben Spielweisen; nur die Töne
# waren andere. Jetzt würfelt jeder Song aus seinem Seed, innerhalb dessen, was zum Stil passt: den Klang von Klavier,
# Gitarre, Lead, Glocken und Gegenstimme, die eigenen Synth-Stimmen, den Groove von Strophe und Refrain, die
# Spielweise von Bass, Klavier und Gitarre, wie das Intro beginnt (volle Band, leise, Schlagzeug und Bass, nur die
# Hook) und wie der Song endet (Schlussakkord klingt aus, harter Stopp, wird leiser). Was gewürfelt wurde, steht im
# Protokoll („Charakter: …“).
import logging
import random
from dataclasses import dataclass, field, replace

log = logging.getLogger(__name__)

# Klänge (General MIDI), die im Stil passen; der erste ist der des Stils
PROGRAMS = {
    # J-Pop Energy ist die Anison-Band (verzerrte Gitarren, Streicher), Idol-Pop der Tanz-Pop (cleane Gitarre, Bläser)
    "J-Pop Energy": {"piano": [0, 1], "guitar": [29, 30], "bells": [9, 10], "counter": [48, 40, 73],
                     "brass": [61, 62]},
    "Dark Vocaloid": {"piano": [0, 6, 1], "guitar": [30, 29], "melody": [30, 29, 40, 6], "bells": [10, 14, 8],
                      "counter": [40, 42, 71], "strings": [48, 49]},
    "Kawaii Chiptune": {"piano": [8, 11, 4], "bells": [9, 8, 13], "brass": [62, 61]},
    "Rock": {"guitar": [30, 29], "melody": [29, 30], "counter": [29, 30]},
    "Ballade": {"piano": [0, 1], "guitar": [25, 24], "melody": [73, 71, 68, 40, 0], "bells": [8, 10, 11],
                "counter": [42, 40, 73, 71], "strings": [49, 48]},
    "City Pop": {"piano": [5, 4, 2], "guitar": [27, 28], "melody": [65, 66, 56, 11], "bells": [11, 8],
                 "counter": [66, 65, 56, 11], "brass": [61, 56, 62]},
    "Future Bass": {"piano": [0, 4], "bells": [9, 8, 10]},
    "Drum and Bass": {"piano": [4, 5, 0], "melody": [81, 11, 89], "counter": [73, 11, 4], "bells": [11, 9]},
    "Lo-Fi": {"piano": [4, 0, 5], "guitar": [26, 24, 27], "melody": [11, 4, 26, 73], "counter": [73, 65, 26],
              "bells": [11, 10]},
    "Idol-Pop": {"piano": [1, 4, 5], "guitar": [27, 28], "bells": [9, 8, 13], "counter": [61, 56, 62],
                 "brass": [61, 62]},
    # Koto oder Harfe als Zupfinstrument, Shakuhachi oder Flöte als Lead, Shamisen oder Koto antwortet
    "Wafuu-Rock": {"piano": [107, 46], "melody": [77, 73, 106], "counter": [106, 107, 77], "bells": [107, 108]},
    "Electro-Swing": {"piano": [0, 3], "melody": [56, 59, 66, 71], "counter": [66, 65, 71, 56], "brass": [61, 56]},
    "Hyperpop": {"piano": [8, 10, 4], "bells": [9, 10, 13], "guitar": [30, 29]},
}
# Eigene Synth-Stimmen (synth_engine.VOICES) je Unterspur: {Instrument: {Unterspur: [Stimmen]}}
VOICES = {
    "J-Pop Energy": {"synth": {"": ["pluck", "chip"], "saw": ["supersaw", "fb_chord"]},
                     "melody": {"": ["lead", "pluck", "chip"]}},
    "Kawaii Chiptune": {"synth": {"saw": ["supersaw", "fb_chord"]}},
    "Future Bass": {"synth": {"": ["pluck", "chip"], "saw": ["fb_chord", "supersaw"]}, "bass": {"": ["sub", "reese"]},
                    "melody": {"": ["lead", "pluck"]}},
    "Drum and Bass": {"bass": {"": ["reese", "sub"]}, "synth": {"": ["pluck", "chip"]}},
    "Idol-Pop": {"synth": {"": ["pluck", "chip"], "saw": ["supersaw", "fb_chord"]}, "melody": {"": ["lead", "chip"]}},
    "Hyperpop": {"synth": {"": ["chip", "pluck"], "saw": ["supersaw", "fb_chord"]}, "bass": {"": ["reese", "sub"]},
                 "melody": {"": ["chip", "lead"]}},
}
# Grooves (drums.GROOVES), die im Stil passen: {Sektion: [Grooves]}
GROOVES = {
    "J-Pop Energy": {"Verse": ["pop_verse", "rock_verse", "tom_verse"],
                     "Chorus": ["pop_chorus", "rock_chorus", "two_beat"]},
    "Dark Vocaloid": {"Verse": ["rock_verse", "pop_verse", "tom_verse"],
                      "Chorus": ["double_kick", "rock_chorus", "four_floor"]},
    "Kawaii Chiptune": {"Verse": ["edm_verse", "idol_verse", "pop_verse"],
                        "Chorus": ["four_floor", "pop_chorus", "disco"]},
    "Rock": {"Verse": ["rock_verse", "tom_verse", "pop_verse"], "Chorus": ["rock_chorus", "two_beat", "double_kick"]},
    "Ballade": {"Verse": ["ballad_light", "lofi_light"], "Chorus": ["ballad", "halftime"]},
    "City Pop": {"Verse": ["citypop", "disco"], "Chorus": ["citypop", "disco", "pop_chorus"]},
    "Future Bass": {"Verse": ["fb_verse", "halftime"], "Chorus": ["fb_chorus", "four_floor"]},
    "Drum and Bass": {"Verse": ["dnb_verse", "halftime"]},
    "Lo-Fi": {"Verse": ["lofi", "lofi_light"]},
    "Idol-Pop": {"Verse": ["idol_verse", "edm_verse"], "Chorus": ["four_floor", "disco"]},
    "Wafuu-Rock": {"Verse": ["rock_verse", "tom_verse"], "Chorus": ["rock_chorus", "two_beat", "double_kick"]},
    "Electro-Swing": {"Verse": ["swing_verse", "swing_floor"], "Chorus": ["swing_floor", "disco"]},
    "Hyperpop": {"Verse": ["hyper_verse", "fb_verse"], "Chorus": ["hyper", "four_floor"]},
}
# Spielweisen (parts.PARTS): {Sektion: {Instrument: [Spielweisen]}}; nur wo der Stil das Instrument schon spielt
PATTERNS = {
    "J-Pop Energy": {"Verse": {"bass": ["sync", "driving", "octaves"], "piano": ["arpeggio", "stabs", "chords"],
                               "guitar": ["palm_mute", "cutting", "chill_riff"]},
                     "Chorus": {"bass": ["driving", "octaves", "sync"], "piano": ["eighths", "chords", "stabs"],
                                "guitar": ["strummed", "power_chords"]}},
    "Dark Vocaloid": {"Verse": {"bass": ["sync", "driving"], "piano": ["arpeggio16", "arpeggio", "stabs"],
                                "guitar": ["palm_mute", "chill_riff"]},
                      "Chorus": {"bass": ["driving", "octaves"], "piano": ["arpeggio16", "chords"]}},
    "Kawaii Chiptune": {"Verse": {"bass": ["sub_pulse", "octaves", "sync"], "piano": ["stabs", "eighths", "arpeggio"]},
                        "Chorus": {"bass": ["wobble", "octaves", "sub_pulse"], "piano": ["eighths", "stabs"]}},
    "Rock": {"Verse": {"bass": ["driving", "sync", "root"], "guitar": ["palm_mute", "chill_riff", "strummed"]},
             "Chorus": {"bass": ["driving", "octaves"], "guitar": ["power_chords", "strummed"]}},
    "Ballade": {"Verse": {"piano": ["ballad_arp", "arpeggio", "chords"]},
                "Chorus": {"piano": ["chords", "ballad_arp"]}},
    "City Pop": {"Verse": {"bass": ["sync", "octaves", "lazy"], "guitar": ["cutting", "chill_riff"]},
                 "Chorus": {"bass": ["octaves", "sync"]}},
    "Future Bass": {"Verse": {"bass": ["root", "sync"], "piano": ["chords", "arpeggio"]},
                    "Chorus": {"bass": ["sync", "root"]}},
    "Drum and Bass": {"Verse": {"piano": ["arpeggio", "chords", "jazz_ch"]}},
    "Lo-Fi": {"Verse": {"bass": ["lazy", "root"], "piano": ["jazz_ch", "ballad_arp"]}},
    "Idol-Pop": {"Verse": {"bass": ["sync", "octaves", "driving"], "piano": ["stabs", "eighths", "arpeggio"],
                           "guitar": ["cutting", "palm_mute", "strummed"]},
                 "Chorus": {"bass": ["driving", "octaves"], "piano": ["eighths", "stabs", "chords"],
                            "guitar": ["strummed", "cutting"]}},
}
# 1.5.0 (C1, style_dna.split): J-Pop Energy würfelt nur noch Rock-Grooves und Gitarren der Band, Idol-Pop
# Synth-Bläser und Disco-Oktaven im Refrain
SPLIT = {
    "J-Pop Energy": {"programs": {"melody": [30, 29]}, "voices": {"melody": None},
                     "grooves": {"Verse": ["rock_verse", "tom_verse"], "Chorus": ["rock_chorus", "two_beat"]},
                     "patterns": {"Verse": {"guitar": ["riff", "palm_mute", "chill_riff"]},
                                  "Chorus": {"guitar": ["power_chords"]}}},
    "Idol-Pop": {"programs": {"brass": [62, 63]}, "patterns": {"Chorus": {"bass": ["octaves"]}}},
}
# 1.12.0 (sound_variety): mehr, was jeder Song würfelt. Bis 1.11 waren Bass-Klang und Schlagzeug-Kit je Stil fest, drei
# Stile würfelten gar keine Spielweisen, und alle anderen nur Bass, Klavier und Gitarre in Strophe und Refrain.
# Klänge (General MIDI) je Instrument, zusätzlich zu PROGRAMS; der Bass ist neu
MORE_PROGRAMS = {
    "J-Pop Energy": {"bass": [33, 34, 38], "strings": [48, 49]},
    "Dark Vocaloid": {"bass": [34, 33, 38]},
    "Kawaii Chiptune": {"bass": [38, 39], "strings": [50, 48]},
    "Rock": {"bass": [34, 33, 35], "piano": [0, 18, 4]},
    "Ballade": {"bass": [33, 35, 32]},
    "City Pop": {"bass": [33, 36, 35]},
    "Future Bass": {"strings": [49, 48]},
    "Drum and Bass": {"strings": [49, 48]},
    "Lo-Fi": {"bass": [33, 32, 35]},
    "Idol-Pop": {"bass": [33, 38, 36]},
    "Wafuu-Rock": {"bass": [34, 33], "guitar": [30, 29]},
    "Electro-Swing": {"bass": [32, 33], "piano": [0, 3, 4]},
    "Hyperpop": {"strings": [50, 48]},
}
# Schlagzeug-Kits (Preset in Bank 128) je Stil: 0 Standard, 8 Room, 16 Power, 24 Electronic, 25 TR-808, 32 Jazz,
# 40 Brush. Mit dem echten Schlagzeug spielt das DRS Kit Standard und Jazz, Room und Power die AVL-Kits (drum_kit.py)
KITS = {
    "J-Pop Energy": [0, 16, 8], "Dark Vocaloid": [16, 0, 8], "Kawaii Chiptune": [25, 24, 0], "Rock": [16, 8, 0],
    "Ballade": [8, 0, 40, 32], "City Pop": [0, 8, 32], "Drum and Bass": [8, 0, 24], "Lo-Fi": [0, 32, 40, 8],
    "Idol-Pop": [0, 8, 24], "Wafuu-Rock": [16, 8, 0], "Electro-Swing": [0, 32, 8],
}
# Drum-Machine je Stil (nur Stile, die schon eine spielen)
MACHINES = {"Hyperpop": ["808", "909"]}
# Spielweisen je Sektion, zusätzlich zu PATTERNS (nur, wo der Stil das Instrument dort schon spielt)
MORE_PATTERNS = {
    "J-Pop Energy": {"PreChorus": {"bass": ["driving", "octaves", "sync"], "piano": ["stabs", "eighths", "arpeggio16"],
                                   "strings": ["legato", "staccato", "build"]},
                     "Chorus": {"bells": ["sparkle", "sparkle16", "accents"],
                                "perc": ["claps", "tambourine", "claps+shaker"]},
                     "Bridge": {"piano": ["arpeggio", "ballad_arp", "chords"], "strings": ["legato", "pizzicato"],
                                "bells": ["music_box", "accents"]}},
    "Dark Vocaloid": {"Verse": {"guitar": ["riff"]},
                      "PreChorus": {"strings": ["staccato", "pizzicato", "build"], "piano": ["stabs", "arpeggio16"]},
                      "Chorus": {"strings": ["legato", "staccato"], "guitar": ["power_chords", "strummed"]},
                      "Bridge": {"piano": ["arpeggio", "ballad_arp"], "bells": ["music_box", "accents"]}},
    "Kawaii Chiptune": {"PreChorus": {"piano": ["stabs", "eighths"], "bass": ["sub_pulse", "octaves"]},
                        "Chorus": {"bells": ["sparkle16", "sparkle", "accents"], "brass": ["stabs", "accents"]},
                        "Bridge": {"piano": ["arpeggio", "chords"], "bass": ["root", "sub_pulse"]}},
    "Rock": {"PreChorus": {"bass": ["driving", "octaves"], "guitar": ["strummed", "power_chords", "palm_mute"]},
             "Bridge": {"guitar": ["chill_riff", "strummed", "riff"], "bass": ["root", "sync"]}},
    "Ballade": {"Verse": {"bass": ["root", "lazy"]},
                "PreChorus": {"piano": ["ballad_arp", "arpeggio", "chords"],
                              "strings": ["legato+harp", "legato", "pizzicato"]},
                "Chorus": {"strings": ["legato", "legato+harp"], "bells": ["accents", "music_box"],
                           "guitar": ["chill_riff", "strummed"]},
                "Bridge": {"piano": ["ballad_arp", "chords"],
                           "strings": ["legato+harp+timpani", "legato+timpani", "legato"]}},
    "City Pop": {"Verse": {"piano": ["jazz_ch", "stabs", "chords"]},
                 "PreChorus": {"bass": ["sync", "octaves"], "strings": ["legato", "pizzicato"]},
                 "Chorus": {"piano": ["jazz_ch", "stabs", "eighths"], "brass": ["stabs", "accents"],
                            "perc": ["congas", "shaker", "tambourine"]},
                 "Bridge": {"bass": ["lazy", "root", "walking"], "piano": ["jazz_ch", "ballad_arp"]}},
    "Future Bass": {"PreChorus": {"bass": ["root", "sync"], "strings": ["build", "legato"]},
                    "Chorus": {"bells": ["sparkle", "sparkle16", "accents"], "perc": ["claps", "claps+shaker"]},
                    "Bridge": {"piano": ["chords", "arpeggio", "ballad_arp"], "bells": ["music_box", "accents"]}},
    "Drum and Bass": {"Verse": {"bass": ["rolling", "sync", "root"]},
                      "PreChorus": {"piano": ["arpeggio16", "arpeggio"], "strings": ["legato", "build"]},
                      "Chorus": {"bass": ["rolling", "octaves"], "piano": ["stabs", "chords", "arpeggio16"],
                                 "strings": ["legato", "staccato"]},
                      "Bridge": {"piano": ["arpeggio", "ballad_arp", "jazz_ch"]}},
    "Lo-Fi": {"PreChorus": {"bass": ["lazy", "root"]},
              "Chorus": {"bass": ["lazy", "root", "walking"], "piano": ["jazz_ch", "ballad_arp", "chords"],
                         "guitar": ["chill_riff", "cutting"], "bells": ["accents", "music_box"]},
              "Bridge": {"piano": ["ballad_arp", "jazz_ch"]}},
    "Idol-Pop": {"PreChorus": {"bass": ["driving", "octaves"], "piano": ["eighths", "stabs"],
                               "strings": ["build", "legato"]},
                 "Chorus": {"perc": ["claps+tambourine", "claps", "tambourine"], "bells": ["sparkle", "sparkle16"]},
                 "Bridge": {"piano": ["arpeggio", "chords"], "strings": ["legato", "pizzicato"]}},
    "Wafuu-Rock": {"Verse": {"bass": ["sync", "driving"], "guitar": ["palm_mute", "riff", "chill_riff"],
                             "piano": ["arpeggio", "arpeggio16"]},
                   "PreChorus": {"strings": ["staccato", "pizzicato", "legato"], "guitar": ["strummed", "power_chords"]},
                   "Chorus": {"bass": ["driving", "octaves"], "guitar": ["power_chords", "strummed"],
                              "piano": ["arpeggio16", "arpeggio"]},
                   "Bridge": {"piano": ["ballad_arp", "arpeggio"]}},
    "Electro-Swing": {"Verse": {"piano": ["stabs", "jazz_ch", "eighths"], "guitar": ["cutting", "chill_riff"]},
                      "PreChorus": {"strings": ["pizzicato", "staccato"], "brass": ["stabs", "accents"]},
                      "Chorus": {"piano": ["stabs", "eighths", "jazz_ch"], "brass": ["stabs", "accents", "horns"],
                                 "perc": ["claps", "tambourine"]},
                      "Bridge": {"strings": ["pizzicato", "legato"], "piano": ["jazz_ch", "stabs"]}},
    "Hyperpop": {"Verse": {"bass": ["sub_pulse", "octaves", "wobble"], "piano": ["stabs", "eighths"]},
                 "PreChorus": {"bass": ["sub_pulse", "octaves"], "bells": ["sparkle16", "accents"]},
                 "Chorus": {"bass": ["wobble", "octaves"], "guitar": ["power_chords", "strummed"],
                            "bells": ["sparkle16", "sparkle"]},
                 "Bridge": {"piano": ["chords", "arpeggio"]}},
}
# Grooves je Sektion, zusätzlich zu GROOVES
MORE_GROOVES = {
    "J-Pop Energy": {"PreChorus": ["pop_pre", "rock_verse", "tom_verse"], "Bridge": ["halftime", "pop_verse"]},
    "Dark Vocaloid": {"PreChorus": ["pop_pre", "tom_verse", "rock_verse"], "Bridge": ["halftime", "tom_verse"]},
    "Kawaii Chiptune": {"PreChorus": ["build", "idol_verse", "edm_verse"]},
    "Rock": {"PreChorus": ["pop_pre", "tom_verse"], "Bridge": ["halftime", "tom_verse"]},
    "City Pop": {"PreChorus": ["citypop", "disco"], "Bridge": ["halftime", "citypop"]},
    "Idol-Pop": {"PreChorus": ["pop_pre", "idol_verse"], "Bridge": ["halftime", "idol_verse"]},
    "Wafuu-Rock": {"PreChorus": ["tom_verse", "pop_pre"], "Bridge": ["halftime", "tom_verse"]},
    "Electro-Swing": {"Bridge": ["swing_verse", "halftime"]},
    "Hyperpop": {"PreChorus": ["hyper_verse", "build"]},
}
# Wie das Intro beginnt und wie der Song endet, mit Gewichten je Stil
INTROS = ("full", "quiet", "drums", "hook")
ENDINGS = ("ring", "stop", "fade")
INTRO_WEIGHTS = {"Ballade": (1, 4, 0, 2), "Lo-Fi": (2, 3, 1, 1), "Rock": (3, 0, 3, 1), "Drum and Bass": (2, 2, 2, 1),
                 "Dark Vocaloid": (3, 2, 2, 2), "City Pop": (3, 1, 2, 1)}
ENDING_WEIGHTS = {"Ballade": (4, 0, 2), "Lo-Fi": (2, 0, 3), "Rock": (2, 3, 0), "Dark Vocaloid": (2, 3, 1),
                  "Idol-Pop": (2, 3, 1), "Kawaii Chiptune": (2, 3, 1), "City Pop": (2, 1, 3)}
# 1.7.0 dynamic_arc: eine Ballade klingt meist aus, statt im Outro laut zu bleiben und dann weg zu sein
ARC_ENDING_WEIGHTS = {"Ballade": (1, 0, 4), "Lo-Fi": (1, 0, 4)}
DEFAULT_INTRO, DEFAULT_ENDING = (3, 1, 1, 2), (3, 2, 1)
INTRO_NAMES = {"full": "volle Band", "quiet": "leise", "drums": "Schlagzeug und Bass", "hook": "nur die Hook"}
ENDING_NAMES = {"ring": "Schlussakkord klingt aus", "stop": "harter Stopp", "fade": "wird leiser"}
# Für das Protokoll: die Namen der Klänge (General MIDI) und Instrumente
SOUND_NAMES = {0: "Flügel", 1: "helles Klavier", 2: "E-Flügel", 4: "Rhodes", 5: "FM-Piano", 6: "Cembalo",
               8: "Celesta", 9: "Glockenspiel", 10: "Spieluhr", 11: "Vibraphon", 13: "Xylophon", 14: "Röhrenglocken",
               24: "Nylongitarre", 25: "Westerngitarre", 26: "Jazzgitarre", 27: "cleane E-Gitarre",
               28: "gedämpfte E-Gitarre", 29: "Overdrive-Gitarre", 30: "Distortion-Gitarre", 40: "Violine",
               42: "Cello", 48: "Streicher", 49: "weiche Streicher", 56: "Trompete", 61: "Bläsersatz",
               62: "Synth-Bläser", 65: "Altsax", 66: "Tenorsax", 68: "Oboe", 71: "Klarinette", 73: "Flöte",
               81: "Saw-Lead", 89: "warme Fläche", 3: "Honky-Tonk-Klavier", 10: "Spieluhr", 46: "Harfe",
               59: "gedämpfte Trompete", 63: "Synth-Bläser 2", 77: "Shakuhachi", 106: "Shamisen", 107: "Koto", 108: "Kalimba",
               18: "Rock-Orgel", 32: "Kontrabass", 33: "Fingerbass", 34: "Plektrumbass", 35: "Fretless-Bass",
               36: "Slap-Bass", 38: "Synth-Bass", 39: "Synth-Bass 2", 50: "Synth-Streicher", 12: "Marimba"}
KIT_NAMES = {0: "Standard-Kit", 8: "Room-Kit", 16: "Power-Kit", 24: "Elektro-Kit", 25: "TR-808", 32: "Jazz-Kit",
             40: "Besen-Kit"}
PART_NAMES = {"piano": "Klavier", "guitar": "Gitarre", "melody": "Lead", "bells": "Glocken", "counter": "Gegenstimme",
              "brass": "Bläser", "strings": "Streicher", "synth": "Synth", "bass": "Bass", "perc": "Percussion",
              "choir": "Chor"}
SECTION_NAMES = {"Verse": "Strophe", "Chorus": "Refrain", "PreChorus": "Pre-Chorus", "Bridge": "Bridge"}
FADE_TO = 0.35            # so leise (Anteil der Anschlagstärke) spielt die Band am Ende eines leiser werdenden Outros
STOP_BEATS = 0.6          # so lange klingt der Schlussakkord bei einem harten Stopp


@dataclass(frozen=True)
class Character:
    programs: dict = field(default_factory=dict)     # Instrument → Klang
    voices: dict = field(default_factory=dict)       # Instrument → {Unterspur: Synth-Stimme}, alle des Songs
    grooves: dict = field(default_factory=dict)      # Sektion → Groove
    patterns: dict = field(default_factory=dict)     # Sektion → {Instrument: Spielweise}
    intro: str = "full"
    ending: str = "ring"
    palette: str = ""
    kit: int = -1                  # 1.12.0: Schlagzeug-Kit des Songs, -1 = das des Stils
    machine: str = ""              # 1.12.0: Drum-Machine des Songs, leer = die des Stils

    def describe(self) -> str:
        def part(inst: str) -> str:
            return PART_NAMES.get(inst, inst)

        def section(sec: str) -> str:
            return SECTION_NAMES.get(sec, sec)
        bits = ([f"Klangset {self.palette}"] if self.palette else []) + [f"{part(inst)} {SOUND_NAMES.get(program, f'Klang {program}')}"
                for inst, program in sorted(self.programs.items())]
        bits += [f"{part(inst)}{f' ({layer})' if layer else ''} {voice}" for inst, layers in sorted(self.voices.items())
                 for layer, voice in sorted(layers.items())]
        bits += [f"Groove {section(sec)} {groove}" for sec, groove in sorted(self.grooves.items())]
        bits += [f"{part(inst)} {section(sec)} {pattern}" for sec, insts in sorted(self.patterns.items())
                 for inst, pattern in sorted(insts.items())]
        if self.kit >= 0:
            bits.append(f"Schlagzeug {KIT_NAMES.get(self.kit, f'Kit {self.kit}')}")
        if self.machine:
            bits.append(f"Drum-Machine {self.machine}")
        bits += [f"Intro {INTRO_NAMES[self.intro]}", f"Schluss {ENDING_NAMES[self.ending]}"]
        return ", ".join(bits)

    def summary(self) -> str:
        """Kurz für den Steckbrief (1.12.0): Klangset, Bass, Schlagzeug, Grooves."""
        bits = [f"Klangset {self.palette}"] if self.palette else []
        if "bass" in self.programs:
            bits.append(SOUND_NAMES.get(self.programs["bass"], f"Bass {self.programs['bass']}"))
        if self.kit >= 0:
            bits.append(KIT_NAMES.get(self.kit, f"Kit {self.kit}"))
        if self.machine:
            bits.append(f"Drum-Machine {self.machine}")
        if self.grooves.get("Chorus"):
            bits.append(f"Refrain-Groove {self.grooves['Chorus']}")
        return ", ".join(bits)


def choose(style: str, seed: str, split: bool = False, taste=None, arc: bool = False, coherent: bool = False,
           variety: bool = False) -> Character:
    """Der Charakter eines Songs in diesem Stil; derselbe Seed gibt denselben Charakter. split: J-Pop Energy und
    Idol-Pop getrennt (SPLIT). taste: der Geschmack aus den Daumen im Verlauf (geschmack.Taste, 1.5.0); was dir
    gefiel, kommt öfter. variety (1.12.0): dazu Bass, Kit, mehr Spielweisen und Grooves und die weiteren Klangsets;
    die Synth-Stimmen, die ein Klangset nicht festlegt, bleiben beim Würfel des Songs."""
    from geschmack import pick
    rng = random.Random(f"{seed}:{style}")
    own = SPLIT.get(style, {}) if split else {}
    programs = {inst: pick(rng, pool, taste, lambda p, i=inst: ("program", i, p))
                for inst, pool in sorted({**PROGRAMS.get(style, {}), **own.get("programs", {})}.items())}
    voices = {inst: {layer: pick(rng, pool, taste, lambda v, i=inst, la=layer: ("voice", i, la, v))
                     for layer, pool in sorted(layers.items())}
              for inst, layers in sorted({**VOICES.get(style, {}), **own.get("voices", {})}.items()) if layers}
    grooves = {sec: pick(rng, pool, taste, lambda g, s=sec: ("groove", s, g))
               for sec, pool in sorted({**GROOVES.get(style, {}), **own.get("grooves", {})}.items())}
    patterns = {sec: {inst: pick(rng, pool, taste, lambda p, s=sec, i=inst: ("pattern", s, i, p))
                      for inst, pool in sorted({**insts, **own.get("patterns", {}).get(sec, {})}.items())}
                for sec, insts in sorted(PATTERNS.get(style, {}).items())}
    intro = rng.choices(INTROS, _tasted(INTRO_WEIGHTS.get(style, DEFAULT_INTRO), INTROS, "intro", taste))[0]
    weights = (ARC_ENDING_WEIGHTS if arc and style in ARC_ENDING_WEIGHTS else ENDING_WEIGHTS).get(style, DEFAULT_ENDING)
    ending = rng.choices(ENDINGS, _tasted(weights, ENDINGS, "ending", taste))[0]
    kit, machine = -1, ""
    if variety:
        more = random.Random(f"{seed}:{style}:vielfalt")
        for inst, pool in sorted(MORE_PROGRAMS.get(style, {}).items()):
            programs[inst] = pick(more, pool, taste, lambda p, i=inst: ("program", i, p))
        for sec, insts in sorted(MORE_PATTERNS.get(style, {}).items()):
            for inst, pool in sorted(insts.items()):
                pool = list(dict.fromkeys(PATTERNS.get(style, {}).get(sec, {}).get(inst, []) + pool))
                patterns.setdefault(sec, {})[inst] = pick(more, pool, taste, lambda p, s=sec, i=inst: ("pattern", s, i, p))
        for sec, pool in sorted(MORE_GROOVES.get(style, {}).items()):
            grooves[sec] = pick(more, pool, taste, lambda g, s=sec: ("groove", s, g))
        if KITS.get(style):
            kit = more.choice(KITS[style])
        if MACHINES.get(style):
            machine = more.choice(MACHINES[style])
    palette = None
    if coherent:
        import sound_palettes
        palette = sound_palettes.choose(style, random.Random(f"{seed}:{style}:palette"), taste, variety)
        if palette:
            programs.update(palette["programs"])
            if variety:
                for inst, layers in palette["voices"].items():
                    voices[inst] = {**voices.get(inst, {}), **layers}
            else:
                voices = palette["voices"]
    return Character(programs, voices, grooves, patterns, intro, ending, palette["name"] if palette else "", kit,
                     machine)


def _tasted(weights: tuple, options: tuple, what: str, taste) -> tuple:
    if not taste:
        return weights
    return tuple(w * taste.weight((what, option)) for w, option in zip(weights, options))


def apply(profile, character: Character):
    """Das StyleProfile des Songs mit seinem Charakter: Klänge, Synth-Stimmen, Grooves, Spielweisen und Intro."""
    programs = {**profile.programs, **character.programs}
    voices = {inst: dict(layers) for inst, layers in profile.voices.items()}
    for inst, layers in character.voices.items():
        voices.setdefault(inst, {}).update(layers)
    grooves = dict(profile.grooves)
    for sec, groove in character.grooves.items():
        grooves[sec] = groove
        if sec == "Chorus" and profile.grooves.get("Outro") == profile.grooves.get("Chorus"):
            grooves["Outro"] = groove             # das Outro spielt wie der Refrain
    parts = {sec: dict(p) for sec, p in profile.parts.items()}
    for sec, insts in character.patterns.items():
        for inst, pattern in insts.items():
            if parts.get(sec, {}).get(inst):        # nur, was der Stil dort schon spielt
                parts[sec][inst] = pattern
    parts["Intro"], grooves["Intro"] = _intro(profile, parts, grooves, character.intro)
    kit = character.kit if character.kit >= 0 and not profile.drum_machine else profile.drum_kit
    machine = character.machine if character.machine and profile.drum_machine else profile.drum_machine
    return replace(profile, programs=programs, voices=voices, grooves=grooves, parts=parts, drum_kit=kit,
                   drum_machine=machine)


def _intro(profile, parts: dict, grooves: dict, intro: str) -> tuple:
    """(Spielweisen, Groove) des Intros."""
    full, groove = dict(parts.get("Intro", {})), grooves.get("Intro")
    lead = {"melody": full["melody"]} if full.get("melody") else {"melody": "hook"}
    if intro == "quiet":
        quiet = {inst: p for inst, p in parts.get("breakdown", {}).items() if inst not in ("bells", "choir")}
        return {**(quiet or {"piano": "arpeggio"}), **lead}, None
    if intro == "drums":
        bass = full.get("bass") or parts.get("Verse", {}).get("bass") or "root"
        kept = {inst: p for inst, p in full.items() if inst in ("perc", "guitar")}
        return {"bass": bass, **kept, **lead}, groove or grooves.get("Verse")
    if intro == "hook":
        bed = parts.get("Bridge", {}).get("synth") == "pad" or "pad" in str(profile.parts.get("breakdown", {}))
        return {**({"synth": "pad"} if bed else {"strings": "legato"}), **lead}, None
    return full, groove


def finish(plan, events: dict, character: Character, drum_tracks: tuple) -> str:
    """Der Schluss des Songs nach dem Charakter (nach orchestrator._final_chord). Rückgabe: was geändert wurde, leer
    wenn nichts."""
    last = plan.sections[-1]
    if last.kind not in ("Outro", "Chorus") or character.ending == "ring":
        return ""
    downbeat = last.end - last.bar_beats
    if character.ending == "stop":
        for inst, evs in events.items():
            for e in evs:
                if abs(e.start - downbeat) <= 0.02 and inst not in drum_tracks:
                    e.dur = min(e.dur, STOP_BEATS)
        return "harter Stopp"
    span = max(last.end - last.start, 1.0)
    for inst, evs in events.items():
        for e in evs:
            if e.start >= last.start:
                share = 1.0 - (1.0 - FADE_TO) * min(1.0, (e.start - last.start) / span)
                e.vel = max(1, int(round(e.vel * share)))
    return "wird leiser"

