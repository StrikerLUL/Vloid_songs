# orchestrator.py – Setzt Bauplan, Melodie, Begleitung und Schlagzeug zu einem Song zusammen
import logging
import os
import random
from dataclasses import replace

import pretty_midi

import grooves
import meter as meters
import anison
import produzent
import riff as riffs
import ritardando as rits
import spannung
import style_dna
from drums import CRASH, GROOVES, KICK, OPEN_HAT, HAT, PEDAL_HAT, RIDE, TAMBOURINE, TOMS, drum_section, lead_in
from lyrics import kind_of, parse_lyrics
from melody_import import imported_bars
from melody_writer import harmony_line, melody_data, required_bars, write_vocal_melody
from parts import LAYER_PROGRAMS, PARTS, Ev, lead_hook, lead_solo
from song_plan import BEATS_PER_BAR, build_plan, describe_arrangement
from styles import get_style

log = logging.getLogger(__name__)

INSTRUMENTS = ("piano", "bass", "guitar", "strings", "synth", "brass", "bells", "choir", "counter", "perc",
               "drums", "melody")
TRACK_NAMES = {
    "piano": "Piano", "bass": "Bass", "guitar": "Guitar", "strings": "Strings", "synth": "Synth",
    "brass": "Brass", "bells": "Bells", "choir": "Choir", "counter": "Counter", "perc": "Percussion",
    "drums": "Drums", "melody": "Lead",
}
DRUM_TRACKS = ("drums", "perc")
# Stereobild: Unterspuren mit eigenem Panorama (MIDI-CC 10, 64 = Mitte)
LAYER_PAN = {"left": 22, "right": 106, "hats": 30, "cymbals": 98, "toms": 72}
DOUBLE_TRACKED = {"strummed", "palm_mute", "power_chords"}

# Zeitliche Ungenauigkeit wie bei echten Musikern, in Sekunden (bei jitter_scale = 1)
TIMING_SPREAD = {"drums": 0.003, "bass": 0.004, "piano": 0.006, "guitar": 0.006, "strings": 0.008,
                 "synth": 0.002, "brass": 0.006, "melody": 0.004, "bells": 0.003, "choir": 0.01,
                 "counter": 0.006, "perc": 0.006}
SWING_MAX = 1 / 6                       # Swing 0.5 schiebt die zweite Sechzehntel um 1/12 Schlag
# Bis zu diesem Swing (Stil plus Regler) spielt der echte Schlagzeuger: der Grundwert 0,12 ist nur ein Hauch, erst
# Stile, die wirklich swingen (Lo-Fi), spielen die eingebauten Grooves. Sein eigenes Timing ersetzt dann den Swing.
GROOVE_SWING_UNTIL = 0.2
SLIDE_SECONDS, SLIDE_STEPS = 0.08, 8     # so lange gleitet ein Bass-Slide, in so vielen Schritten
# Neuerungen aus 1.3.0, die nur im 4/4-Takt spielen (Synkopen und Triolen im Sechzehntel-Raster)
FOUR_FOUR_ONLY = ("melody_pickups", "kime", "melody_triplets", "band_groove", "bass_runs", "band_runs",
                  "anison_grooves")
# Teile mit eigenem Zufall (wie settings.REROLLABLE): Akkorde und Ablauf, Gesangsmelodie, jedes Instrument
REROLLABLE = ("chords",) + INSTRUMENTS


def _default_lyrics() -> dict:
    from settings import DEFAULT_LYRICS, DEFAULT_RAP_LYRICS
    return parse_lyrics(DEFAULT_LYRICS + DEFAULT_RAP_LYRICS)


def orchestrate_song(genre: str, bpm: float, structure: list, key: str, mode: str, section_config: dict,
                     output_dir: str = None, lyrics: dict = None, swing: float = None,
                     jitter_scale: float = 1.0, instrument_styles: dict = None, style: str = None,
                     vocal_range: tuple = None, variations: dict = None, custom_chords: dict = None,
                     imported_melody: dict = None, melody_edits: dict = None, motifs=None,
                     melody_lengths: dict = None, real_grooves: bool = False, lively_bass: bool = False,
                     guitar_strums: bool = False, singable: bool = False, meter: str = "4/4",
                     band_style: str = None, melody_bpm: float = None, ritardando: bool = False,
                     extras: dict = None) -> dict:
    """
    Komponiert den kompletten Song und schreibt eine MIDI-Datei pro Instrument nach output_dir.

    style: Name des Stils (z. B. "Dark Vocaloid"); ohne Angabe entscheidet genre.
    lyrics: {Sektion: [Silben]}; Sektionen ohne Text singen den Standardtext.
    swing: verschiebt jede zweite Sechzehntel nach hinten (0 bis 0,5), zusätzlich zum Swing des Stils.
    instrument_styles: {Instrument: Spielweise}; "default" nimmt die Spielweise des Stils.
    vocal_range: (tiefster, höchster Ton) der Gesangsmelodie, passend zur Stimme.
    variations: {Teil: Zähler} aus REROLLABLE; ein höherer Zähler würfelt nur diesen Teil neu, der Rest des
    Songs bleibt bei gleichem Seed gleich. "Teil:Sektionsart" (z. B. "melody:Chorus") würfelt ihn nur dort neu.
    custom_chords: {Sektionsart: eigene Akkorde}, siehe song_plan.parse_custom.
    imported_melody: {Sektionsart: Melodie aus melody_import.load}; dort singt sie statt der komponierten.
    melody_edits: {Schlag: Tonhöhe} (settings.edit_key): Töne der Gesangsmelodie, die von Hand geändert wurden.
    melody_lengths: {Schlag: Länge in Schlägen}: Töne, die von Hand kürzer oder länger gemacht wurden.
    motifs: zusätzliche Rhythmen und Gesten für die Gesangsmelodie (motifs.for_settings), None = nur eingebaute.
    real_grooves: Grooves und Fills echter Schlagzeuger (grooves.py), soweit geladen; Stile, die wirklich swingen (ab
    GROOVE_SWING_UNTIL), spielen weiter die eingebauten.
    lively_bass: Ghost-Notes und Slides im Bass. guitar_strums: Anschlagmuster je nach Energie statt eines festen.
    singable: die komponierte Gesangsmelodie auf Singbarkeit prüfen (melody_writer.make_singable).
    meter: Takt (meter.METERS). Komponiert wird in Vierer-Takten, erst die fertigen Töne rücken in den Takt; im
    3/4-Takt schreibt melody_writer die Gesangsmelodie gleich darin. Im 6/8-Takt zählt bpm die punktierten Viertel.
    band_style, melody_bpm: Remix (v6 Nr. 8): Akkorde und Gesangsmelodie entstehen wie im Stil style bei melody_bpm,
    die Band spielt wie im Stil band_style bei bpm.
    ritardando: eine Ballade wird vor dem Schlussakkord langsamer, der Akkord klingt länger aus (ritardando.py).
    extras: {Schalter: Wert} der eingeschalteten Neuerungen aus 1.3.0 (pipeline.composition_extras); fehlt einer,
    bleibt es wie in 1.2.
    Rückgabe: {Instrument: [pretty_midi.Note]}, dazu "melody_data", "silben", "vocal_melody", die zweite
    Stimme für den Refrain ("harmony_data", "harmony_silben") und "plan".
    """
    profile = get_style(style or genre)
    band = get_style(band_style) if band_style else profile
    m = meters.get(meter)
    extras = dict(extras or {})
    if m.name != "4/4":
        for name in FOUR_FOUR_ONLY:
            extras.pop(name, None)
    if "intro_riff" in extras:
        longer = riffs.with_interlude(structure)
        if longer != list(structure):
            log.info("Zwischenspiel nach dem ersten Refrain (Intro-Riff)")
        structure = longer
    dice = Dice(random.getrandbits(32), variations or {})
    producer = extras.get("producer")                    # 1.5.0: Produzenten-Profil (produzent.py) oder None
    swing = min(1.0, band.swing + (swing or 0.0))        # Stile mit eigenem Swing (Lo-Fi) legen ihn dazu
    if m.compound:
        swing = 0.0                                       # 6/8 wiegt schon von sich aus
    log.info("Komponiere: Stil %s, %s BPM, %s-%s, %s-Takt", band.name, bpm, key, mode, m.name)
    if band is not profile:
        log.info("Remix: Melodie und Akkorde wie im Stil %s bei %s BPM", profile.name, melody_bpm or bpm)

    sung = {**_default_lyrics(), **(lyrics or {})}
    imported_melody = {kind: m.imported(mel) for kind, mel in (imported_melody or {}).items()
                       if mel and kind in structure}
    longest = {}                 # die meisten Silben je Sektionsart, auch aus „[Verse 2]“
    for name, words in sung.items():
        longest[kind_of(name)] = max(longest.get(kind_of(name), 0), len(words))
    steps = 12 if m.native else 16                       # Sechzehntel pro Takt, in dem die Melodie entsteht
    min_bars = {kind: max(required_bars(longest.get(kind, 0), steps),
                          imported_bars(imported_melody.get(kind, []), steps / 4))
                for kind in set(structure) if section_config.get(kind, {}).get("has_vocals", True)}
    plan = build_plan(profile, melody_bpm or bpm, structure, key, mode, section_config, dice.part("chords"), min_bars,
                      custom_chords=custom_chords, rerolls=dice.rerolled_kinds("chords"), meter=m.name,
                      spice=float(extras.get("chord_spice", 0.0)), spice_seed=dice.label("chords") + ":spice",
                      own_chords="style_chords" in extras, split="jpop_idol_split" in extras,
                      turn=produzent.turn(producer, mode, dice.label("chords")), taste=extras.get("taste"),
                      blend=(*extras["blend"], dice.label("blend")) if extras.get("blend") else ())
    if vocal_range:
        plan.vocal_range = tuple(vocal_range)
    tension = spannung.apply(plan, extras.get("tension"))       # 1.6.0: die gezeichnete Spannungskurve
    if extras.get("tension"):
        log.info("Spannungskurve: %s", spannung.describe(tension))
    real = m.plan(plan)          # Sektionen und Akkorde an ihren Plätzen im Takt
    shape = None
    if "melody_shape" in extras:                 # 1.12.0: jede Melodie mit eigener Gestalt (gestalt.py)
        import gestalt
        again = {key.partition(":")[2]: n for key, n in dice.variations.items() if key.startswith("melody:")}
        shape = gestalt.choose(profile.name, dice.label("melody"), again)
        log.info("Melodie-Gestalt: %s", shape.describe())
    chorus_groove = None
    if "chorus_rhythm" in extras and not m.native:      # 1.16.0 Nr. 1: eigener Refrain-Rhythmus (refrain_rhythmus.py)
        import refrain_rhythmus
        chorus_groove = refrain_rhythmus.choose(profile.name, dice.label("melody"), dice.variations.get("melody:Chorus", 0))
        extras = {**(extras if isinstance(extras, dict) else dict.fromkeys(extras, True)), "chorus_rhythm": chorus_groove}
        log.info("Refrain-Rhythmus: %s", chorus_groove.describe())
    melody = write_vocal_melody(real if m.native else plan, sung, dice.part("melody"),
                                rerolls=dice.rerolled_kinds("melody"), imported=imported_melody, motifs=motifs,
                                singable=singable, extras=extras, shape=shape)
    _apply_edits(melody, melody_edits or {}, melody_lengths or {})
    band, character = _styled_band(band, extras, dice, producer)
    for done in {id(plan): plan, id(real): real}.values():   # ab hier spielt die Band (im Remix ein anderer Stil)
        done.style, done.bpm = band, bpm
    profile = band
    vocal_notes = m.band_vocal(melody)       # so hören Band und Lead die Melodie: in Vierer-Takten
    sung_notes = m.vocal(melody)             # so wird sie gesungen: im Takt

    arrangement = describe_arrangement(plan)
    if arrangement:
        log.info("Ablauf: %s", ", ".join(arrangement))

    events = {inst: [] for inst in INSTRUMENTS}
    contexts = {inst: {"vocal": vocal_notes} for inst in PARTS}
    contexts["bass"]["lively"] = lively_bass and dice.label("bass")      # eigener Zufall: aus = wie bisher
    contexts["bass"]["own_pattern"] = "bass_pattern" in extras           # 1.17.0: volle_band.py
    contexts["guitar"]["strums"] = guitar_strums and dice.label("guitar")
    contexts["counter"]["room"] = "vocal_room" in extras         # 1.7.0: die Gegenstimme eine Oktave unter dem Gesang
    drummer = grooves.for_song(bpm, dice.label("drums")) if real_grooves and swing < GROOVE_SWING_UNTIL else None
    if drummer is not None and "tight_band" in extras:
        import bandmuster
        drummer.fit = lambda phrase: bandmuster.suits(phrase, profile.name)
    riff = riffs.compose(plan, random.Random(dice.label("melody") + ":riff"), m.drop) if "intro_riff" in extras else None
    written = None               # der Band-Groove der Sektion (bandmuster.Score)
    own_styles = {inst for inst, name in (instrument_styles or {}).items() if name and name != "default"}
    drops = []                   # 3/4: (Anfang, Ende, ausfallender Schlag) je Teil der Sektion, für das Schlagzeug
    chosen_parts = extras.get("part_instruments") or {}      # 1.13.0: wer in welchem Vorkommen spielt (Werkstatt)
    seen = {}
    for sec in plan.sections:
        seen[sec.kind] = seen.get(sec.kind, 0) + 1
        rngs = {inst: dice.section(inst, sec.kind, seen[sec.kind]) for inst in INSTRUMENTS}
        chosen = chosen_parts.get(spannung.key(sec.kind, seen[sec.kind]))
        for piece in _pieces(sec):
            if "musical_coherence" in extras:
                import ensemble
                groove = "halftime" if piece.feel == "halftime" else profile.groove(sec.kind)
                if "anison_grooves" in extras:
                    groove = anison.groove_for(piece, profile.name, bpm, groove, dice.label("drums"))
                rhythm_drums = [] if piece.feel == "breakdown" else drum_section(
                    piece, groove, rngs["drums"], drummer)
                shared = ensemble.rhythm(piece, rhythm_drums)
                contexts["bass"]["rhythm"] = shared
                if "tight_band" in extras:                   # 1.17.0: alle Stimmen aus einem Groove (bandmuster.py)
                    import bandmuster
                    written = bandmuster.choose(piece, rhythm_drums if groove != "build" else [], profile.name,
                                                dice.label("drums"))
                    contexts["bass"]["band"] = written if own_styles.isdisjoint(("bass",)) else None
            for inst, part in PARTS.items():
                if chosen is not None and inst not in chosen:
                    continue
                pattern = _pattern(profile, piece, inst, instrument_styles)
                if not pattern and chosen is not None and piece.feel != "breakdown":
                    pattern = _borrowed(profile, inst, instrument_styles)
                for single in (pattern or "").split("+"):
                    if single and written and inst not in own_styles and inst != "bass" and \
                            bandmuster.plays(inst, single):
                        events[inst] += bandmuster.play(inst, single, piece, written, plan, contexts[inst])
                    elif single:
                        events[inst] += part(single, piece, plan, rngs[inst], contexts[inst])
            lead = _pattern(profile, piece, "melody") if chosen is None or "melody" in chosen else None
            if lead == "hook" and riff is not None:
                events["melody"] += riffs.play(riff, piece, final=piece.end >= plan.total_beats - 1e-6)
            elif lead == "hook":
                events["melody"] += lead_hook(piece, plan, vocal_notes)
            elif lead == "solo":
                events["melody"] += lead_solo(piece, plan, vocal_notes, rngs["melody"])
            if riff is not None and sec.kind == "Chorus" and sec.is_last_of_kind and piece.end >= sec.end - 1e-6:
                events["melody"] += riffs.last_chorus(riff, sec)
            drums_play = chosen is None or "drums" in chosen
            if piece.feel == "breakdown":
                if drums_play:
                    events["drums"] += lead_in(piece, rngs["drums"])
                drops.append((piece.start, piece.end, m.drop))
            else:
                groove = "halftime" if piece.feel == "halftime" else profile.groove(sec.kind)
                if "anison_grooves" in extras:
                    groove = anison.groove_for(piece, profile.name, bpm, groove, dice.label("drums"))
                beats = rhythm_drums if "musical_coherence" in extras else \
                    drum_section(piece, groove, rngs["drums"], drummer)
                if drums_play:
                    events["drums"] += beats
                drops.append((piece.start, piece.end, meters.drum_drop(GROOVES.get(groove, {})) if m.native else None))

    if "anison_grooves" in extras:
        done = anison.apply(plan, events, profile.name, bpm, dice.label("drums"))
        log.info("Anison: %d Wirbel in den Refrain, %d Becken-Stopps", len(done["rolls"]), len(done["stops"]))
    if "bass_runs" in extras:
        import bass_runs
        done = bass_runs.apply(plan, events, dice.label("bass"), profile.name)
        log.info("Bass: %d Läufe, %d Fills, %d Oktaven, %d Funk-Oktaven", done["runs"], done["fills"],
                 done["octaves"], done["funk"])
    if "section_buildup" in extras:
        import buildup
        done = buildup.apply(plan, events)
        log.info("Aufbau: Strophe beginnt allein: %s, Schicht mehr in %d Refrains, %d Strophen atmen nach dem "
                 "Höhepunkt durch", done["verse"] is not None, len(done["choruses"]), len(done["breaths"]))
    if "chorus_lift" in extras:
        import chorus_lift
        done = chorus_lift.apply(plan, events)
        log.info("Refrains steigern sich: erster schlanker: %s, letzter voll: %s (Oktave in %s)",
                 done["lean"] is not None, done["full"] is not None, ", ".join(done["layers"]) or "keinem")
    if "kime" in extras:
        import kime
        done = kime.apply(plan, events, dice.label("drums"), profile.name)
        log.info("Kime in %d Takten, %d Stopps, %d Läufe am Phrasenende", len(done["kime"]), len(done["stops"]),
                 len(done["fills"]))
    _breaks_before_chorus(plan, events)
    if "band_runs" in extras:
        import band_runs
        done = band_runs.apply(plan, events, vocal_notes, dice.label("piano"))
        log.info("Läufe: %d Klavierläufe, %d Glissandi, %d Streicherläufe, %d Refrains mit Klavier-Hook",
                 done["runs"], done["glissandi"], done["strings"], done["hooks"])
    if tension["thin"]:
        log.info("Spannungskurve: %d Töne der Schmuck-Instrumente fallen in leisen Sektionen weg",
                 spannung.thin(events, tension["thin"]))
    musical_report = {}
    if "tight_band" in extras:
        import zusammenspiel
        done = zusammenspiel.apply(plan, events, own_styles)
        log.info("Zusammenspiel: %s", done)
    if "musical_coherence" in extras:
        import ensemble
        import volle_band
        from musicality import harmony_scores
        band_under_vocals = volle_band.arrange if "full_band" in extras else ensemble.arrange
        musical_report = {**harmony_scores(vocal_notes, plan), **band_under_vocals(plan, events, vocal_notes)}
        musical_report["ensemble"] = ensemble.score(events, vocal_notes)
        log.info("Musikalischer Zusammenhang: %s", musical_report)
    _final_chord(plan, events)
    if character is not None:
        import song_character
        song_character.finish(plan, events, character, DRUM_TRACKS)
    if chosen_parts:
        log.info("Werkstatt: eigene Besetzung in %s, %d Töne fallen weg", ", ".join(sorted(chosen_parts)),
                 _keep_chosen(plan, events, chosen_parts))
    _spread_stereo(plan, profile, events, instrument_styles)
    if "band_groove" in extras:
        import groove_feel
        moved = groove_feel.apply(events, plan.total_beats - BEATS_PER_BAR,
                                 already_following=("bass",) if "musical_coherence" in extras else ())
        log.info("Band im Groove: %d Töne mit dem Schlagzeuger verschoben", sum(moved.values()))
    tag = produzent.tag_notes(producer, plan.tonic, plan.mode)
    if tag:
        events["bells"] += [Ev(at, length, pitch, vel) for at, pitch, length, vel in tag]
        log.info("Produzent: Tag von %s am Anfang", producer.name)
    events = _into_meter(m, events, drops)
    rit = rits.window(real, profile.name) if ritardando else None
    if rit:
        _fermata(events, rit[1])
        log.info("Ritardando ab Schlag %g, Schlussakkord mit Fermate", rit[0])
    clock = rits.warp(rit, m.quarters_per_beat)

    tracks = {}
    for inst in INSTRUMENTS:
        swung = 0.0 if inst == "drums" and drummer is not None else swing     # der Schlagzeuger hat sein Timing
        tracks[inst] = _to_notes(events[inst], bpm, inst, dice.label(inst), swung, jitter_scale, clock)
    out_dir = output_dir or _default_output()
    os.makedirs(out_dir, exist_ok=True)
    for inst in INSTRUMENTS:
        _write_midi(os.path.join(out_dir, f"{inst}.mid"), inst, events[inst], tracks[inst], profile, bpm, m, rit)
    vocal_track = [pretty_midi.Note(velocity=100, pitch=n.pitch, start=n.start * 60 / bpm,
                                    end=(n.start + n.dur) * 60 / bpm) for n in sung_notes]
    _write_simple_midi(os.path.join(out_dir, "vocal_melody.mid"), vocal_track, profile.programs["melody"], bpm, m,
                       rit)

    data, syllables = melody_data(sung_notes)
    tracks["harmony_data"], tracks["harmony_silben"] = melody_data(
        harmony_line(real, sung_notes, coherent="musical_coherence" in extras))
    tracks["vocal_melody"] = vocal_track
    if character is not None or band.voices != get_style(band.name).voices:
        tracks["voices"] = band.voices          # die Synth-Stimmen des Songs (Charakter), für rendering.py
    tracks["melody_data"] = data
    tracks["silben"] = syllables
    tracks["plan"] = real
    tracks["character"] = character          # 1.5.0: der Verlauf merkt ihn sich für die Daumen (geschmack.py)
    tracks["melody_shape"] = shape           # 1.12.0: für den Steckbrief des Songs
    tracks["chorus_rhythm"] = chorus_groove   # 1.16.0
    tracks["musical_report"] = musical_report
    if "musical_coherence" in extras:
        from musicality import melody_features
        tracks["melody_features"] = {sec.kind: melody_features([n for n in sung_notes if sec.start <= n.start < sec.end])
                                    for sec in real.sections if sec.has_vocals and sec.occurrence == 1}
    bars = sum(sec.bars for sec in plan.sections) * m.bars_per_bar
    log.info("Song: %d Takte, %.0f Sekunden", bars, real.total_beats * 60 / bpm)
    return tracks


BREAKDOWN_ENERGY = 0.4


def _styled_band(band, extras: dict, dice: "Dice", producer=None) -> tuple:
    """1.4.0: die Band mit dem Arrangement ihres Stils (style_dna) und dem eigenen Charakter des Songs
    (song_character); 1.5.0 mit dem Erkennungsklang des Produzenten (produzent.py). Rückgabe: (StyleProfile,
    Charakter oder None)."""
    from dataclasses import replace as changed
    if "style_arrangement" in extras:
        band = changed(band, parts=style_dna.arranged(band.parts, band.name))
    if "jpop_idol_split" in extras:
        band = style_dna.split(band)
    if "vocal_room" in extras:                    # 1.7.0: weniger Flächen unter der Stimme
        band = changed(band, parts=style_dna.room_for_voice(band.parts, band.name))
    character = None
    if "song_character" in extras:
        import song_character
        character = song_character.choose(band.name, dice.label("character"), split="jpop_idol_split" in extras,
                                          taste=extras.get("taste"), arc="dynamic_arc" in extras,
                                          coherent="musical_coherence" in extras, variety="sound_variety" in extras)
        band = song_character.apply(band, character)
        log.info("Charakter: %s", character.describe())
    # 1.12.0: mit „Klangvielfalt je Song“ spielen die Glocken den Klang des Songs; der Erkennungsklang des Produzenten
    # gilt für sie nur noch mit dem Schalter producer_bells (der Tag behält seine vier Töne)
    if producer and producer.sound and ("producer_bells" in extras or "sound_variety" not in extras):
        band = changed(band, programs={**band.programs, "bells": producer.sound})
    if extras.get("blend"):
        name, share = extras["blend"]
        other = get_style(name)
        if "style_arrangement" in extras:
            other = changed(other, parts=style_dna.arranged(other.parts, other.name))
        if "jpop_idol_split" in extras:
            other = style_dna.split(other)
        band, taken, moved = style_dna.blend(band, other, share, dice.label("blend"))
        log.info("Stil-Mischung: %d %% %s, Instrumente %s, Groove in %s", round(share * 100), name, ", ".join(taken),
                 ", ".join(moved) or "keiner Sektion")
    return band, character


def _pieces(sec) -> list:
    """
    Die Sektion, wie die Band sie spielt: meist am Stück, bei Breakdown oder Halftime-Anfang in zwei Teilen.
    Der erste Teil trägt feel, der zweite spielt normal und setzt mit Crash wieder ein.
    """
    if not sec.feel or sec.resume is None:
        return [sec]
    bars = int(round((sec.resume - sec.start) / BEATS_PER_BAR))
    first = replace(sec, bars=bars, chords=[c for c in sec.chords if c.start < sec.resume], next_kind=sec.kind,
                    resume=None, energy=BREAKDOWN_ENERGY if sec.feel == "breakdown" else sec.energy)
    second = replace(sec, start=sec.resume, bars=sec.bars - bars, chords=[c for c in sec.chords if c.start >= sec.resume],
                     prev_kind=sec.kind, feel="", resume=None)
    return [first, second]


def _piece_at(plan, beat: float):
    pieces = _pieces(plan.section_at(beat))
    return next((p for p in pieces if p.start <= beat < p.end), pieces[-1])


def _apply_edits(vocal_notes: list, edits: dict, lengths: dict = None) -> None:
    """Von Hand geänderte Töne (Höhe, Länge) übernehmen; Band, zweite Stimme und Chor folgen ihnen. Ein längerer
    Ton endet spätestens, wo der nächste beginnt."""
    from settings import edit_key
    lengths = lengths or {}
    changed = 0
    for i, n in enumerate(vocal_notes):
        key = edit_key(n.start)
        pitch, length = edits.get(key), lengths.get(key)
        if pitch is not None:
            n.pitch = pitch
        if length is not None:
            following = [m.start for m in vocal_notes[i + 1:] if m.start > n.start]
            n.dur = min(length, min(following) - n.start) if following else length
        changed += pitch is not None or length is not None
    if edits or lengths:
        log.info("Geänderte Töne in der Melodie: %d von %d", changed, len(set(edits) | set(lengths)))


class Dice:
    """
    Der Zufall des Songs, aufgeteilt nach Teil und Sektion: was ein Teil in einer Sektion würfelt, ändert nichts
    an den anderen Teilen und Sektionen. Ein Zähler in variations ("bass" oder "bass:Chorus") gibt dem Teil im
    ganzen Song oder nur in dieser Sektionsart einen neuen Zufall.
    """

    def __init__(self, base: int, variations: dict):
        self.base = base
        self.variations = variations

    def label(self, part: str) -> str:
        return f"{self.base}:{part}:{int(self.variations.get(part, 0))}"

    def part(self, part: str) -> random.Random:
        return random.Random(self.label(part))

    def section(self, part: str, kind: str, occurrence: int) -> random.Random:
        """Der Zufall eines Teils in einer Sektion (occurrence: der wievielte Refrain usw.)."""
        again = int(self.variations.get(f"{part}:{kind}", 0))
        return random.Random(f"{self.label(part)}:{kind}{occurrence}:{again}")

    def rerolled_kinds(self, part: str) -> dict:
        """{Sektionsart: neuer Zufall} für die Sektionsarten, in denen dieser Teil neu gewürfelt wurde."""
        out = {}
        for key, n in self.variations.items():
            name, _, kind = key.partition(":")
            if name == part and kind:
                out[kind] = random.Random(f"{self.label(part)}:{kind}:{int(n)}")
        return out


def _default_output() -> str:
    import config
    return config.OUTPUT_ORDNER


# Sektionen, in denen ein Instrument mitspielt, das der Stil sonst gar nicht nutzt, wenn man ihm eine Spielweise gibt
FULL_BAND = ("Intro", "Interlude", "PreChorus", "Chorus", "Outro")


def _pattern(profile, sec, inst: str, overrides: dict = None):
    """Spielweise eines Instruments in einer Sektion (oder einem Teil aus _pieces): die vom Stil, oder die in der
    App gewählte."""
    pattern = profile.part(sec.kind, inst, sec.occurrence, sec.is_last_of_kind, sec.feel)
    chosen = (overrides or {}).get(inst)
    if not chosen or chosen == "default":
        return pattern
    if pattern:
        return chosen
    unused_by_style = not any(parts.get(inst) for parts in profile.parts.values())
    return chosen if unused_by_style and sec.kind in FULL_BAND else None


# Woher ein Instrument seine Spielweise nimmt, wenn es in einem Part spielen soll, in dem der Stil es nicht einsetzt
BORROW_FROM = ("Chorus", "Verse", "PreChorus", "Bridge", "Intro", "Outro")


def _borrowed(profile, inst: str, overrides: dict = None):
    """1.13.0: die Spielweise eines Instruments für einen Part, in dem der Stil es nicht einsetzt, das es aber nach
    der Werkstatt spielen soll: die in der App gewählte, sonst die aus dem Refrain (oder der ersten Sektion, in der der
    Stil es spielt). None, wenn der Stil das Instrument gar nicht kennt."""
    own = (overrides or {}).get(inst)
    if own and own != "default":
        return own
    for kind in BORROW_FROM:
        for name in (kind, f"{kind}:2", f"{kind}:last"):
            found = (profile.parts.get(name) or {}).get(inst)
            if found:
                return found
    return next((parts[inst] for name, parts in profile.parts.items()
                 if name != "breakdown" and (parts or {}).get(inst)), None)


def _keep_chosen(plan, events: dict, chosen_parts: dict) -> int:
    """1.13.0: in Parts mit eigener Besetzung (Werkstatt) schweigen alle anderen Instrumente, auch was Läufe, Fills
    und der Schlussakkord nachträglich hineingeschrieben haben. Rückgabe: so viele Töne fallen weg."""
    windows = {}
    for sec in plan.sections:
        chosen = chosen_parts.get(spannung.key(sec.kind, sec.occurrence))
        if chosen is None:
            continue
        for inst in INSTRUMENTS:
            if inst not in chosen:
                windows.setdefault(inst, []).append((sec.start, sec.end))
    dropped = 0
    for inst, spans in windows.items():
        evs = events.get(inst)
        if not evs:
            continue
        kept = [e for e in evs if not any(a - 1e-6 <= e.start < b - 1e-6 for a, b in spans)]
        dropped += len(evs) - len(kept)
        evs[:] = kept
    return dropped


def _breaks_before_chorus(plan, events: dict) -> None:
    """Der letzte Schlag vor dem Refrain gehört dem Schlagzeug-Fill und dem Gesang: die Band setzt kurz aus."""
    for sec in plan.sections:
        if sec.next_kind != "Chorus" or sec.kind not in ("PreChorus", "Build-up"):
            continue
        cut = sec.end - 1.0
        for inst, evs in events.items():
            if inst in ("drums", "melody"):
                continue
            kept = []
            for e in evs:
                if cut - 1e-6 <= e.start < sec.end:
                    continue
                if e.start < cut < e.start + e.dur and e.start >= sec.start:
                    e.dur = cut - e.start
                kept.append(e)
            events[inst] = kept


def _final_chord(plan, events: dict) -> None:
    """Im letzten Takt klingt nur noch der Schlussakkord aus."""
    last = plan.sections[-1]
    if last.kind not in ("Outro", "Chorus"):
        return
    downbeat = last.end - BEATS_PER_BAR
    for inst, evs in events.items():
        kept = []
        for e in evs:
            if e.start > downbeat + 0.02:
                continue
            if abs(e.start - downbeat) <= 0.02 and inst not in DRUM_TRACKS:
                e.dur = BEATS_PER_BAR
            kept.append(e)
        if inst == "perc":
            kept = [e for e in kept if e.start < downbeat - 1e-6]
        if inst == "drums":
            kept = [e for e in kept if e.start < downbeat - 1e-6 or e.pitch in (KICK, CRASH)]
            if not any(abs(e.start - downbeat) <= 0.02 and e.pitch == CRASH for e in kept):
                kept.append(Ev(downbeat, 2.0, CRASH, 110))
        events[inst] = kept


def _fermata(events: dict, final: float) -> None:
    """Der Schlussakkord (ab Schlag final) klingt FERMATA-mal so lang; das Becken klingt von selbst aus."""
    for inst, evs in events.items():
        if inst in DRUM_TRACKS:
            continue
        for e in evs:
            if abs(e.start - final) <= 0.02:
                e.dur *= rits.FERMATA


def _spread_stereo(plan, profile, events: dict, overrides: dict = None) -> None:
    """Gitarren doppelt eingespielt links und rechts, Becken und Hi-Hats neben Kick und Snare."""
    for e in events["drums"]:
        if e.pitch in (HAT, PEDAL_HAT, OPEN_HAT, TAMBOURINE):
            e.layer = "hats"
        elif e.pitch in (CRASH, RIDE):
            e.layer = "cymbals"
        elif e.pitch in TOMS:
            e.layer = "toms"
    doubled = []
    for e in events["guitar"]:
        if _pattern(profile, _piece_at(plan, e.start), "guitar", overrides) in DOUBLE_TRACKED:
            e.layer = "left"
            doubled.append(Ev(e.start, e.dur, e.pitch, max(1, e.vel - 6), "right"))
    events["guitar"] += doubled


def _into_meter(m, events: dict, drops: list) -> dict:
    """Alle Ereignisse an ihren Platz im Takt (meter.py); das Schlagzeug lässt je Sektion den Schlag aus, der zu
    seinem Groove passt (drops)."""
    if m.plain:
        return events
    out = {inst: m.events(evs) for inst, evs in events.items()}
    if m.native:
        out["drums"] = []
        for e in events["drums"]:
            drop = next((d for start, end, d in drops if start - 1e-6 <= e.start < end - 1e-6 and d is not None), None)
            out["drums"] += m.events([e], drop)
    return out


def _to_notes(evs: list, bpm: float, inst: str, label: str, swing: float, jitter_scale: float,
              clock=None) -> list:
    """Schläge in Sekunden, mit Swing und kleinen Ungenauigkeiten. Jeder Ton würfelt für sich (label, Zeit, Höhe),
    damit ein neu gewürfelter Refrain die Töne in den anderen Sektionen nicht verschiebt. clock: Schlag → Schlag im
    Songtempo, wenn das Tempo sich ändert (ritardando.warp)."""
    spb = 60.0 / bpm
    spread = TIMING_SPREAD.get(inst, 0.004) * jitter_scale
    notes = []
    for e in sorted(evs, key=lambda e: (e.start, e.pitch)):
        rng = random.Random(f"{label}:{e.start:.4f}:{e.pitch}:{e.layer}")
        beat = e.start
        sixteenth = beat * 4
        if abs(sixteenth - round(sixteenth)) < 1e-6 and round(sixteenth) % 2 == 1:
            beat += swing * SWING_MAX * 0.5
        jitter = max(-2.5 * spread, min(2.5 * spread, rng.gauss(0.0, spread))) if spread else 0.0
        if clock is None:
            start = max(0.0, beat * spb + jitter)
            end = start + max(e.dur * spb, 0.02)
        else:
            start = max(0.0, clock(beat) * spb + jitter)
            end = start + max((clock(beat + e.dur) - clock(beat)) * spb, 0.02)
        vel = max(1, min(127, e.vel + rng.randint(-4, 4)))
        notes.append(pretty_midi.Note(velocity=vel, pitch=int(e.pitch), start=start, end=end))
    return notes


def _midi(bpm: float, m=meters.FOUR, rit: tuple = None) -> pretty_midi.PrettyMIDI:
    """Eine leere MIDI-Datei mit Tempo und Takt (im 6/8-Takt zählt bpm die punktierten Viertel); mit rit die
    Tempowechsel des Ritardandos."""
    pm = pretty_midi.PrettyMIDI(initial_tempo=bpm * m.quarters_per_beat)
    if rit:
        res = pm.resolution
        pm._tick_scales += [(int(round(beat * m.quarters_per_beat * res)), 60.0 / (tempo * res))
                            for beat, tempo in rits.tempo_points(rit, bpm, m.quarters_per_beat)]
        pm._update_tick_to_time(pm._tick_scales[-1][0] + 1)     # Sekunden → Ticks über die Tempowechsel hinweg
    if not m.plain:
        pm.time_signature_changes.append(pretty_midi.TimeSignature(m.numerator, m.denominator, 0.0))
    return pm


def _write_midi(path: str, inst: str, evs: list, notes: list, profile, bpm: float, m=meters.FOUR,
                rit: tuple = None) -> None:
    """Eine Spur pro Klang: Unterspuren (z. B. Pad im Synth-Kanal) bekommen ihr eigenes Programm."""
    pm = _midi(bpm, m, rit)
    ordered = sorted(evs, key=lambda e: (e.start, e.pitch))
    layers = {}
    for e, n in zip(ordered, notes):
        layers.setdefault(e.layer, []).append((e, n))
    if not layers:
        layers[""] = []
    for layer, pairs in layers.items():
        if inst == "drums":
            program, is_drum = profile.drum_kit, True
        elif inst == "perc":
            program, is_drum = profile.program("perc"), True
        else:
            # Unterspuren mit eigenem Klang: Pad, Pizzicato usw. für alle Stile, das Solo je nach Stil
            program, is_drum = LAYER_PROGRAMS.get(layer, profile.programs.get(layer, profile.program(inst))), False
        name = TRACK_NAMES[inst] + (f" {layer}" if layer else "")
        track = pretty_midi.Instrument(program=program, is_drum=is_drum, name=name)
        track.notes = [n for _, n in pairs]
        track.pitch_bends = _slides(pairs)
        if layer in LAYER_PAN:
            track.control_changes.append(pretty_midi.ControlChange(number=10, value=LAYER_PAN[layer], time=0.0))
        pm.instruments.append(track)
    pm.write(path)


def _slides(pairs: list) -> list:
    """Pitch-Bends für Töne, die hineingleiten (Ev.slide): erst daneben, dann in SLIDE_SECONDS auf den Ton."""
    bends = []
    for e, n in pairs:
        if not e.slide:
            continue
        semitones = max(-2, min(2, e.slide))
        for k in range(SLIDE_STEPS + 1):
            share = 1 - k / SLIDE_STEPS
            value = round(semitones / 2 * 8191 * share * share)     # erst schnell, dann sanft ankommen
            bends.append(pretty_midi.PitchBend(value, max(0.0, n.start - 0.002) + k * SLIDE_SECONDS / SLIDE_STEPS))
    return bends


def _write_simple_midi(path: str, notes: list, program: int, bpm: float, m=meters.FOUR, rit: tuple = None) -> None:
    pm = _midi(bpm, m, rit)
    track = pretty_midi.Instrument(program=program, name="Vocal Melody")
    track.notes = notes
    pm.instruments.append(track)
    pm.write(path)

