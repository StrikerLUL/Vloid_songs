"""Kuratiert zusammenpassende Besetzungen. Jedes Set wird als Ganzes gewählt."""
from copy import deepcopy


def _set(name, programs, voices=None):
    return {"name": name, "programs": programs, "voices": voices or {}}


PALETTES = {
    "J-Pop Energy": [_set("Anison-Band", {"piano": 0, "guitar": 29, "strings": 48, "counter": 40, "bells": 9},
                          {"synth": {"": "pluck", "saw": "supersaw"}}),
                     _set("Helle Rockband", {"piano": 1, "guitar": 30, "strings": 49, "counter": 48, "bells": 10},
                          {"synth": {"": "pluck", "saw": "supersaw"}})],
    "Rock": [_set("Warme Rockband", {"piano": 0, "guitar": 29, "melody": 29, "counter": 29}),
             _set("Dichte Rockband", {"piano": 1, "guitar": 30, "melody": 30, "counter": 30})],
    "Dark Vocaloid": [_set("Dunkle Streicherband", {"piano": 0, "guitar": 30, "melody": 40, "strings": 48,
                                                 "counter": 42, "bells": 14}),
                      _set("Dunkles Klavier", {"piano": 0, "guitar": 29, "melody": 0, "strings": 49,
                                              "counter": 40, "bells": 10})],
    "Ballade": [_set("Klavier und Cello", {"piano": 0, "guitar": 24, "strings": 49, "counter": 42,
                                          "melody": 40, "bells": 8}),
                _set("Akustische Ballade", {"piano": 0, "guitar": 25, "strings": 49, "counter": 73,
                                           "melody": 73, "bells": 11})],
    "City Pop": [_set("Rhodes und Saxofon", {"piano": 4, "guitar": 27, "melody": 66, "counter": 65,
                                            "brass": 61, "bells": 11}),
                 _set("FM und Funkgitarre", {"piano": 5, "guitar": 28, "melody": 65, "counter": 66,
                                            "brass": 56, "bells": 11})],
    "Lo-Fi": [_set("Weiches Rhodes", {"piano": 4, "guitar": 26, "counter": 73, "melody": 11, "bells": 11}),
              _set("Staubiges Klavier", {"piano": 0, "guitar": 24, "counter": 71, "melody": 4, "bells": 10})],
    "Kawaii Chiptune": [_set("Spieluhr und Chip", {"piano": 8, "bells": 10, "brass": 62},
                            {"synth": {"": "chip", "saw": "supersaw"}, "melody": {"": "chip"}})],
    "Future Bass": [_set("Warme Future-Bass-Flächen", {"piano": 0, "bells": 9},
                         {"bass": {"": "sub"}, "synth": {"": "pluck", "saw": "fb_chord"},
                          "melody": {"": "lead"}})],
    "Drum and Bass": [_set("Liquid", {"piano": 4, "melody": 89, "counter": 73, "bells": 11},
                           {"bass": {"": "reese"}, "synth": {"": "pluck"}})],
    "Idol-Pop": [_set("Heller Dance-Pop", {"piano": 5, "guitar": 27, "bells": 9, "brass": 62, "counter": 61},
                      {"synth": {"": "pluck", "saw": "supersaw"}, "melody": {"": "lead"}})],
    "Wafuu-Rock": [_set("Koto und Shakuhachi", {"piano": 107, "guitar": 29, "melody": 77,
                                              "counter": 106, "bells": 107}),
                   _set("Harfe und Flöte", {"piano": 46, "guitar": 29, "melody": 73,
                                            "counter": 107, "bells": 108})],
    "Electro-Swing": [_set("Swing-Quartett", {"piano": 0, "melody": 59, "counter": 66, "brass": 61}),
                      _set("Swing mit Klarinette", {"piano": 0, "melody": 71, "counter": 65, "brass": 56})],
    "Hyperpop": [_set("Gläserner Hyperpop", {"piano": 8, "guitar": 30, "bells": 9},
                      {"bass": {"": "reese"}, "synth": {"": "chip", "saw": "supersaw"},
                       "melody": {"": "chip"}})],
}


# 1.12.0 (sound_variety): weitere geprüfte Sets je Stil, auch mit eigenem Bass. Bis 1.11 hatten fünf Stile nur ein Set
# und die anderen zwei; mit „Musikalischer Zusammenhang“ überschrieb es die gewürfelten Klänge, so klang jeder Song eines
# Stils fast gleich (Messung scripts/vielfalt.py: 81 % gleiche Klänge zwischen zwei Songs).
MORE = {
    "J-Pop Energy": [_set("Klavierrock mit Bläsern", {"piano": 1, "guitar": 29, "strings": 48, "counter": 61,
                                                    "bells": 9, "bass": 34, "brass": 61},
                          {"synth": {"": "pluck", "saw": "supersaw"}}),
                     _set("Glitzer-Synthrock", {"piano": 4, "guitar": 30, "strings": 49, "counter": 81, "bells": 10,
                                               "bass": 38}, {"synth": {"": "chip", "saw": "supersaw"}}),
                     _set("Geigen-Anison", {"piano": 0, "guitar": 30, "strings": 48, "counter": 40, "bells": 11,
                                           "bass": 33}, {"synth": {"": "pluck", "saw": "fb_chord"}})],
    "Rock": [_set("Rock mit Orgel", {"piano": 18, "guitar": 29, "melody": 29, "counter": 18, "bass": 34}),
             _set("Fretless-Rock", {"piano": 0, "guitar": 30, "melody": 30, "counter": 29, "bass": 35}),
             _set("Rock mit Synth", {"piano": 4, "guitar": 30, "melody": 81, "counter": 29, "bass": 34})],
    "Dark Vocaloid": [_set("Cembalo und Chor", {"piano": 6, "guitar": 30, "melody": 6, "strings": 48,
                                               "counter": 42, "bells": 14, "bass": 34}),
                      _set("Synth-Horror", {"piano": 0, "guitar": 30, "melody": 81, "strings": 49, "counter": 40,
                                           "bells": 10, "bass": 38}),
                      _set("Spieluhr-Albtraum", {"piano": 1, "guitar": 29, "melody": 10, "strings": 48,
                                                "counter": 71, "bells": 10, "bass": 33})],
    "Ballade": [_set("Rhodes-Ballade", {"piano": 4, "guitar": 25, "strings": 49, "counter": 42, "melody": 71,
                                       "bells": 11, "bass": 35}),
                _set("Harfe und Oboe", {"piano": 0, "guitar": 24, "strings": 49, "counter": 68, "melody": 68,
                                       "bells": 8, "bass": 32}),
                _set("Geige und Klavier", {"piano": 1, "guitar": 25, "strings": 48, "counter": 40, "melody": 40,
                                          "bells": 10, "bass": 33})],
    "City Pop": [_set("E-Flügel und Slap", {"piano": 2, "guitar": 27, "melody": 66, "counter": 56, "brass": 61,
                                           "bells": 11, "bass": 36}),
                 _set("Rhodes und Flöte", {"piano": 4, "guitar": 28, "melody": 73, "counter": 65, "brass": 62,
                                          "bells": 8, "bass": 35}),
                 _set("Vibraphon-Abend", {"piano": 5, "guitar": 26, "melody": 11, "counter": 66, "brass": 61,
                                         "bells": 11, "bass": 33})],
    "Lo-Fi": [_set("Vibraphon-Lounge", {"piano": 4, "guitar": 26, "counter": 11, "melody": 73, "bells": 11,
                                       "bass": 32}),
              _set("Nylon und Rhodes", {"piano": 4, "guitar": 24, "counter": 26, "melody": 24, "bells": 10,
                                       "bass": 35}),
              _set("Flöte im Regen", {"piano": 0, "guitar": 26, "counter": 73, "melody": 71, "bells": 8, "bass": 33})],
    "Kawaii Chiptune": [_set("Celesta-Pop", {"piano": 8, "bells": 9, "brass": 61, "bass": 38},
                             {"synth": {"": "pluck", "saw": "supersaw"}, "melody": {"": "chip"}}),
                        _set("Xylophon-Arcade", {"piano": 11, "bells": 13, "brass": 62, "bass": 39},
                             {"synth": {"": "chip", "saw": "fb_chord"}, "melody": {"": "lead"}}),
                        _set("Spieluhr-Disco", {"piano": 4, "bells": 10, "brass": 62, "bass": 38},
                             {"synth": {"": "pluck", "saw": "supersaw"}, "melody": {"": "chip"}})],
    "Future Bass": [_set("Glitzer-Plucks", {"piano": 4, "bells": 10},
                         {"bass": {"": "reese"}, "synth": {"": "chip", "saw": "fb_chord"}, "melody": {"": "pluck"}}),
                    _set("Klavier-Future-Bass", {"piano": 0, "bells": 8},
                         {"bass": {"": "sub"}, "synth": {"": "pluck", "saw": "supersaw"}, "melody": {"": "lead"}}),
                    _set("Rhodes-Flächen", {"piano": 4, "bells": 11},
                         {"bass": {"": "sub"}, "synth": {"": "pluck", "saw": "fb_chord"}, "melody": {"": "chip"}})],
    "Drum and Bass": [_set("Neurofunk", {"piano": 0, "melody": 81, "counter": 81, "bells": 9},
                           {"bass": {"": "reese"}, "synth": {"": "chip"}}),
                      _set("Jazz-DnB", {"piano": 5, "melody": 66, "counter": 11, "bells": 11},
                           {"bass": {"": "sub"}, "synth": {"": "pluck"}}),
                      _set("Flöten-Liquid", {"piano": 4, "melody": 73, "counter": 71, "bells": 8},
                           {"bass": {"": "sub"}, "synth": {"": "pluck"}})],
    "Idol-Pop": [_set("Bläser-Idol", {"piano": 1, "guitar": 27, "bells": 9, "brass": 61, "counter": 56, "bass": 33},
                      {"synth": {"": "pluck", "saw": "supersaw"}, "melody": {"": "lead"}}),
                 _set("Glitzer-Idol", {"piano": 4, "guitar": 28, "bells": 10, "brass": 62, "counter": 61, "bass": 38},
                      {"synth": {"": "chip", "saw": "fb_chord"}, "melody": {"": "chip"}}),
                 _set("Funk-Idol", {"piano": 5, "guitar": 28, "bells": 13, "brass": 61, "counter": 66, "bass": 36},
                      {"synth": {"": "pluck", "saw": "supersaw"}, "melody": {"": "lead"}})],
    "Wafuu-Rock": [_set("Shamisen-Rock", {"piano": 107, "guitar": 30, "melody": 106, "counter": 77, "bells": 107,
                                         "bass": 34}),
                   _set("Koto und Flöte", {"piano": 107, "guitar": 29, "melody": 73, "counter": 107, "bells": 108,
                                          "bass": 33})],
    "Electro-Swing": [_set("Swing mit Tenorsax", {"piano": 0, "melody": 66, "counter": 56, "brass": 61, "bass": 32}),
                      _set("Honky-Tonk-Swing", {"piano": 3, "melody": 56, "counter": 71, "brass": 61, "bass": 32})],
    "Hyperpop": [_set("Glas-Chip", {"piano": 10, "guitar": 30, "bells": 13},
                      {"bass": {"": "sub"}, "synth": {"": "pluck", "saw": "fb_chord"}, "melody": {"": "lead"}}),
                 _set("Distortion-Pop", {"piano": 8, "guitar": 29, "bells": 9},
                      {"bass": {"": "reese"}, "synth": {"": "chip", "saw": "supersaw"}, "melody": {"": "pluck"}}),
                 _set("Xylophon-Rave", {"piano": 11, "guitar": 30, "bells": 13},
                      {"bass": {"": "sub"}, "synth": {"": "chip", "saw": "supersaw"}, "melody": {"": "chip"}})],
}


def options(style, variety=False) -> list:
    """Die Sets eines Stils; mit variety (1.12.0) auch die weiteren aus MORE."""
    return PALETTES.get(style, []) + (MORE.get(style, []) if variety else [])


def choose(style, rng, taste=None, variety=False):
    from geschmack import pick
    found = options(style, variety)
    return deepcopy(pick(rng, found, taste, lambda s: ("palette", style, s["name"]))) if found else None
