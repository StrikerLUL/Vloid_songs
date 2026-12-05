# hoercheck_worker.py – hört eine Gesangsspur mit japanischer Spracherkennung ab (faster-whisper, Hör-Check)
#
# Läuft nicht in der App, sondern in der eigenen Umgebung tools/hoercheck (setup_hoercheck.py legt sie an), damit
# ihre Bibliotheken die der App nicht berühren. Deshalb nutzt diese Datei nichts aus der App.
#
#   python hoercheck_worker.py auftrag.json
#
# auftrag.json: {"model", "audio", "output", "folder", "samples"}. Die Wörter mit Zeiten landen als JSON-Liste in
# "output", die letzte Zeile der Ausgabe ist "HOERCHECK " und ihre Anzahl. Der Text des Songs wird bewusst nicht
# mitgegeben: die Erkennung soll hören, was wirklich gesungen wurde, und nicht erraten, was gemeint war.
#
# 1.16.0: "samples" ist eine WAV (16 kHz, mono, 16 Bit), die die App schon vorbereitet hat. Die liest diese Datei
# selbst und gibt faster-whisper die Zahlen: Dann öffnet faster-whisper die Datei nicht mit PyAV. faster-whisper 1.2.1
# ruft av.open(..., metadata_errors="ignore") auf, und PyAV 19 kennt dieses Argument nicht mehr ("TypeError: open()
# got an unexpected keyword argument 'metadata_errors'"); so brach der Hör-Check bei jedem Song ab.
import json
import sys
import wave

MARKER = "HOERCHECK "
RATE = 16000                    # so viele Proben pro Sekunde erwartet faster-whisper


def without_links() -> None:
    """Echte Modelldateien statt Verknüpfungen (siehe rating_worker.py)."""
    try:
        import huggingface_hub.file_download as download
    except ImportError:
        return
    download.are_symlinks_supported = lambda *args, **kwargs: False


def av_without_metadata_errors() -> None:
    """Falls doch PyAV liest (alte App ohne "samples"): ein av.open, das metadata_errors weglässt, wenn PyAV es nicht
    mehr kennt (ab 19.0)."""
    try:
        import av
    except ImportError:
        return
    original = av.open
    if getattr(original, "vloid", False):
        return

    def open_(*args, **kwargs):
        try:
            return original(*args, **kwargs)
        except TypeError as e:
            if "metadata_errors" not in kwargs or "metadata_errors" not in str(e):
                raise
            kwargs.pop("metadata_errors")
            return original(*args, **kwargs)
    open_.vloid = True
    av.open = open_


def read_samples(path: str):
    """Die vorbereitete WAV (16 kHz, mono, 16 Bit) als float32-Zahlen zwischen -1 und 1, ohne PyAV."""
    import numpy as np
    with wave.open(path, "rb") as f:
        if f.getsampwidth() != 2 or f.getframerate() != RATE:
            raise ValueError(f"{path}: erwartet 16 kHz und 16 Bit, nicht {f.getframerate()} Hz und "
                             f"{8 * f.getsampwidth()} Bit")
        channels = f.getnchannels()
        data = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    return data


def main(path: str) -> int:
    from faster_whisper import WhisperModel

    with open(path, encoding="utf-8") as f:
        order = json.load(f)
    without_links()
    av_without_metadata_errors()
    audio = read_samples(order["samples"]) if order.get("samples") else order["audio"]
    model = WhisperModel(order["model"], device="cpu", compute_type="int8", download_root=order.get("folder"))
    segments, _ = model.transcribe(audio, language="ja", word_timestamps=True, beam_size=5,
                                   condition_on_previous_text=False, vad_filter=False)
    words = []
    for segment in segments:
        for word in segment.words or ():
            words.append({"start": round(float(word.start), 3), "end": round(float(word.end), 3),
                          "word": word.word, "p": round(float(word.probability), 3)})
    with open(order["output"], "w", encoding="utf-8") as f:
        json.dump(words, f, ensure_ascii=False)
    print(MARKER + str(len(words)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
