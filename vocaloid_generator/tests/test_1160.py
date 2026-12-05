# test_1160.py – 1.16.0: Hör-Check ohne PyAV-Fehler, Plugins laden unter Windows, Ausfälle sichtbar, NEUTRINO-Ordner
# merken, Aufräumen (Hör-Duell, alte Gesangsaufnahmen)
import json
import os
import struct
import sys
import types

import numpy as np
import pytest
import soundfile as sf

import ausfaelle
import hoercheck
import hoercheck_worker
import plugin_pruefung
import speicher
import systemcheck
from settings import SongSettings


# ── Nr. 21: Hör-Check ────────────────────────────────────────────────────────────
def test_the_hoercheck_hands_whisper_samples_instead_of_letting_pyav_open_the_file(tmp_path, monkeypatch):
    # der Gesang mit 48 kHz in Stereo wird eine WAV mit 16 kHz, mono, 16 Bit
    t = np.arange(48000) / 48000
    tone = (0.5 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    sf.write(tmp_path / "vocals.wav", np.stack([tone, tone], axis=1), 48000)
    ready = hoercheck.prepare(str(tmp_path / "vocals.wav"), str(tmp_path / "ton.wav"))
    info = sf.info(ready)
    assert (info.samplerate, info.channels, info.subtype) == (16000, 1, "PCM_16")
    assert hoercheck.prepare(str(tmp_path / "fehlt.wav"), str(tmp_path / "x.wav")) is None

    # PyAV 19: av.open kennt metadata_errors nicht mehr; faster-whisper 1.2.1 übergibt es noch
    opened = []

    def av_open(*args, **kwargs):
        if "metadata_errors" in kwargs:
            raise TypeError("open() got an unexpected keyword argument 'metadata_errors'")
        opened.append(args)
    heard = []

    class WhisperModel:
        def __init__(self, *a, **k):
            pass

        def transcribe(self, audio, **k):
            heard.append(audio)
            word = types.SimpleNamespace(start=0.1, end=0.4, word="あ", probability=0.9)
            return [types.SimpleNamespace(words=[word])], None
    monkeypatch.setitem(sys.modules, "av", types.SimpleNamespace(open=av_open))
    monkeypatch.setitem(sys.modules, "faster_whisper", types.SimpleNamespace(WhisperModel=WhisperModel))
    order = tmp_path / "auftrag.json"
    order.write_text(json.dumps({"model": "small", "audio": str(tmp_path / "vocals.wav"), "samples": ready,
                                 "output": str(tmp_path / "woerter.json")}), encoding="utf-8")
    assert hoercheck_worker.main(str(order)) == 0
    assert isinstance(heard[0], np.ndarray) and heard[0].dtype == np.float32 and len(heard[0]) == 16000
    assert np.max(np.abs(heard[0])) == pytest.approx(0.5, abs=0.01)
    assert json.loads((tmp_path / "woerter.json").read_text(encoding="utf-8"))[0]["word"] == "あ"
    # liest PyAV doch (eine ältere App ohne "samples"), lässt das av.open der App metadata_errors weg
    sys.modules["av"].open("datei.wav", metadata_errors="ignore")
    assert opened == [("datei.wav",)]
    with pytest.raises(ValueError):
        sf.write(tmp_path / "laut.wav", tone, 48000, subtype="PCM_16")
        hoercheck_worker.read_samples(str(tmp_path / "laut.wav"))


def test_a_failing_hoercheck_shows_why_and_a_working_one_clears_it(tmp_path, monkeypatch):
    import karaoke
    karaoke.save(str(tmp_path / karaoke.FILE), [{"start": 0.0, "end": 0.9, "syllables": [[0.0, 0.4, "よ"]]}])
    sf.write(tmp_path / "vocals.wav", np.zeros(16000, dtype=np.float32), 16000)
    monkeypatch.setattr(hoercheck, "available", lambda: True)

    def broken(audio, folder):
        hoercheck.last_error = "TypeError: open() got an unexpected keyword argument 'metadata_errors'"
    monkeypatch.setattr(hoercheck, "transcribe", broken)
    assert hoercheck.check_song(str(tmp_path), str(tmp_path / "vocals.wav")) == []
    failure, = ausfaelle.current()
    assert failure.line().startswith("Der Hör-Check geht gerade nicht")
    assert "metadata_errors" in failure.describe()
    monkeypatch.setattr(hoercheck, "transcribe", lambda audio, folder: [])
    ausfaelle.start()
    hoercheck.check_song(str(tmp_path), str(tmp_path / "vocals.wav"))
    assert ausfaelle.current() == [] and ausfaelle.known() == []


# ── Nr. 20: Surge XT und Airwindows ─────────────────────────────────────────────
def _bundle(tmp_path, name: str, platform_folder: str, ending: str, size: int = 8192) -> str:
    bundle = tmp_path / f"{name}.vst3"
    inner = bundle / "Contents" / platform_folder
    inner.mkdir(parents=True)
    (inner / f"{name}{ending}").write_bytes(b"\0" * size)
    return str(bundle)


def test_windows_gets_the_dll_inside_the_bundle_not_the_folder(tmp_path):
    bundle = _bundle(tmp_path, "Surge XT", "x86_64-win", ".vst3")
    dll = os.path.join(bundle, "Contents", "x86_64-win", "Surge XT.vst3")
    # Striker's PC: pedalboard lehnt unter Windows den Bündel-Ordner ab („Unable to scan plugin“), die DLL lädt
    assert plugin_pruefung.load_path(bundle, "win32") == dll
    assert plugin_pruefung.load_path(dll, "win32") == dll
    assert plugin_pruefung.load_path(bundle, "linux") == bundle         # unter Linux nimmt pedalboard den Ordner
    assert plugin_pruefung.binary(bundle, "win32") == dll
    assert plugin_pruefung.bundle_problems(bundle, "win32") == []
    empty = tmp_path / "Leer.vst3" / "Contents" / "x86_64-linux"
    empty.mkdir(parents=True)
    assert "fehlt die Programmdatei" in plugin_pruefung.bundle_problems(str(tmp_path / "Leer.vst3"), "win32")[0]
    small = _bundle(tmp_path, "Klein", "x86_64-win", ".vst3", size=100)
    assert "unvollständig" in plugin_pruefung.bundle_problems(small, "win32")[0]
    assert plugin_pruefung.bundle_problems(str(tmp_path / "weg.vst3")) == [f"{tmp_path / 'weg.vst3'} fehlt"]


def _pe_with_imports(path, dlls: list) -> None:
    """Eine winzige 64-Bit-PE-Datei, deren Import-Tabelle diese DLLs nennt."""
    data = bytearray(4096)
    data[0:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    data[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<HH", data, 0x84, 0x8664, 1)                 # Maschine, eine Sektion
    struct.pack_into("<H", data, 0x84 + 16, 240)                    # Größe des optionalen Kopfs
    optional = 0x98
    struct.pack_into("<H", data, optional, 0x20B)                   # PE32+
    struct.pack_into("<I", data, optional + 108, 16)                # Anzahl der Verzeichnisse
    struct.pack_into("<II", data, optional + 112 + 8, 0x1000, 20 * (len(dlls) + 1))    # Importe
    section = optional + 240
    data[section:section + 8] = b".idata\0\0"
    struct.pack_into("<IIII", data, section + 8, 0x1000, 0x1000, 0x800, 0x400)    # VSize, VA, RawSize, RawPtr
    names = 0x1000 + 20 * (len(dlls) + 1)
    for k, dll in enumerate(dlls):
        struct.pack_into("<IIIII", data, 0x400 + 20 * k, 1, 0, 0, names, 1)
        raw = names - 0x1000 + 0x400
        data[raw:raw + len(dll) + 1] = dll.encode() + b"\0"
        names += len(dll) + 1
    path.write_bytes(bytes(data))


def test_the_check_reads_which_dlls_a_plugin_needs_without_loading_it(tmp_path):
    dll = tmp_path / "plugin.vst3"
    _pe_with_imports(dll, ["KERNEL32.dll", "VCRUNTIME140.dll", "api-ms-win-crt-runtime-l1-1-0.dll"])
    assert plugin_pruefung.pe_machine(str(dll)) == 0x8664
    assert plugin_pruefung.imports(str(dll)) == ["KERNEL32.dll", "VCRUNTIME140.dll",
                                                 "api-ms-win-crt-runtime-l1-1-0.dll"]
    # fehlt die Laufzeit, sagt die Prüfung, was zu installieren ist; api-ms-* löst Windows selbst auf
    missing = plugin_pruefung.missing_dlls(str(dll), loads=lambda name: name.upper() == "KERNEL32.DLL")
    assert missing == ["VCRUNTIME140.dll"]
    assert "vc_redist" in plugin_pruefung.RUNTIMES["vcruntime140.dll"]


def test_explain_names_the_cause_and_check_loads_in_its_own_process(tmp_path, monkeypatch):
    assert plugin_pruefung.explain("", RuntimeError("x")).startswith("Das Plugin ist nicht eingerichtet")
    bundle = _bundle(tmp_path, "Airwindows Consolidated", "x86_64-linux", ".so")
    said = plugin_pruefung.explain(bundle, RuntimeError("Unable to scan plugin"))
    assert "Unable to scan plugin" in said
    assert plugin_pruefung.check("", "Surge XT") == (None, "Surge XT nicht eingerichtet")
    seen = []
    monkeypatch.setattr(plugin_pruefung, "probe_load", lambda path: (seen.append(path), (False, "kaputt"))[1])
    ok, message = plugin_pruefung.check(bundle, "Airwindows Consolidated")
    assert ok is False and "kaputt" in message and seen == [bundle]
    # „System prüfen“: geht es wieder, verschwindet die Zeile unter dem Player
    ausfaelle.report("airwindows", "Unable to scan plugin")
    import airwindows
    monkeypatch.setattr(airwindows, "find", lambda: bundle)
    monkeypatch.setattr(plugin_pruefung, "probe_load", lambda path: (True, "lädt"))
    assert systemcheck.check_airwindows(SongSettings(), str(tmp_path))[0] is True
    assert ausfaelle.known() == []
    assert {"airwindows", "surge"} <= {key for key, *_ in systemcheck.CHECKS}


def test_a_real_probe_process_reports_a_missing_plugin(tmp_path):
    loaded, said = plugin_pruefung.probe_load(str(tmp_path / "fehlt.vst3"), timeout=60)
    assert loaded is False and said


def test_the_mixer_reports_airwindows_when_it_does_not_load(tmp_path, monkeypatch):
    import airwindows
    import mixer
    bundle = _bundle(tmp_path, "Airwindows Consolidated", "x86_64-linux", ".so")
    monkeypatch.setattr(airwindows, "find", lambda: bundle)
    monkeypatch.setattr(airwindows, "available", lambda: True)

    def refuse(name):
        raise ImportError("Unable to scan plugin: unsupported plugin format or scan failure")
    monkeypatch.setattr(airwindows, "effect", refuse)
    assert mixer._airwindows(None, True) == (None, None, None)
    failure, = ausfaelle.current()
    assert failure.part.key == "airwindows" and "Unable to scan plugin" in failure.describe()
    monkeypatch.setattr(airwindows, "effect", lambda name: object())
    assert mixer._airwindows(None, False)[1] is not None
    assert ausfaelle.known() == []


# ── Nr. 23: Ausfälle ─────────────────────────────────────────────────────────────
def test_each_failure_counts_once_per_song_and_stays_until_it_works_again():
    ausfaelle.report("surge", "Unable to scan plugin")
    ausfaelle.report("surge", "noch einmal")                  # derselbe Song: zählt nicht doppelt
    failure, = ausfaelle.current()
    assert failure.count == 1 and failure.detail == "Unable to scan plugin"
    ausfaelle.start()                                           # der nächste Song
    assert ausfaelle.current() == []
    ausfaelle.report("surge", "Unable to scan plugin")
    known, = ausfaelle.known()                                  # auch nach einem Neustart: seit wann, wie oft
    assert known.count == 2 and known.since and "bei 2 Songs" in known.describe()
    assert known.line() == "Surge XT geht gerade nicht: " + ausfaelle.PARTS["surge"].loses
    ausfaelle.working("surge")
    assert ausfaelle.known() == [] and ausfaelle.current() == []
    with pytest.raises(KeyError):
        ausfaelle.report("gibt-es-nicht", "x")


def test_repair_switches_off_the_support_voice_or_sets_up_the_part_again(monkeypatch):
    s = SongSettings(support_singer="NAKUMO")
    ausfaelle.report("support", "Run_support_model.bat fehlt")
    assert "ausgeschaltet" in ausfaelle.repair("support", s)
    assert s.support_singer == "" and ausfaelle.known() == []
    import einrichten
    removed, installed = [], []
    monkeypatch.setattr(speicher, "remove", lambda name: removed.append(name))
    monkeypatch.setattr(einrichten, "install", lambda names, say: (installed.append(names), {names[0]: True})[1])
    ausfaelle.report("surge", "Unable to scan plugin")
    assert "neu eingerichtet" in ausfaelle.repair("surge")
    assert removed == ["surge"] and installed == [["surge"]] and ausfaelle.known() == []
    monkeypatch.setattr(einrichten, "install", lambda names, say: {names[0]: False})
    assert "ließ sich nicht" in ausfaelle.repair("hoercheck")


# ── Nr. 25: NEUTRINO-Ordner merken ───────────────────────────────────────────────
def test_a_found_neutrino_folder_is_remembered(tmp_path, monkeypatch):
    import config
    found = tmp_path / "NEUTRINO-windows-v3.1"
    (found / "bin").mkdir(parents=True)
    (found / "bin" / "NEUTRINO.exe").write_bytes(b"")
    (found / "model").mkdir()
    monkeypatch.setattr(config, "NEUTRINO_PFAD", str(found))
    s = SongSettings(neutrino_pfad=str(tmp_path / "P" / "Vloid" / "NEUTRINO"))
    assert s.neutrino_dir() == str(found)
    assert s.neutrino_pfad == str(found)
    off = SongSettings(neutrino_pfad=str(tmp_path / "weg"), remember_neutrino=False)
    assert off.neutrino_dir() == str(found) and off.neutrino_pfad == str(tmp_path / "weg")


# ── Nr. 26: Aufräumen ────────────────────────────────────────────────────────────
def test_cleanup_finds_the_duel_folder_and_old_takes_but_not_the_current_ones(tmp_path):
    import hoer_duell
    from singing import TAKE_CACHE
    out = tmp_path / "out"
    (out / TAKE_CACHE).mkdir(parents=True)
    (out / "Ballade" / "projekt" / TAKE_CACHE).mkdir(parents=True)
    (out / "Ballade" / "projekt" / TAKE_CACHE / "a.flac").write_bytes(b"x" * 1000)
    assert speicher.duel_folder(str(out)) == ""
    (out / hoer_duell.FOLDER).mkdir()
    (out / hoer_duell.FOLDER / "01_A.wav").write_bytes(b"x" * 500)
    assert speicher.duel_folder(str(out)) == str(out / hoer_duell.FOLDER)
    old = speicher.old_takes(str(out))
    assert old == [os.path.abspath(out / "Ballade" / "projekt" / TAKE_CACHE)]
    assert speicher.clear_folders(old + [speicher.duel_folder(str(out))]) >= 1500
    assert speicher.old_takes(str(out)) == [] and speicher.duel_folder(str(out)) == ""
    assert (out / TAKE_CACHE).is_dir()
