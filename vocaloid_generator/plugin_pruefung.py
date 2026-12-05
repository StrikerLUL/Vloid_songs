# plugin_pruefung.py – VST3-Plugins richtig laden und sagen, warum eins nicht lädt (1.16.0, Nr. 20)
#
# pedalboard meldet bei jedem Problem dasselbe: „Unable to scan plugin … unsupported plugin format or scan failure“.
# So stand es seit dem Einrichten (16.10.) bei jedem Song in Strikers Protokoll, für Surge XT und Airwindows
# Consolidated: beide luden auf seinem PC kein einziges Mal. Die Ursache (Test auf seinem PC am 05.12.2026): pedalboard
# 0.9.26 nimmt unter Windows nur eine DATEI an (JUCE prüft dort existsAsFile; den Weg vom Bündel-Ordner zur DLL darin
# geht es nur unter Linux). Die App gab ihm den Bündel-Ordner „Surge XT.vst3“. Mit der DLL im Bündel
# (Contents\x86_64-win\Surge XT.vst3) laden beide sofort. load_path() macht genau das; jeder Aufruf von load_plugin in
# der App geht darüber.
#
# Lädt ein Plugin trotzdem nicht, sucht diagnose() die Ursache hinter der Meldung:
# - Ist das Bündel vollständig (Contents/x86_64-win/<Name>.vst3 unter Windows, Contents/x86_64-linux/<Name>.so)?
# - Was sagt Windows selbst, wenn es die DLL im Bündel lädt (LoadLibraryExW und sein Fehlercode)?
# - Welche DLLs, die das Plugin braucht, fehlen auf diesem PC (z. B. die Visual-C++-Laufzeit)?
# - Hat Windows die Datei als „aus dem Internet“ markiert (Zone.Identifier) oder blockiert die App-Steuerung sie?
# probe_load() lädt ein Plugin in einem eigenen Prozess: stürzt es beim Laden ab, bleibt die App stehen.
import logging
import os
import struct
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Optional

log = logging.getLogger(__name__)

TIMEOUT = 120                   # Sekunden für das Probeladen (Surge XT braucht ein paar)
LOADED = "PLUGIN GELADEN"       # so meldet der Probe-Prozess Erfolg
LOAD_WITH_ALTERED_SEARCH_PATH = 0x00000008      # Abhängigkeiten auch neben der DLL suchen, wie beim Scannen

# Windows-Fehlercodes beim Laden einer DLL und was sie für den Benutzer heißen
WINDOWS_ERRORS = {
    2: "Windows findet die Datei nicht",
    3: "Windows findet den Pfad nicht",
    5: "Zugriff verweigert (Virenscanner oder Rechte)",
    126: "eine DLL, die das Plugin braucht, fehlt auf diesem PC",
    127: "eine DLL auf diesem PC ist zu alt für das Plugin (eine Funktion fehlt)",
    193: "die Datei ist kein 64-Bit-Windows-Plugin oder beschädigt",
    225: "der Virenscanner hat die Datei gesperrt",
    1114: "das Plugin ist beim Starten abgebrochen (Initialisierung fehlgeschlagen)",
    1260: "eine Gruppenrichtlinie sperrt die Datei",
    4551: "die App-Steuerung von Windows (Smart App Control) sperrt die Datei",
    4556: "die App-Steuerung von Windows (Smart App Control) sperrt die Datei",
}
# Laufzeit-DLLs, die man nachinstallieren kann, und woher
RUNTIMES = {
    "msvcp140.dll": "Microsoft Visual C++ Redistributable (x64), aka.ms/vs/17/release/vc_redist.x64.exe",
    "vcruntime140.dll": "Microsoft Visual C++ Redistributable (x64), aka.ms/vs/17/release/vc_redist.x64.exe",
    "vcruntime140_1.dll": "Microsoft Visual C++ Redistributable (x64), aka.ms/vs/17/release/vc_redist.x64.exe",
    "msvcp140_1.dll": "Microsoft Visual C++ Redistributable (x64), aka.ms/vs/17/release/vc_redist.x64.exe",
    "msvcp140_2.dll": "Microsoft Visual C++ Redistributable (x64), aka.ms/vs/17/release/vc_redist.x64.exe",
    "concrt140.dll": "Microsoft Visual C++ Redistributable (x64), aka.ms/vs/17/release/vc_redist.x64.exe",
}


@dataclass
class Finding:
    """Was die Prüfung über ein Plugin herausgefunden hat."""
    bundle: str
    binary: str = ""            # die DLL (oder .so) im Bündel
    problems: list = field(default_factory=list)     # Sätze, die wichtigste Ursache zuerst
    windows_code: Optional[int] = None
    missing: list = field(default_factory=list)      # DLLs, die das Plugin braucht und die fehlen

    @property
    def cause(self) -> str:
        return self.problems[0] if self.problems else ""


# ── Bündel ───────────────────────────────────────────────────────────────────────
def binary(bundle: str, platform: str = None) -> str:
    """Pfad der DLL (Windows) oder .so (Linux) in einem VST3-Bündel; "" wenn sie fehlt. Ein „Bündel“, das selbst
    eine Datei ist (ein altes VST3 ohne Ordner), ist seine eigene DLL."""
    platform = platform or sys.platform
    if os.path.isfile(bundle):
        return bundle
    name = os.path.splitext(os.path.basename(os.path.normpath(bundle)))[0]
    if platform == "win32":
        folders, ending = ("x86_64-win",), ".vst3"
    elif platform == "darwin":
        return os.path.join(bundle, "Contents", "MacOS", name) if os.path.isfile(
            os.path.join(bundle, "Contents", "MacOS", name)) else ""
    else:
        folders, ending = ("x86_64-linux",), ".so"
    for folder in folders:
        path = os.path.join(bundle, "Contents", folder, name + ending)
        if os.path.isfile(path):
            return path
    return ""


def bundle_problems(bundle: str, platform: str = None) -> list:
    """Was am Bündel selbst nicht stimmt (fehlt, leer, falsche Architektur)."""
    platform = platform or sys.platform
    if not bundle:
        return ["Das Plugin ist nicht eingerichtet"]
    if not os.path.exists(bundle):
        return [f"{bundle} fehlt"]
    found = binary(bundle, platform)
    if not found:
        contents = os.path.join(bundle, "Contents")
        inside = sorted(os.listdir(contents)) if os.path.isdir(contents) else []
        return [f"Im Bündel fehlt die Programmdatei für dieses System (Contents enthält: "
                f"{', '.join(inside) or 'nichts'})"]
    if os.path.getsize(found) < 4096:
        return [f"{os.path.basename(found)} ist fast leer ({os.path.getsize(found)} Bytes): der Download war "
                "unvollständig"]
    if platform == "win32":
        machine = pe_machine(found)
        if machine is not None and machine != 0x8664:
            return [f"{os.path.basename(found)} ist kein 64-Bit-Plugin (Maschine {machine:#06x})"]
    return []


def load_path(path: str, platform: str = None) -> str:
    """Was load_plugin bekommt: unter Windows für einen Bündel-Ordner die DLL darin (pedalboard nimmt dort keinen
    Ordner an), sonst der Pfad, wie er ist. Fehlt die DLL im Bündel, bleibt es beim Ordner (dann sagt pedalboard, was
    fehlt)."""
    platform = platform or sys.platform
    if platform == "win32" and path and os.path.isdir(path):
        return binary(path, platform) or path
    return path


# ── PE-Dateien (Windows-DLLs) lesen, ohne sie zu laden ────────────────────────────
def _pe(path: str) -> Optional[tuple]:
    """(Inhalt, Beginn des Optional Header, Maschine, Abschnitte) einer PE-Datei, sonst None."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return None
    if data[:2] != b"MZ" or len(data) < 0x40:
        return None
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe:pe + 4] != b"PE\0\0":
        return None
    machine, count = struct.unpack_from("<HH", data, pe + 4)
    optional_size = struct.unpack_from("<H", data, pe + 20)[0]
    optional = pe + 24
    sections = []
    table = optional + optional_size
    for k in range(count):
        at = table + 40 * k
        virtual_size, virtual_address, raw_size, raw_pointer = struct.unpack_from("<IIII", data, at + 8)
        sections.append((virtual_address, max(virtual_size, raw_size), raw_pointer))
    return data, optional, machine, sections


def pe_machine(path: str) -> Optional[int]:
    found = _pe(path)
    return found[2] if found else None


def _offset(sections: list, rva: int) -> Optional[int]:
    for address, size, pointer in sections:
        if address <= rva < address + size:
            return rva - address + pointer
    return None


def imports(path: str) -> list:
    """Namen der DLLs, die eine Windows-DLL beim Laden braucht (Import-Tabelle, ohne verzögert geladene)."""
    found = _pe(path)
    if not found:
        return []
    data, optional, _, sections = found
    magic = struct.unpack_from("<H", data, optional)[0]
    directories = optional + (112 if magic == 0x20B else 96)        # PE32+ (64 Bit) oder PE32
    rva, size = struct.unpack_from("<II", data, directories + 8)    # Eintrag 1: Importe
    at = _offset(sections, rva) if rva else None
    names = []
    while at is not None and at + 20 <= len(data):
        lookup, _, _, name_rva, thunks = struct.unpack_from("<IIIII", data, at)
        if not (lookup or name_rva or thunks):
            break
        start = _offset(sections, name_rva)
        if start is not None:
            end = data.find(b"\0", start)
            names.append(data[start:end].decode("ascii", "replace"))
        at += 20
    return names


# ── Windows fragen ───────────────────────────────────────────────────────────────
def windows_load(path: str, flags: int = LOAD_WITH_ALTERED_SEARCH_PATH) -> tuple:
    """(Fehlercode, Text) beim Laden einer DLL mit LoadLibraryExW; (0, "") wenn sie lädt. Nur unter Windows."""
    import ctypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.LoadLibraryExW.restype = ctypes.c_void_p
    kernel.LoadLibraryExW.argtypes = (ctypes.c_wchar_p, ctypes.c_void_p, ctypes.c_uint32)
    kernel.FreeLibrary.argtypes = (ctypes.c_void_p,)
    handle = kernel.LoadLibraryExW(path, None, flags)
    if handle:
        kernel.FreeLibrary(handle)
        return 0, ""
    code = ctypes.get_last_error()
    return code, ctypes.FormatError(code).strip()


def missing_dlls(path: str, loads=None) -> list:
    """Die DLLs aus der Import-Tabelle, die Windows weder neben dem Plugin noch im System findet."""
    loads = loads or (lambda name: windows_load(name, 0)[0] == 0)
    folder = os.path.dirname(path)
    out = []
    for name in imports(path):
        low = name.lower()
        if low.startswith(("api-ms-", "ext-ms-")):      # virtuelle Namen von Windows selbst
            continue
        if os.path.isfile(os.path.join(folder, name)):
            continue
        if not loads(name):
            out.append(name)
    return out


def zone_marked(path: str) -> bool:
    """Hat Windows die Datei als „aus dem Internet geladen“ markiert (Stream Zone.Identifier)?"""
    if sys.platform != "win32":
        return False
    try:
        with open(path + ":Zone.Identifier", encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return False
    return any(f"ZoneId={zone}" in text for zone in (3, 4))


# ── zusammen ──────────────────────────────────────────────────────────────────────
def diagnose(bundle: str, platform: str = None) -> Finding:
    """Alle Prüfungen für ein Plugin; ändert nichts."""
    platform = platform or sys.platform
    finding = Finding(bundle)
    finding.problems = bundle_problems(bundle, platform)
    if finding.problems:
        return finding
    finding.binary = binary(bundle, platform)
    if platform != "win32" or sys.platform != "win32":
        return finding
    try:
        finding.missing = missing_dlls(finding.binary)
    except Exception as e:  # noqa: BLE001 – die Prüfung darf nie die App anhalten
        log.debug("Importe von %s nicht lesbar: %s", finding.binary, e)
    try:
        code, text = windows_load(finding.binary)
    except Exception as e:  # noqa: BLE001
        code, text = None, str(e)
    finding.windows_code = code
    if finding.missing:
        runtime = sorted({RUNTIMES[n.lower()] for n in finding.missing if n.lower() in RUNTIMES})
        finding.problems.append(f"Es fehlt {', '.join(finding.missing)}" + (f": bitte {runtime[0]} installieren"
                                                                           if runtime else ""))
    if code:
        meaning = WINDOWS_ERRORS.get(code, text or "unbekannter Fehler")
        finding.problems.append(f"Windows lädt {os.path.basename(finding.binary)} nicht (Fehler {code}: {meaning})")
    if zone_marked(finding.binary):
        finding.problems.append("Windows hat die Datei als „aus dem Internet“ markiert (Rechtsklick › Eigenschaften "
                                "› Zulassen, oder neu einrichten)")
    return finding


def explain(bundle: str, error: BaseException = None) -> str:
    """Ein Satz für die Zeile unter dem Player: die gefundene Ursache, sonst die Meldung von pedalboard."""
    try:
        finding = diagnose(bundle)
    except Exception as e:  # noqa: BLE001
        log.debug("Plugin-Prüfung fehlgeschlagen: %s", e)
        finding = Finding(bundle)
    said = " ".join(str(error).split()) if error is not None else ""
    if finding.cause:
        return finding.cause + (f" (pedalboard: {said[:200]})" if said else "")
    return said or "Das Plugin lädt nicht"


def probe_load(bundle: str, timeout: int = TIMEOUT) -> tuple:
    """(geladen?, Meldung): lädt das Plugin wie die App, aber in einem eigenen Prozess."""
    code = ("import sys\nfrom pedalboard import load_plugin\nplugin = load_plugin(sys.argv[1])\n"
            f"print({LOADED!r}, type(plugin).__name__, flush=True)\n")
    try:
        done = subprocess.run([sys.executable, "-c", code, load_path(bundle)], capture_output=True, text=True, errors="replace",
                              timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        return False, f"Das Laden dauerte länger als {timeout} s"
    except OSError as e:
        return False, str(e)
    if done.returncode == 0 and LOADED in (done.stdout or ""):
        return True, "lädt"
    lines = [ln.strip() for ln in (done.stderr or done.stdout or "").splitlines() if ln.strip()]
    said = lines[-1] if lines else f"Rückgabewert {done.returncode}"
    if done.returncode < 0 or done.returncode > 255:
        said = f"der Probe-Prozess ist beim Laden abgestürzt (Code {done.returncode})"
    return False, said


def check(bundle: str, name: str) -> tuple:
    """Für „System prüfen“: (True/False/None, Meldung). None: nicht eingerichtet."""
    if not bundle:
        return None, f"{name} nicht eingerichtet"
    loaded, said = probe_load(bundle)
    if loaded:
        return True, f"{name} lädt ({bundle})"
    return False, explain(bundle, said)
