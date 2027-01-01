# klangpolitur.py – heller, dichter und mit mehr Abstand zwischen Strophe und Refrain (1.17.0, Schalter modern_master)
#
# Gemessen an den Songs bis 1.16: den Mixen fehlten die Höhen (Klavier und Gitarre fast ohne Anteile über 4 kHz), der
# Master verfehlte seine Ziel-Lautheit um bis zu 3 dB, und der Refrain war kaum lauter als die Strophe.
#   sparkle:  Klavier, Gitarre, Streicher und Gegenstimme bekommen leise Obertöne über 4 kHz, so viel wie fehlt.
#   balance:  die Summe wird in den Höhen so weit angehoben, bis sie in die Nähe üblicher Pop-Mischungen kommt.
#   limit:    Spitzen werden weich gekappt und von einem vorausschauenden Limiter gefangen. Bis 1.16 zog eine einzige
#             Spitze über der Grenze den ganzen Song leiser; jetzt kommt er auf seine Ziel-Lautheit.
# Alles arbeitet auf (2, Samples)-Arrays wie mixer.py.
import logging
from typing import Optional

import numpy as np

log = logging.getLogger(__name__)

ACTIVE = True                # die Tests schalten sie hier ab (conftest.py)
SPARKLE_KEYS = ("piano", "guitar", "strings", "counter")
SPARKLE_TARGET_DB = -25.0    # so viel Energie über 4 kHz soll ein Instrument haben, gegen sein Ganzes
SPARKLE_MAX_DB = -24.0       # lauter wird der Zusatz nie
SPARKLE_MIN_GAP = 2.0
BANDS = {"presence": (4000.0, 8000.0), "air": (8000.0, 16000.0)}
BALANCE = {"presence": -14.5, "air": -18.5}      # dB gegen den ganzen Mix
BALANCE_SHARE = 0.7          # so viel vom Fehlenden wird ausgeglichen
BALANCE_MAX_DB = 4.5
NFFT = 8192
KNEE = 0.6                   # ab diesem Anteil der Grenze rundet die weiche Kappung
CLIP_OVER_DB = 3.0           # so weit über der Grenze kappt sie Spitzen; was bleibt, fängt der Limiter
LOOKAHEAD = 0.03             # Sekunden vor und nach der Spitze
CONTRAST = {"Intro": -0.5, "Verse": -2.0, "PreChorus": -1.0, "Bridge": -1.5, "Rap": -1.0}   # dB der Band


def _spectrum(audio: np.ndarray, rate: int) -> tuple:
    mono = np.asarray(audio, dtype=np.float32).mean(axis=0)
    frames = len(mono) // NFFT
    if frames == 0:
        return None, None
    parts = mono[:frames * NFFT].reshape(frames, NFFT)[::max(1, frames // 400)]      # eine Stichprobe genügt
    power = (np.abs(np.fft.rfft(parts * np.hanning(NFFT).astype(np.float32), axis=1)) ** 2).mean(axis=0)
    return np.fft.rfftfreq(NFFT, 1 / rate), power


def share_db(audio: np.ndarray, rate: int, low: float, high: float) -> float:
    """Energie zwischen low und high Hz gegen das ganze Signal, in dB (-120 = nichts)."""
    freqs, power = _spectrum(audio, rate)
    if freqs is None or power.sum() <= 0:
        return -120.0
    return float(10 * np.log10(max(power[(freqs >= low) & (freqs < high)].sum() / power.sum(), 1e-12)))


def sparkle(audio: np.ndarray, rate: int) -> np.ndarray:
    """Obertöne des eigenen Signals über 4 kHz dazu, höchstens so viel, wie dem Instrument dort fehlt."""
    from pedalboard import HighpassFilter, LowpassFilter, Pedalboard
    now = share_db(audio, rate, 4000.0, 16000.0)
    if now <= -119 or now >= SPARKLE_TARGET_DB - SPARKLE_MIN_GAP:
        return audio
    upper = Pedalboard([HighpassFilter(1500), HighpassFilter(1500)])(audio, rate)
    level = float(np.sqrt(np.mean(upper ** 2)))
    if level < 1e-7:
        return audio
    made = np.tanh(upper * np.float32(0.5 / level)) + np.float32(0.3) * np.abs(np.tanh(upper * np.float32(0.5 / level)))
    made = Pedalboard([HighpassFilter(4000), HighpassFilter(4000), LowpassFilter(12000)])(made.astype(np.float32), rate)
    size, whole = float(np.sqrt(np.mean(made ** 2))), float(np.sqrt(np.mean(audio ** 2)))
    if size < 1e-9:
        return audio
    missing = 10 * np.log10(max(10 ** (SPARKLE_TARGET_DB / 10) - 10 ** (now / 10), 1e-12))
    return (audio + made * np.float32(whole / size * 10 ** (min(missing, SPARKLE_MAX_DB) / 20))).astype(np.float32)


def balance_gains(mix: np.ndarray, rate: int, brighter_db: float = 0.0) -> tuple:
    """(Präsenz, Höhen) in dB, die dem Mix fehlen. brighter_db: das Klangbild des Stils (negativ = dunkler gewollt)."""
    out = []
    for name, (low, high) in BANDS.items():
        now = share_db(mix, rate, low, high)
        missing = BALANCE[name] + brighter_db - now if now > -60 else 0.0
        out.append(round(float(np.clip(missing * BALANCE_SHARE, 0.0, BALANCE_MAX_DB)), 2))
    return tuple(out)


def balance(mix: np.ndarray, rate: int, gains: tuple) -> np.ndarray:
    from pedalboard import HighShelfFilter, PeakFilter, Pedalboard
    presence, air = gains
    if max(gains) < 0.3:
        return mix
    return Pedalboard([PeakFilter(5200, presence, 0.9), HighShelfFilter(9000, max(air - presence * 0.25, 0.0), 0.7)])(
        mix, rate)


def soft_clip(audio: np.ndarray, ceiling: float) -> np.ndarray:
    """Unter KNEE * ceiling unverändert, darüber rund bis höchstens ceiling."""
    knee = ceiling * KNEE
    size = np.abs(audio)
    over = size > knee
    if not over.any():
        return audio
    out = audio.copy()
    out[over] = np.sign(audio[over]) * (knee + (ceiling - knee) * np.tanh((size[over] - knee) / (ceiling - knee)))
    return out


def catch(audio: np.ndarray, ceiling: float, rate: int) -> np.ndarray:
    """Vorausschauender Limiter: die nötige Dämpfung wird über LOOKAHEAD gehalten und geglättet; der Mittelwert der
    Minima aus einem gleich breiten Fenster liegt nie über der nötigen Dämpfung."""
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    need = np.minimum(1.0, ceiling / np.maximum(np.max(np.abs(audio), axis=0), 1e-9)).astype(np.float64)
    if need.min() >= 1.0:
        return audio
    size = 2 * int(LOOKAHEAD * rate / 2) + 1
    gain = uniform_filter1d(minimum_filter1d(need, size, mode="nearest"), size, mode="nearest")
    return (audio * gain[None, :]).astype(np.float32)


def limit(mix: np.ndarray, rate: int, target_lufs: float, ceiling_db: float, loudness, true_peak=None,
          gain_db: Optional[float] = None) -> tuple:
    """Auf target_lufs bringen, ohne über ceiling_db zu kommen. loudness: misst LUFS, true_peak: misst dBTP oder None.
    gain_db: die Verstärkung des ganzen Songs, wenn dies nur ein Teil davon ist. Rückgabe: (Mix, Verstärkung)."""
    fixed = gain_db is not None
    ceiling = 10 ** (ceiling_db / 20)
    gain = gain_db if fixed else target_lufs - loudness(mix)

    def run(db: float, top: float) -> np.ndarray:
        return catch(soft_clip(mix * np.float32(10 ** (db / 20)), top * 10 ** (CLIP_OVER_DB / 20)), top, rate)
    out = run(gain, ceiling)
    for _ in range(0 if fixed else 4):
        error = target_lufs - loudness(out)
        if abs(error) < 0.2:
            break
        gain += error
        out = run(gain, ceiling)
    if true_peak is not None:
        for _ in range(3):
            over = true_peak(out) - ceiling_db
            if over <= 0:
                break
            ceiling *= 10 ** (-(over + 0.02) / 20)       # nur die Spitzen werden leiser, nicht der ganze Song
            out = run(gain, ceiling)
    return out.astype(np.float32), gain


def rides(plan, skip=()) -> list:
    """[(Start, Ende in Sekunden, dB)]: die Band tritt vor dem Refrain zurück, damit er größer wirkt."""
    spb = plan.seconds_per_beat
    if not any(s.kind == "Chorus" for s in plan.sections):
        return []
    return [(s.start * spb, s.end * spb, CONTRAST[s.kind]) for s in plan.sections
            if s.kind in CONTRAST and (s.kind, s.occurrence) not in skip]
