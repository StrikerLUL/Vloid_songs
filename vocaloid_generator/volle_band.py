# volle_band.py – die Band spielt weiter, während gesungen wird (1.17.0, Schalter full_band und bass_pattern)
#
# Seit 1.9 räumt ensemble.arrange der Stimme Platz ein, indem es Töne löscht: die Gegenstimme verschwand fast ganz
# (sie antwortet auf gehaltenen Tönen, und die galten als Überschneidung), Synths und Glocken spielten nur noch in den
# Gesangspausen, und aus Akkorden fehlten einzelne Töne. Der Song klang leer und flackerte. Hier bleibt jeder Ton:
#   Reibung: liegt ein Ton eine kleine oder große Sekunde neben dem Gesang, wandert er eine Oktave oder auf den
#            nächsten freien Akkordton. Geht das nicht, spielt er leiser.
#   Rollen:  was nicht die Hauptbegleitung ist, spielt unter dem Gesang leiser, aber durchgehend gleich.
#   Fläche:  Refrains und zweite Strophen ohne gehaltenen Klang bekommen eine leise Fläche (Synth oder Streicher).
# Der Bass spielte seit 1.9 nur auf den Schlägen der Bassdrum. Jetzt spielt er das Muster seines Stils (Achtel,
# Synkopen, Oktaven) und bleibt an der Bassdrum: Töne neben einem Kick rasten auf ihm ein und sind dort betont.
import random

ROCKS = ("Rock", "J-Pop Energy", "Dark Vocaloid", "Wafuu-Rock")
HARMONY = ("piano", "guitar", "synth", "brass", "strings", "choir")
DECORATION = ("counter", "bells", "melody")
SUSTAINED = ("strings", "synth", "choir", "piano")
ROLE_VEL = {"primary": 1.0, "harmony": 0.88, "strings": 0.85, "choir": 0.8, "counter": 0.8, "bells": 0.72,
            "melody": 0.7}
BUSY = 0.6                   # bewegte Verzierungen, die mitten in gesungene Silben fallen, treten so weit zurück
CLASH_BEATS = 0.25           # kürzer stört eine Reibung nicht
CLASH_VEL = 0.55             # findet der Ton keinen freien Platz, bleibt er so leise stehen
REACH = (40, 98)             # tiefer matscht es, höher piept es
PAD_BEATS = 2.0              # ab dieser Länge ist ein Ton eine Fläche
PAD_SHARE = 0.4              # so viel der Sektion muss klingen, damit keine Fläche dazukommt
PAD_MIN_ENERGY = 0.4
PAD_VEL = 0.6
KICK_SNAP = 0.1              # Schläge: so nah am Kick rastet der Bass ein
STRONG_KICK = 85             # ein so lauter Kick ohne Basston bekommt einen


# ── Bass ─────────────────────────────────────────────────────────────────────────
def bass(pattern: str, section, plan, rng: random.Random, context: dict) -> list:
    """Das Muster des Stils, an die Bassdrum gebunden. context["rhythm"]: {"kicks": [(Schlag, Stärke)], ...}."""
    from parts import Ev, _bass_pitch, _vel
    from parts import bass as play
    shared = context.pop("rhythm")
    try:
        written = context.get("band")
        import bandmuster
        if written and bandmuster.plays("bass", pattern):
            notes = bandmuster.bass(pattern, section, written, context)
        else:
            notes = play(pattern, section, plan, rng, context)
    finally:
        context["rhythm"] = shared
    kicks = [(t, v) for t, v in shared["kicks"] if section.start <= t < section.end]
    taken = set()
    for e in notes:
        near = min(kicks, key=lambda k: abs(k[0] - e.start), default=None)
        if near and abs(near[0] - e.start) <= KICK_SNAP and near[0] not in taken:
            taken.add(near[0])
            end = e.start + e.dur
            e.start, e.dur = near[0], max(0.1, end - near[0])
            e.vel = min(127, round(e.vel * (1.0 + 0.0012 * max(near[1] - 60, 0))))
        else:
            e.vel = max(1, round(e.vel * 0.92))
    for t, v in kicks:
        if v >= STRONG_KICK and t not in taken and not any(abs(e.start - t) < 0.2 for e in notes):
            pitch = _bass_pitch(section.chord_at(t).bass_pc, context.get("bass"))
            notes.append(Ev(t, 0.45, pitch, _vel(section, 0.85)))
    notes.sort(key=lambda e: e.start)
    for i, e in enumerate(notes):                # einstimmig, und kein Grundton liegt unter dem nächsten Akkord
        stops = [s.start for s in section.chords if s.start > e.start + KICK_SNAP]
        if i + 1 < len(notes):
            stops.append(notes[i + 1].start)
        end = min([e.start + e.dur] + stops)
        e.dur = max(0.05, end - e.start)
    return notes


# ── Begleitung unter dem Gesang ──────────────────────────────────────────────────
def _clashes(pitch: int, start: float, end: float, sung: list) -> bool:
    return any(abs(pitch - n.pitch) in (1, 2) and min(end, n.start + n.dur) - max(start, n.start) >= CLASH_BEATS
               for n in sung)


def _free_pitch(event, chord, sung: list, together: set):
    """Eine Oktave höher oder tiefer, sonst der nächste Akkordton ohne Reibung, den das Instrument nicht schon spielt."""
    end = event.start + event.dur
    octaves = [event.pitch + 12, event.pitch - 12] if event.pitch < 66 else [event.pitch - 12, event.pitch + 12]
    tones = sorted((p for p in range(event.pitch - 9, event.pitch + 10) if p % 12 in chord.pcs),
                   key=lambda p: abs(p - event.pitch))
    for p in tones[:3] + octaves + tones[3:]:
        if REACH[0] <= p <= REACH[1] and p not in together and not _clashes(p, event.start, end, sung):
            return p
    return None


def arrange(plan, events: dict, vocal: list) -> dict:
    """Wie ensemble.arrange, aber ohne Töne zu löschen. Rückgabe: {"moved", "softened", "pads"}."""
    primary = "guitar" if plan.style.name in ROCKS and events.get("guitar") else "piano"
    done = {"moved": 0, "softened": 0, "pads": 0, "removed": 0}
    notes = sorted(vocal, key=lambda n: n.start)
    for sec in plan.sections:
        sung = [n for n in notes if n.start < sec.end and n.start + n.dur > sec.start]
        if not sung:
            continue
        done["pads"] += _pad(plan, sec, events)
        for key in HARMONY + DECORATION:
            mine = [e for e in events.get(key, ()) if sec.start <= e.start < sec.end]
            role = "primary" if key == primary else key if key in ROLE_VEL else "harmony"
            chords = {}
            for e in mine:
                chords.setdefault(round(e.start, 3), set()).add(e.pitch)
            for e in mine:
                end = e.start + e.dur
                over = [n for n in sung if n.start < end and n.start + n.dur > e.start]
                factor = ROLE_VEL[role]
                if over and _clashes(e.pitch, e.start, end, over):
                    together = chords[round(e.start, 3)]
                    found = _free_pitch(e, sec.chord_at(e.start), over, together)
                    if found is None:
                        factor *= CLASH_VEL
                        done["softened"] += 1
                    else:
                        together.discard(e.pitch)
                        together.add(found)
                        e.pitch = found
                        done["moved"] += 1
                if key == "counter" and e.dur < 1 and any(e.start - 0.3 <= n.start < end for n in over):
                    factor *= BUSY
                if factor != 1.0:
                    e.vel = max(1, round(e.vel * factor))
    return done


def _pad(plan, sec, events: dict) -> int:
    """Eine leise Fläche, wo Refrain, Pre-Chorus oder eine spätere Strophe keinen gehaltenen Klang hat."""
    from parts import strings, synth
    if sec.feel == "breakdown" or sec.energy < PAD_MIN_ENERGY or sec.kind in ("Rap", "Spoken", "Bridge"):
        return 0
    if sec.kind == "Verse" and sec.occurrence == 1:
        return 0
    held = sum(e.dur for key in SUSTAINED for e in events.get(key, ())
               if sec.start <= e.start < sec.end and e.dur >= PAD_BEATS)
    if held >= PAD_SHARE * sec.beats:
        return 0
    free = [key for key in ("synth", "strings")
            if not any(sec.start <= e.start < sec.end for e in events.get(key, ()))]
    if not free:
        return 0
    rng = random.Random(f"fläche:{sec.start}")
    made = synth("pad", sec, plan, rng, {}) if free[0] == "synth" else strings("legato", sec, plan, rng, {})
    if sec.kind == "Verse":                      # atmet nach dem Refrain erst durch (buildup.breathe)
        made = [e for e in made if e.start >= sec.start + sec.beats / 2 - 1e-6]
    for e in made:
        e.vel = max(1, round(e.vel * PAD_VEL))
    events.setdefault(free[0], []).extend(made)
    return int(bool(made))
