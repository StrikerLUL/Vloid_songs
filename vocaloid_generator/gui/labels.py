# labels.py – Deutsche Namen für alles, was die Oberfläche anzeigt
CHANNELS = {
    "vocals": "Gesang", "melody": "Lead", "piano": "Klavier", "bass": "Bass", "guitar": "Gitarre",
    "strings": "Streicher", "synth": "Synth", "brass": "Bläser", "bells": "Glocken", "choir": "Chor",
    "counter": "Gegenstimme", "perc": "Percussion", "drums": "Schlagzeug", "fx": "Effekte", "master": "Master",
}
# Teile zum Neu-Würfeln, in der Reihenfolge der Knöpfe
PARTS = {
    "melody": "Melodie", "chords": "Akkorde", "drums": "Schlagzeug", "bass": "Bass", "piano": "Klavier",
    "guitar": "Gitarre", "strings": "Streicher", "synth": "Synth", "brass": "Bläser", "bells": "Glocken",
    "choir": "Chor", "counter": "Gegenstimme", "perc": "Percussion",
}
PART_HINTS = {
    "melody": "Neue Gesangsmelodie; die Gegenstimme antwortet mit.",
    "chords": "Neue Akkorde und neuer Ablauf; alles, was auf den Akkorden spielt, ändert sich mit.",
    # 1.15.0: jeder Knopf sagt, was er neu macht
    "drums": "Das Schlagzeug spielt neu gewürfelt: anderer Groove, andere Fills. Tempo und Ablauf bleiben.",
    "bass": "Eine neue Basslinie auf denselben Akkorden.",
    "piano": "Eine neue Klavierbegleitung auf denselben Akkorden.",
    "guitar": "Eine neue Gitarrenstimme auf denselben Akkorden.",
    "strings": "Eine neue Streicherstimme auf denselben Akkorden.",
    "synth": "Eine neue Synth-Stimme: Flächen, Arpeggios oder Plucks.",
    "brass": "Eine neue Bläserstimme.",
    "bells": "Eine neue Glockenstimme: Glitzern, Spieluhr oder die Hook.",
    "choir": "Ein neuer Chor (Aahs und Oohs) hinter dem Gesang.",
    "counter": "Eine neue Gegenstimme, die dem Gesang antwortet.",
    "perc": "Neue Percussion: Shaker, Claps, Tamburin oder Congas.",
}
SCALES = {"minor": "Moll", "major": "Dur", "dorian": "Dorisch", "phrygian": "Phrygisch"}
METERS = {"4/4": "4/4", "3/4": "3/4 (Walzer)", "6/8": "6/8 (wiegend)"}
ENGINES = {"NEUTRINO": "NEUTRINO", "VOICEVOX": "VOICEVOX (kostenlos, läuft als App)",
           "DiffSinger": "DiffSinger (Versuch, Stimmen für OpenUtau)",
           "Vorschau": "Vorschau-Stimme (ohne NEUTRINO und VOICEVOX)"}
SECTIONS = {
    "Intro": "Intro", "Build-up": "Build-up", "Verse": "Strophe", "PreChorus": "Pre-Chorus", "Chorus": "Refrain",
    "Bridge": "Bridge", "Drop": "Drop", "Solo": "Solo", "Rap": "Rap", "Outro": "Outro", "Interlude": "Zwischenspiel",
    "Spoken": "Sprechen",
}
STRUCTURES = {
    "Kurz": ["Intro", "Verse", "PreChorus", "Chorus", "Outro"],
    "Standard": ["Intro", "Verse", "PreChorus", "Chorus", "Verse", "PreChorus", "Chorus", "Bridge", "Chorus", "Outro"],
    "Lang": ["Intro", "Build-up", "Verse", "PreChorus", "Chorus", "Verse", "PreChorus", "Chorus", "Bridge", "Drop",
             "Chorus", "Chorus", "Outro"],
}
PLAYING = {
    "default": "wie der Stil", "chords": "Akkorde", "eighths": "Achtel", "stabs": "kurze Akzente",
    "arpeggio": "Arpeggio", "arpeggio16": "Arpeggio in Sechzehnteln", "ballad_arp": "Balladen-Arpeggio",
    "jazz_ch": "Jazz-Akkorde", "root": "Grundton", "driving": "treibend", "sync": "synkopiert",
    "octaves": "Oktaven", "wobble": "Wobble", "sub_pulse": "Sub-Puls", "lazy": "entspannt",
    "chill_riff": "ruhiges Riff", "strummed": "geschlagen", "palm_mute": "Palm Mute", "power_chords": "Powerchords",
    "cutting": "Funk-Cutting", "legato": "Legato", "build": "Steigerung", "pizzicato": "Pizzicato",
    "staccato": "Staccato", "pad": "Fläche", "riser": "Riser", "staccato_pluck": "Staccato-Pluck",
    "wide_saw": "breite Säge", "pluck": "Pluck", "arp": "Arpeggiator", "supersaw": "Supersaw",
    "accents": "Akzente", "sparkle": "Glitzern", "sparkle16": "Glitzern in Sechzehnteln",
    "hook_octave": "Hook in der Oktave", "music_box": "Spieluhr", "aahs": "Aahs", "oohs": "Oohs",
    "answer": "antwortet dem Gesang", "guide": "begleitet den Gesang", "solo": "Solo", "shaker": "Shaker",
    "claps": "Claps", "tambourine": "Tamburin", "congas": "Congas", "cowbell": "Kuhglocke",
    "harp": "Harfe", "timpani": "Pauken", "horns": "Hörner",
    "rolling": "rollend (Drum and Bass)", "fb_chords": "Future-Bass-Akkorde", "walking": "Walking Bass",
    "taiko": "Taiko",
    "soundfont": "SoundFont-Schlagzeug", "808": "Drum-Machine 808", "909": "Drum-Machine 909",
}
# Farben der Spuren in der Piano-Roll
COLORS = {
    "vocals": "#ff4f8b", "melody": "#ffb74d", "piano": "#64b5f6", "bass": "#9575cd", "guitar": "#ef5350",
    "strings": "#4db6ac", "synth": "#ba68c8", "brass": "#ffd54f", "bells": "#81d4fa", "choir": "#a5d6a7",
    "counter": "#f06292",
}
