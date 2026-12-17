#!/usr/bin/env python3
"""
Export the animation to an MP4 (free: Playwright + FFmpeg).

The page is opened in "render mode" (video.html?render=1) with a virtual clock,
so every frame is perfectly timed. Subtitles are burned into the picture.
The exported video is SILENT - add the voice-over by recording your own voice or
by screen-recording the live player with "Voice" enabled (see README.md).

Setup (once):   pip install playwright && playwright install chromium
Usage:          python3 tools/render_video.py                # whole video
                python3 tools/render_video.py --fps 10 --start 0 --end 120   # a part
                python3 tools/render_video.py --assemble     # frames -> MP4
"""
import argparse, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRAMES = ROOT / "tools" / "frames"


def capture(fps, start, end):
    from playwright.sync_api import sync_playwright
    FRAMES.mkdir(exist_ok=True)
    step_ms = 1000.0 / fps
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.goto((ROOT / "video.html").as_uri() + "?render=1")
        page.evaluate("window.__dma.start()")
        total = page.evaluate("window.__dma.total")
        end = min(end if end else total, total)
        n = 0
        frame = 0
        while True:
            t = frame / fps
            if t >= end or page.evaluate("window.__dma.ended()"):
                break
            if t >= start:
                page.screenshot(path=str(FRAMES / f"f{frame:06d}.jpg"), type="jpeg", quality=88)
                n += 1
            page.evaluate(f"window.__dma.step({step_ms})")
            frame += 1
        browser.close()
    print(f"captured {n} frames ({start}s - {end:.0f}s)")


def assemble(fps, out):
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg not found - install the free FFmpeg first.")
    subprocess.check_call([
        "ffmpeg", "-y", "-framerate", str(fps), "-i", str(FRAMES / "f%06d.jpg"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", str(out)])
    print("written", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fps", type=int, default=10)
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--end", type=float, default=0)
    ap.add_argument("--assemble", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "dma_animation_silent.mp4"))
    a = ap.parse_args()
    if a.assemble:
        assemble(a.fps, a.out)
    else:
        capture(a.fps, a.start, a.end)
