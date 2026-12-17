#!/usr/bin/env python3
"""
Create the NARRATED video: silent animation + free AI voice (Microsoft neural voices via edge-tts).

    pip install edge-tts
    python3 tools/add_ai_voice.py                     # -> dma_narrated_ai_voice.mp4
    python3 tools/add_ai_voice.py --voice en-US-AriaNeural
    python3 tools/add_ai_voice.py --list-voices       # show English voices

Needs: Python 3, FFmpeg, internet connection (edge-tts is free, no account or key).
Every narration line is spoken inside its own time slot, so the voice always stays in
sync with the animation and the subtitles. Long lines are sped up slightly (max 1.35x).
"""
import argparse, asyncio, json, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEECH_MAP = [
    (r"I/O", "I O"), (r"R/W", "R W"), (r"\bDMAC\b", "D M A controller"), (r"\bDMA\b", "D M A"),
    (r"\bCPU\b", "C P U"), (r"\bAR\b", "A R"), (r"\bWC\b", "W C"), (r"\bIE\b", "I E"),
    (r"\bIRQ\b", "I R Q"), (r"\bBR\b", "B R"), (r"\bBG\b", "B G"), (r"\bDREQ\b", "D R E Q"),
    (r"\bDACK\b", "D A C K"), (r"\bDDCO\b", "D D C O"),
]


def spoken(text):
    for pat, rep in SPEECH_MAP:
        text = re.sub(pat, rep, text)
    return text


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", str(path)])
    return float(out.strip())


async def synth_all(texts, voice, rate, folder, dry):
    paths = []
    if not dry:
        import edge_tts
    for i, text in enumerate(texts):
        p = folder / f"c{i:03d}.mp3"
        if dry:   # test mode: a short beep instead of speech
            run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=2", str(p)])
        else:
            for attempt in range(3):
                try:
                    await edge_tts.Communicate(spoken(text), voice, rate=rate).save(str(p))
                    break
                except Exception as e:           # network hiccup: retry
                    if attempt == 2:
                        raise
                    print("retrying cue", i, e)
        paths.append(p)
        print(f"voice {i + 1}/{len(texts)}", end="\r", flush=True)
    print()
    return paths


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", default="en-IN-NeerjaNeural")
    ap.add_argument("--rate", default="+0%", help='speaking rate, e.g. "-5%%" or "+10%%"')
    ap.add_argument("--video", default=str(ROOT / "dma_animation_silent.mp4"))
    ap.add_argument("--out", default=str(ROOT / "dma_narrated_ai_voice.mp4"))
    ap.add_argument("--list-voices", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="test the pipeline with beeps (no internet)")
    a = ap.parse_args()

    if a.list_voices:
        import edge_tts
        for v in asyncio.run(edge_tts.list_voices()):
            if v["Locale"].startswith("en-"):
                print(v["ShortName"], "-", v["Gender"])
        return

    data = json.loads(re.search(r"window.SCENES = (.*);", (ROOT / "scenes.js").read_text(encoding="utf-8"), re.S).group(1))
    cues = [c for s in data["scenes"] for c in s["cues"]]

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        clips = asyncio.run(synth_all([c["text"] for c in cues], a.voice, a.rate, tmp, a.dry_run))
        wavs = []
        for i, (c, clip) in enumerate(zip(cues, clips)):
            slot = c["dur"] - 0.1
            d = duration(clip)
            tempo = max(1.0, d / slot)
            if tempo > 1.35:
                print(f"warning: cue {i} needs {tempo:.2f}x speed (clamped to 1.35)")
                tempo = 1.35
            w = tmp / f"w{i:03d}.wav"
            run(["ffmpeg", "-y", "-i", str(clip), "-af", f"atempo={tempo:.4f},apad", "-t", f"{c['dur']:.3f}",
                 "-ar", "44100", "-ac", "1", str(w)])
            wavs.append(w)
        lst = tmp / "list.txt"
        lst.write_text("".join(f"file '{w.as_posix()}'\n" for w in wavs))
        narr = tmp / "narration.wav"
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(narr)])
        run(["ffmpeg", "-y", "-i", a.video, "-i", str(narr), "-map", "0:v", "-map", "1:a",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", a.out])
    print("written", a.out)


if __name__ == "__main__":
    main()
