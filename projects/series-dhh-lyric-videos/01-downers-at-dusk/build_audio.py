#!/usr/bin/env python3
"""
Builds weighted audio master (`audio/master.wav`) combining the raw music clip
with subtle physical SFX accents defined in spec.json (@getkeyframes Lesson 3: Sound = Weight).
"""
import json
import math
import wave
from pathlib import Path
import numpy as np

BASE_DIR = Path(__file__).resolve().parent


def synthesize_sfx(cue: dict, sr: int) -> np.ndarray:
    ctype = cue["type"]
    if ctype == "bulb_click":
        n = int(sr * 0.14)
        t = np.arange(n) / sr
        click = np.sin(2 * np.pi * 1650 * t) * np.exp(-t * 95) * 0.45
        hum = np.sin(2 * np.pi * 110 * t) * np.exp(-t * 18) * 0.35
        sig = click + hum
    elif ctype == "sub_swell":
        dur = float(cue.get("dur", 1.0))
        n = int(sr * dur)
        t = np.arange(n) / sr
        env = (t / dur) ** 2.4
        freq = 48.0 + 95.0 * (t / dur) ** 1.5
        phase = 2 * np.pi * np.cumsum(freq) / sr
        noise = np.random.default_rng(7).normal(0, 0.12, n)
        sig = (np.sin(phase) * 0.55 + noise * 0.45) * env
    elif ctype == "kick_impact":
        n = int(sr * 0.28)
        t = np.arange(n) / sr
        freq = 42.0 + 88.0 * np.exp(-t * 28)
        phase = 2 * np.pi * np.cumsum(freq) / sr
        sig = np.sin(phase) * np.exp(-t * 14) * 0.85
    elif ctype == "tick_snap":
        n = int(sr * 0.08)
        t = np.arange(n) / sr
        sig = (np.sin(2 * np.pi * 2400 * t) * 0.5 + np.sin(2 * np.pi * 920 * t) * 0.5) * np.exp(-t * 75)
    else:
        sig = np.zeros(1)

    gain = 10 ** (float(cue.get("gain_db", -16.0)) / 20.0)
    return (sig * gain).astype(np.float32)


def main():
    spec = json.loads((BASE_DIR / "spec.json").read_text(encoding="utf-8"))
    raw_path = BASE_DIR / "audio" / "clip_raw.wav"
    out_path = BASE_DIR / "audio" / "master.wav"

    with wave.open(str(raw_path), "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        frames = wf.readframes(wf.getnframes())

    audio = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    if nch > 1:
        audio = audio.reshape(-1, nch)
    else:
        audio = audio[:, None]

    # Gentle head/tail fades
    fade_in = int(sr * 0.20)
    fade_out = int(sr * 0.55)
    audio[:fade_in] *= np.linspace(0.0, 1.0, fade_in)[:, None]
    audio[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)[:, None]

    for cue in spec["sfx_cues"]:
        start_idx = int(float(cue["t"]) * sr)
        sfx = synthesize_sfx(cue, sr)
        end_idx = min(len(audio), start_idx + len(sfx))
        if end_idx > start_idx:
            audio[start_idx:end_idx] += sfx[: end_idx - start_idx, None]

    peak = np.max(np.abs(audio))
    if peak > 0.96:
        audio *= 0.96 / peak

    pcm = np.clip(audio * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(audio.shape[1])
        wf.setsampwidth(sampwidth)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    print(f"Master audio built -> {out_path} ({len(audio)/sr:.2f}s, {sr}Hz)")


if __name__ == "__main__":
    main()
