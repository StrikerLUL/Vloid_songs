# zusammenspiel.py – die Instrumente hören aufeinander (1.17.0, Schalter tight_band)
#
# Letzter Schritt des Arrangements, wenn alle Töne stehen. Vier Regeln, wie sie jeder Arrangeur anwendet:
#   Rhythmus:  eine einzelne verschobene Sechzehntel, die weder das Schlagzeug noch ein anderes Instrument mitspielt,
#              klingt wie ein Fehler; sie rückt auf den nächsten Schlag der Band.
#   Bewegung:  nur ein Instrument läuft in schnellen Arpeggien, das zweite spielt halb so viele Töne, das dritte ein
#              Viertel.
#   Flächen:   eine Fläche spielt den vollen Akkord, die zweite nur ihre zwei Randtöne, die dritte nur den obersten.
#              Vorher lagen in Refrains bis zu 13 gehaltene Töne in derselben Lage.
#   Reibung:   ein Ton, der einen Halbton neben einem wichtigeren Instrument liegt, wandert auf den nächsten Akkordton.
RHYTHMIC = ("piano", "guitar", "synth", "brass", "strings")
RUNNERS = ("piano", "synth", "strings", "bells")          # wer zuerst steht, darf laufen
PADS = (("synth", "saw"), ("strings", ""), ("synth", "pad"), ("synth", ""), ("choir", ""), ("choir", "oohs"), ("brass", ""))
LEADERS = ("melody", "counter", "bass", "piano", "guitar", "strings", "synth", "brass", "choir", "bells")
FIXED = ("melody", "counter", "bass")                     # Melodien und der Bass weichen nie aus
RUN_PER_BEAT = 1.5            # so viele einzelne Töne je Schlag sind ein Lauf
PAD_BEATS = 1.9               # ab dieser Länge ist ein Ton eine Fläche
CLASH_BEATS = 0.3             # kürzere Reibungen gehen vorbei
TOGETHER = 0.06               # Schläge: so nah beieinander klingen zwei Anschläge zusammen


def _step(t: float) -> int:
    return round(t * 4)


def _mine(events: list, sec) -> list:
    return [e for e in events if sec.start - TOGETHER <= e.start < sec.end - TOGETHER]


def apply(plan, events: dict, keep=()) -> dict:
    """Ändert events. keep: Instrumente, deren Spielweise in der App gewählt ist; sie bleiben, wie sie sind.
    Rückgabe: wie viele Töne jede Regel geändert hat."""
    done = {"locked": 0, "runs_thinned": 0, "pads_thinned": 0, "clashes_moved": 0}
    for sec in plan.sections:
        done["runs_thinned"] += _one_runner(sec, events, keep)
        done["pads_thinned"] += _layer_pads(sec, events, keep)
        done["locked"] += _lock(sec, events, keep)
    done["clashes_moved"] = _settle(plan, events, keep)
    return done


def _lock(sec, events: dict, keep) -> int:
    attacks = {inst: {} for inst in RHYTHMIC}
    for inst in RHYTHMIC:
        for e in _mine(events.get(inst, ()), sec):
            attacks[inst].setdefault(_step(e.start), []).append(e)
    band = {_step(e.start) for inst in ("drums", "bass") for e in _mine(events.get(inst, ()), sec)
            if inst == "bass" or e.pitch in (35, 36, 37, 38, 39, 40)}
    moved = 0
    for inst, mine in attacks.items():
        if inst in keep:
            continue
        for step in sorted(mine):
            if step % 2 == 0 or step in band or step - 1 in mine or step + 1 in mine:
                continue                    # gerade Achtel, mitgespielt oder Teil eines Laufs
            if any(step in other for name, other in attacks.items() if name != inst):
                continue
            target = step + 1 if step + 1 in band or step - 1 not in band else step - 1
            for e in mine[step]:
                e.start = max(sec.start, e.start + (target - step) / 4)
                e.dur = max(0.1, e.dur - max(0, target - step) / 4)
                moved += 1
    return moved


def _one_runner(sec, events: dict, keep) -> int:
    removed, rank = 0, 0
    for inst in RUNNERS:
        short = [e for e in _mine(events.get(inst, ()), sec) if e.dur < 1.0 and e.layer not in ("hook", "gliss", "timp")]
        by_step = {}
        for e in short:
            by_step.setdefault(_step(e.start), []).append(e)
        single = [step for step, group in by_step.items() if len(group) == 1]
        if len(single) < RUN_PER_BEAT * sec.beats or len(single) < 0.7 * len(by_step):
            continue
        grid = (1, 2, 4)[min(rank, 2)]
        rank += 1
        if grid == 1 or inst in keep:
            continue
        gone = {id(e) for step in single if step % grid for e in by_step[step]}
        events[inst] = [e for e in events[inst] if id(e) not in gone]
        removed += len(gone)
    return removed


def _layer_pads(sec, events: dict, keep) -> int:
    removed, rank = 0, 0
    for inst, layer in PADS:
        held = {}
        for e in _mine(events.get(inst, ()), sec):
            if e.layer == layer and e.dur >= PAD_BEATS:
                held.setdefault(_step(e.start), []).append(e)
        if sum(max(e.dur for e in group) for group in held.values()) < 0.4 * sec.beats:
            continue
        rank += 1
        if rank == 1 or inst in keep:
            continue
        gone = set()
        for group in held.values():
            group.sort(key=lambda e: e.pitch)
            stay = group[-1:] if rank > 2 else [group[0], group[-1]]
            gone |= {id(e) for e in group} - {id(e) for e in stay}
        events[inst] = [e for e in events[inst] if id(e) not in gone]
        removed += len(gone)
    return removed


def rubs(low: int, high: int, root: int) -> bool:
    """Reiben sich zwei Töne? Halbton und kleine None immer, die große Septime nur, wenn unten nicht der Grundton liegt."""
    gap = high - low
    return gap in (1, 13) or (gap == 11 and low % 12 != root)


def _settle(plan, events: dict, keep) -> int:
    """Wer weiter hinten in LEADERS steht, weicht aus: auf den nächsten Dreiklangston, der mit keinem reibt."""
    from theory import pitches_in_range
    beats, moved = {}, 0

    def sounding(e):
        seen = set()
        for beat in range(int(e.start), int(e.start + e.dur) + 1):
            for other in beats.get(beat, ()):
                if id(other) not in seen:
                    seen.add(id(other))
                    if min(e.start + e.dur, other.start + other.dur) - max(e.start, other.start) >= CLASH_BEATS:
                        yield other.pitch
    for inst in LEADERS:
        mine = events.get(inst, [])
        if inst not in FIXED and inst not in keep:
            for e in mine:
                sec = next((s for s in plan.sections if s.start <= e.start < s.end), None)
                if sec is None:
                    continue
                chord = sec.chord_at(e.start)
                near = list(sounding(e))
                if not any(rubs(*sorted((e.pitch, p)), chord.root) for p in near):
                    continue
                free = [p for p in pitches_in_range(chord.triad_pcs, e.pitch - 7, e.pitch + 7)
                        if not any(rubs(*sorted((p, q)), chord.root) for q in near)]
                if free:
                    e.pitch = min(free, key=lambda p: (abs(p - e.pitch), p))
                    moved += 1
        for e in mine:
            for beat in range(int(e.start), int(e.start + e.dur) + 1):
                beats.setdefault(beat, []).append(e)
    for inst in RHYTHMIC + ("choir", "bells"):            # zwei Töne sind auf denselben gewandert: einer genügt
        seen, kept = set(), []
        for e in events.get(inst, ()):
            key = (round(e.start, 3), e.pitch, e.layer)
            if key not in seen:
                kept.append(e)
            seen.add(key)
        if inst in events:
            events[inst] = kept
    return moved
