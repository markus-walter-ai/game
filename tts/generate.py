"""Erzeugt alle Sprachaufnahmen fuer Operation Filmrolle mit Qwen3-TTS.

Schritt 1: pro Figur eine Referenzstimme mit dem VoiceDesign-Modell entwerfen.
Schritt 2: alle Zeilen mit dem Base-Modell in dieser Stimme sprechen (Voice Clone).
Schritt 3: jede Zeile auf 48 kHz Stereo, Lautheit angleichen, Funkfilter, MP3.

Aufruf:  python tts/generate.py [--only s1,s2] [--skip-design]
"""
import argparse, json, os, subprocess, sys, time
from pathlib import Path

import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "audio"
REF = OUT / "_ref"
RAW = OUT / "_raw"
DATA = json.loads((ROOT / "lines.json").read_text(encoding="utf-8"))

DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"
torch.set_num_threads(os.cpu_count() or 2)
DTYPES = {"bfloat16": torch.bfloat16, "float32": torch.float32, "float16": torch.float16}
# Auf der CPU: grosses Design-Modell in bfloat16 (halber Speicher), kleines Base-Modell in float32
DESIGN_DTYPE = DTYPES[os.environ.get("DESIGN_DTYPE", "bfloat16")]
BASE_DTYPE = DTYPES[os.environ.get("BASE_DTYPE", "bfloat16" if DEVICE != "cpu" else "float32")]
DESIGN_MODEL = os.environ.get("DESIGN_MODEL", "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign")
BASE_MODEL = os.environ.get("BASE_MODEL", "Qwen/Qwen3-TTS-12Hz-0.6B-Base")
RADIO = {"K", "A"}  # Kontrolle und Archiv klingen nach Funk


def load(name, dtype):
    print(f"Lade {name} auf {DEVICE} ({dtype}) ...", flush=True)
    return Qwen3TTSModel.from_pretrained(name, device_map=DEVICE, dtype=dtype)


def design_voices():
    REF.mkdir(parents=True, exist_ok=True)
    model = load(DESIGN_MODEL, DESIGN_DTYPE)
    for key, v in DATA["voices"].items():
        target = REF / f"{key}.wav"
        if target.exists():
            continue
        t = time.time()
        wavs, sr = model.generate_voice_design(text=v["ref_text"], language="German", instruct=v["design"])
        sf.write(target, wavs[0], sr)
        print(f"  Stimme {key} fertig in {time.time() - t:.0f} s", flush=True)
    del model


def speak_lines(only):
    RAW.mkdir(parents=True, exist_ok=True)
    model = load(BASE_MODEL, BASE_DTYPE)
    prompts = {}
    for key, v in DATA["voices"].items():
        audio, sr = sf.read(REF / f"{key}.wav")
        prompts[key] = model.create_voice_clone_prompt(ref_audio=(audio, sr), ref_text=v["ref_text"], x_vector_only_mode=False)
    for line in DATA["lines"]:
        if only and not any(line["id"].startswith(p + "_") for p in only):
            continue
        target = RAW / f"{line['id']}.wav"
        if target.exists():
            continue
        t = time.time()
        wavs, sr = model.generate_voice_clone(text=line["text"], language="German", voice_clone_prompt=prompts[line["speaker"]])
        sf.write(target, wavs[0], sr)
        print(f"  {line['id']} ({len(line['text'])} Zeichen) in {time.time() - t:.0f} s", flush=True)


def master():
    OUT.mkdir(parents=True, exist_ok=True)
    for wav in sorted(RAW.glob("*.wav")):
        spk = wav.stem.split("_")[-1]
        chain = "highpass=f=80,lowpass=f=12000"
        if spk in RADIO:
            chain = "highpass=f=300,lowpass=f=3800,acompressor=threshold=-20dB:ratio=4,volume=1.4"
        chain += ",loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000,pan=stereo|c0=c0|c1=c0,apad=pad_dur=0.25"
        mp3 = OUT / f"{wav.stem}.mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-af", chain, "-c:a", "libmp3lame", "-b:a", "160k", str(mp3)], check=True)
    print(f"MP3s in {OUT}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="Stationen, z. B. s1,s2")
    ap.add_argument("--skip-design", action="store_true")
    ap.add_argument("--design-only", action="store_true")
    a = ap.parse_args()
    only = [x.strip() for x in a.only.split(",") if x.strip()]
    if not a.skip_design:
        design_voices()
    if a.design_only:
        sys.exit(0)
    speak_lines(only)
    master()
