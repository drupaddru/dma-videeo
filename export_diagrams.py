#!/usr/bin/env python3
"""Export key animation frames as PNG diagrams into diagrams/ (free: Playwright)."""
import json, re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
data = json.loads(re.search(r"window.SCENES = (.*);", (ROOT / "scenes.js").read_text(encoding="utf-8"), re.S).group(1))
scene = {s["id"]: s for s in data["scenes"]}

def end_of(sid):   c = scene[sid]["cues"][-1]; return c["start"] + c["dur"] - 0.3
def in_cue(sid, k, off):  c = scene[sid]["cues"][k]; return c["start"] + off

SHOTS = [
    ("01_system_block_diagram", end_of("components")),
    ("02_dma_controller_registers", end_of("registers")),
    ("03_step6_bus_request_grant_ack", in_cue("working", 6, 3.0)),
    ("04_step7_data_transfer", in_cue("working", 7, 1.0)),
    ("05_transfer_complete_interrupt", end_of("working") - 1.0),
    ("06_cycle_stealing_mode", end_of("steal")),
    ("07_block_burst_mode", end_of("burst")),
    ("08_advantages_of_dma", end_of("advantages")),
    ("09_summary", end_of("summary")),
]
(ROOT / "diagrams").mkdir(exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 720})
    pg.goto((ROOT / "video.html").as_uri() + "?render=1")
    pg.evaluate("window.__dma.start(); document.getElementById('subs').style.display='none'")
    for name, t in SHOTS:
        while pg.evaluate("window.__dma.time()") < t and not pg.evaluate("window.__dma.ended()"):
            pg.evaluate("window.__dma.step(100)")
        pg.screenshot(path=str(ROOT / "diagrams" / f"{name}.png"))
        print("saved", name)
    b.close()
