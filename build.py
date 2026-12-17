#!/usr/bin/env python3
"""
build.py - single source of truth for the DMA video project.

Edit the SCENES list below (narration text + animation actions), then run:

    python3 build.py

It regenerates:
    scenes.js                      (data used by the HTML animation player)
    subtitles/dma_subtitles.srt    (SubRip subtitles)
    subtitles/dma_subtitles.vtt    (WebVTT subtitles)
    docs/narration_script.md       (printable narration script with timestamps)

Only the Python standard library is used.
"""
import json
import re
import textwrap
from pathlib import Path

ROOT = Path(__file__).parent

# ---------------------------------------------------------------- timing model
WORDS_PER_SEC = 2.6      # ~156 words per minute (normal teaching pace)
PAUSE = 0.4              # pause after every narration line (seconds)
MIN_DUR = 2.4            # shortest allowed line (seconds)

# ---------------------------------------------------------------- colours
PURPLE, AMBER, GREEN, RED, CYAN, BLUE = (
    "#c084fc", "#fbbf24", "#4ade80", "#f87171", "#22d3ee", "#38bdf8")

DMA_PARTS = ["dmacG", "iodmacG"]
WIRES = ["w_br", "w_bg", "w_int"]


def cue(text, *actions, hl=None, banner=None):
    """Create one narration line with its animation actions."""
    acts = []
    if banner is not None:
        acts.append(["banner", banner])
    if hl is not None:
        acts.append(["clearhl"])
        if hl:
            acts.append(["hl", *hl])
    acts.extend(actions)
    return {"text": text, "actions": acts}


def packet(path, label, color, dur=1400, delay=0):
    return ["packet", path, label, color, dur, delay]


def later(ms, action):
    return ["after", ms, action]


# ---------------------------------------------------------------- the video
SCENES = [
    # ------------------------------------------------------------------ 1
    {
        "id": "intro", "title": "Introduction",
        "visual": "Title slide: 'Direct Memory Access (DMA)', DDCO Module 4, Section 4.7.",
        "cues": [
            cue("Welcome to this presentation on Digital Design and Computer Organization, Module 4.",
                ["scene", "title"], ["banner", ""]),
            cue("Our topic is Direct Memory Access, or DMA, from Section 4.7."),
            cue("We will see what DMA is, how it works step by step, its two modes, and its advantages."),
        ],
    },
    # ------------------------------------------------------------------ 2
    {
        "id": "what", "title": "What is DMA?",
        "visual": "CPU, Memory and I/O device. First the slow programmed-I/O path through the CPU, "
                  "then the DMA controller appears and data flows directly I/O -> Memory.",
        "cues": [
            cue("Computers must move data between memory and slower I/O devices, such as a disk.",
                ["scene", "main"], ["reset"], ["text", "io_st", "Block of data ready"],
                hl=["io"], banner="Why do we need DMA?"),
            cue("Without DMA, the CPU handles every single word itself.",
                ["text", "cpu_st", "Copying every word"], hl=["cpu"]),
            cue("It reads each word from the device into a register, then writes it to memory, again and again.",
                packet("p_prog1", "Word", PURPLE, 1500),
                packet("p_prog2", "Word", PURPLE, 1500, 1500),
                packet("p_prog1", "Word", PURPLE, 1500, 3400),
                packet("p_prog2", "Word", PURPLE, 1500, 4900),
                hl=["cpu", "io", "mem"]),
            cue("This is called programmed I/O. It keeps the CPU busy, and it is slow for large blocks of data.",
                hl=["cpu"], banner="Programmed I/O: slow and the CPU stays busy"),
            cue("The solution is DMA. A special hardware unit moves data directly between the I/O device and main memory.",
                ["hide", "iobusG"], ["show", *DMA_PARTS],
                ["text", "cpu_st", "Running program"],
                hl=["dmac"], banner="DMA = direct transfer between I/O device and memory"),
            cue("The CPU only starts the transfer. Then it continues with other work, while the data flows straight into memory.",
                ["text", "cpu_st", "Running other tasks"],
                packet("p_io_dmac", "Data", PURPLE, 1300),
                packet("p_dmac_mem", "Data", PURPLE, 1500, 1300),
                packet("p_io_dmac", "Data", PURPLE, 1300, 3200),
                packet("p_dmac_mem", "Data", PURPLE, 1500, 4500),
                hl=["dmac"]),
        ],
    },
    # ------------------------------------------------------------------ 3
    {
        "id": "components", "title": "Components of a DMA System",
        "visual": "Each block (CPU, Memory, I/O device, DMA controller, system bus, BR/BG/INT lines) "
                  "is highlighted in turn.",
        "cues": [
            cue("A DMA system has four main parts.",
                ["reset"], ["show", *DMA_PARTS], ["hide", "iobusG"],
                hl=[], banner="Components of a DMA system"),
            cue("First, the CPU. It controls the system. It programs the DMA controller before a transfer, and responds to it afterwards.",
                hl=["cpu"], banner="1. CPU  -  the system controller"),
            cue("Second, the main memory. It stores programs and data. In DMA, memory is the source or the destination of the data.",
                hl=["mem"], banner="2. Main Memory  -  source or destination of data"),
            cue("Third, the I/O device, such as a disk. It produces or consumes data, and it sends a DMA request when it is ready.",
                packet("p_dreq", "DREQ", CYAN, 1400),
                hl=["io"], banner="3. I/O Device  -  sends the DMA request"),
            cue("Fourth, the DMA controller. This special hardware can take over the system bus and move data by itself.",
                hl=["dmac"], banner="4. DMA Controller  -  moves data without the CPU"),
            cue("All of them are connected through the system bus, which carries address, data and control signals.",
                hl=["bus"], banner="System bus  =  Address + Data + Control lines"),
            cue("The controller also has direct lines to the CPU: Bus Request, Bus Grant, and Interrupt.",
                ["show", *WIRES], ["wire", "w_br", "on"], ["wire", "w_bg", "on"], ["wire", "w_int", "on"],
                hl=["w_br", "w_bg", "w_int"], banner="Control lines:  BR  .  BG  .  INT"),
        ],
    },
    # ------------------------------------------------------------------ 4
    {
        "id": "registers", "title": "DMA Controller Registers",
        "visual": "Zoom on the three registers: Address Register, Word Count Register, "
                  "Status and Control Register with its R/W, Done, IE and IRQ bits.",
        "cues": [
            cue("Inside the controller are three important registers. The CPU can read and write them like memory locations.",
                ["reset"], ["show", *DMA_PARTS], ["hide", "iobusG"],
                hl=["dmac"], banner="DMA controller registers"),
            cue("The Address Register, AR, holds the starting memory address of the block. After each word, it is incremented.",
                ["text", "ar_v", "2000"],
                ["info", "Address Register (AR)", "Holds the memory address of the word",
                 "that is being transferred.", "Incremented after every word."],
                hl=["ar"], banner="Address Register (AR)"),
            cue("The Word Count Register, WC, holds the number of words to transfer. After each word, it is decremented. At zero, the block is complete.",
                ["text", "wc_v", "4"],
                ["info", "Word Count Register (WC)", "Holds the number of words still",
                 "to be transferred.", "Decremented after every word.", "WC = 0  means the block is complete."],
                hl=["wc"], banner="Word Count Register (WC)"),
            cue("The Status and Control Register controls the operation and reports the state of the transfer.",
                ["text", "scr_v", "R/W=0 Done=0 IE=1"],
                ["info", "Status and Control Register"],
                hl=["scr"], banner="Status and Control Register"),
            cue("The R/W bit gives the direction. One means read, from memory to the device. Zero means write, from the device to memory.",
                ["infoadd", "R/W = 1 : Memory -> I/O device (read)"],
                ["infoadd", "R/W = 0 : I/O device -> Memory (write)"],
                hl=["scr"]),
            cue("The Done flag is set to one when the block transfer is finished, and the controller is ready for a new command.",
                ["infoadd", "Done = 1 : block transfer finished"],
                hl=["scr"]),
            cue("The IE bit enables an interrupt at the end of the transfer. The IRQ bit shows that the controller has requested one.",
                ["infoadd", "IE = 1 : interrupt enabled"],
                ["infoadd", "IRQ = 1 : interrupt requested"],
                hl=["scr"]),
        ],
    },
    # ------------------------------------------------------------------ 5
    {
        "id": "working", "title": "Working of DMA - Step by Step",
        "visual": "Animated packets travel along the buses for each step: Init, DREQ, BR, BG, DACK + address, "
                  "data transfer, AR/WC update, repeat, Done + interrupt.",
        "cues": [
            cue("Now, the complete working of DMA, step by step.",
                ["reset"], ["show", *DMA_PARTS, *WIRES], ["hide", "iobusG"],
                hl=["dmac"], banner="DMA working: step by step"),
            cue("Step 1. The CPU initializes the controller. Over the system bus, it writes the start address into AR, the word count into WC, and the direction into the Status and Control Register.",
                ["text", "cpu_st", "Programming the DMAC"],
                packet("p_cpu_dmac", "Init", AMBER, 2000),
                later(2000, ["text", "ar_v", "2000"]),
                later(2200, ["text", "wc_v", "4"]),
                later(2400, ["text", "scr_v", "R/W=0 Done=0 IE=1"]),
                hl=["cpu", "ar", "wc", "scr"], banner="Step 1: CPU initializes the DMA controller"),
            cue("Step 2. The CPU starts the controller and returns to other work. From now on, the CPU is free.",
                ["text", "cpu_st", "Running other tasks"],
                hl=["cpu"], banner="Step 2: CPU is free to run other programs"),
            cue("Step 3. When the device has data ready, it sends a DMA request to the controller.",
                ["text", "io_st", "Data ready!"],
                packet("p_dreq", "DREQ", CYAN, 1500),
                hl=["io"], banner="Step 3: DMA request (DREQ) from the device"),
            cue("Step 4. The controller sends a Bus Request to the CPU, asking for control of the bus.",
                packet("p_br", "BR", AMBER, 1700), ["wire", "w_br", "on"],
                hl=["dmac", "w_br"], banner="Step 4: Bus Request (BR) to the CPU"),
            cue("Step 5. The CPU finishes its current bus cycle, releases the bus, and sends back a Bus Grant.",
                ["text", "cpu_st", "Bus released"],
                packet("p_bg", "BG", GREEN, 1800), ["wire", "w_bg", "on"],
                hl=["cpu", "w_bg"], banner="Step 5: Bus Grant (BG) from the CPU"),
            cue("Step 6. The controller is now bus master. It sends a DMA acknowledge to the device, and places the address from AR on the address bus.",
                packet("p_dack", "DACK", CYAN, 1500),
                packet("p_dmac_mem", "Addr", AMBER, 1800, 1200),
                hl=["dmac", "bus"], banner="Step 6: DMAC is bus master - DACK + address"),
            cue("Step 7. The word moves from the device, through the controller, into that memory location.",
                packet("p_io_dmac", "Data", PURPLE, 1300),
                packet("p_dmac_mem", "Data", PURPLE, 1500, 1300),
                later(2800, ["mem", 0, "2000 : W1"]),
                hl=["io", "dmac", "mem"], banner="Step 7: Data transfer, I/O -> DMAC -> Memory"),
            cue("Step 8. The controller increments AR and decrements WC.",
                ["text", "ar_v", "2001"], ["text", "wc_v", "3"],
                hl=["ar", "wc"], banner="Step 8: AR = AR + 1,   WC = WC - 1"),
            cue("Steps 3 to 8 repeat for every word, until WC reaches zero.",
                packet("p_io_dmac", "Data", PURPLE, 800, 0),
                packet("p_dmac_mem", "Data", PURPLE, 900, 800),
                later(1700, ["mem", 1, "2001 : W2"], ),
                packet("p_io_dmac", "Data", PURPLE, 800, 1900),
                packet("p_dmac_mem", "Data", PURPLE, 900, 2700),
                later(3600, ["mem", 2, "2002 : W3"]),
                packet("p_io_dmac", "Data", PURPLE, 800, 3800),
                packet("p_dmac_mem", "Data", PURPLE, 900, 4600),
                later(5500, ["mem", 3, "2003 : W4"]),
                later(5500, ["text", "ar_v", "2004"]),
                later(5500, ["text", "wc_v", "0"]),
                hl=["ar", "wc", "mem"], banner="Repeat for every word until WC = 0"),
            cue("When WC is zero, the Done flag is set. If IE is set, the controller raises an interrupt, and releases the bus.",
                ["text", "scr_v", "Done=1 IE=1 IRQ=1"],
                ["text", "io_st", "Transfer complete"],
                packet("p_int", "INT", RED, 1800), ["wire", "w_int", "on"],
                hl=["scr", "w_int"], banner="Block complete: Done = 1, interrupt raised"),
            cue("The CPU regains the bus, runs the interrupt service routine, and knows that the transfer is complete.",
                ["text", "cpu_st", "Servicing interrupt"],
                hl=["cpu"], banner="CPU handles the interrupt - transfer complete"),
        ],
    },
    # ------------------------------------------------------------------ 6
    {
        "id": "steal", "title": "Cycle Stealing Mode",
        "visual": "Bus-ownership timeline: CPU and DMA controller alternate, DMA takes one cycle per word.",
        "cues": [
            cue("DMA works in two modes. The first is cycle stealing mode.",
                ["scene", "timeline"], ["tl", "clear"],
                ["tlinfo", "Cycle Stealing"], banner="Mode 1: Cycle Stealing"),
            cue("Here, the controller transfers only one word at a time. It steals one memory cycle from the CPU, and then gives the bus back.",
                ["tl", "steal"], ["tlinfoadd", "One word per stolen memory cycle"]),
            cue("The CPU and the DMA controller share the bus and take turns, so the CPU is slowed down only slightly.",
                ["tlinfoadd", "CPU and DMAC take turns on the bus"]),
            cue("This mode suits slow devices, because the CPU keeps working between transfers.",
                ["tlinfoadd", "Best for slow devices"]),
        ],
    },
    # ------------------------------------------------------------------ 7
    {
        "id": "burst", "title": "Block (Burst) Mode",
        "visual": "Bus-ownership timeline: the DMA controller keeps the bus for a long continuous burst.",
        "cues": [
            cue("The second is block mode, also called burst mode.",
                ["tl", "clear"], ["tlinfo", "Block (Burst) Mode"],
                banner="Mode 2: Block (Burst) Mode"),
            cue("The controller gets the bus and keeps it for the whole block. All words are transferred in one continuous burst, and then the bus is released.",
                ["tl", "burst"], ["tlinfoadd", "Whole block in one continuous burst"]),
            cue("During the burst, the CPU cannot access memory, so it must wait.",
                ["tlinfoadd", "CPU waits during the burst"]),
            cue("This mode gives the highest transfer speed, and suits fast devices and large blocks.",
                ["tlinfoadd", "Fastest transfer; best for fast devices"]),
        ],
    },
    # ------------------------------------------------------------------ 8
    {
        "id": "advantages", "title": "Advantages of DMA",
        "visual": "Six advantage cards appear one by one.",
        "cues": [
            cue("Now, let us look at the advantages of DMA.",
                ["scene", "adv"], ["reveal", "adv", 0], banner="Advantages of DMA"),
            cue("One. High-speed data transfer, because data moves directly between the device and memory.",
                ["reveal", "adv", 1]),
            cue("Two. The CPU is free to execute other programs during the transfer.",
                ["reveal", "adv", 2]),
            cue("Three. Less CPU overhead, since no instruction is needed to move each word.",
                ["reveal", "adv", 3]),
            cue("Four. It is efficient for large blocks of data, like disk, audio and video.",
                ["reveal", "adv", 4]),
            cue("Five. Fewer interrupts. Only one interrupt is raised, at the end of the block.",
                ["reveal", "adv", 5]),
            cue("Six. Computation and I/O happen in parallel, so the whole system performs better.",
                ["reveal", "adv", 6]),
        ],
    },
    # ------------------------------------------------------------------ 9
    {
        "id": "summary", "title": "Summary",
        "visual": "Five key points, then 'Thank You'.",
        "cues": [
            cue("To summarize. DMA transfers a block of data directly between an I/O device and memory, under control of the DMA controller.",
                ["scene", "summary"], ["reveal", "sum", 1], banner="Summary"),
            cue("The CPU only programs the three registers: Address, Word Count, and Status and Control, and then handles one interrupt at the end.",
                ["reveal", "sum", 2]),
            cue("The steps are: initialize, DMA request, bus request, bus grant, transfer, and interrupt.",
                ["reveal", "sum", 3]),
            cue("Cycle stealing gives the CPU more bus time, and burst mode gives the fastest transfer.",
                ["reveal", "sum", 4]),
            cue("Together, DMA makes the system faster, and keeps the CPU free for useful work.",
                ["reveal", "sum", 5]),
            cue("Thank you for watching.",
                ["reveal", "sum", 6]),
        ],
    },
]


# ---------------------------------------------------------------- helpers
def words(text):
    return len(text.split())


def cue_duration(text):
    return round(max(MIN_DUR, words(text) / WORDS_PER_SEC + PAUSE), 2)


def split_sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def subtitle_chunks(text, limit=88):
    """Split a narration line into readable subtitle chunks (<= 2 lines each)."""
    pieces = []
    for sent in split_sentences(text):
        if len(sent) <= limit:
            pieces.append(sent)
        else:                                   # split long sentence at commas
            parts, cur = re.split(r"(?<=,)\s+", sent), ""
            for p in parts:
                if cur and len(cur) + 1 + len(p) > limit:
                    pieces.append(cur)
                    cur = p
                else:
                    cur = (cur + " " + p).strip()
            if cur:
                pieces.append(cur)
    chunks, cur = [], ""                        # merge short neighbours
    for p in pieces:
        if cur and len(cur) + 1 + len(p) <= limit:
            cur += " " + p
        else:
            if cur:
                chunks.append(cur)
            cur = p
    if cur:
        chunks.append(cur)
    return chunks


def ts(sec, sep=","):
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02}{sep}{ms:03}"


def mmss(sec):
    return f"{int(sec // 60):02}:{int(sec % 60):02}"


# ---------------------------------------------------------------- build
def main():
    t = 0.0
    subs = []                                   # (start, end, text)
    out_scenes = []
    flat_index = 0
    script_lines = []

    for s in SCENES:
        scene_start = t
        cues_out = []
        for c in s["cues"]:
            dur = cue_duration(c["text"])
            chunks = subtitle_chunks(c["text"])
            total_chars = sum(len(x) for x in chunks)
            speak_time = dur - PAUSE
            off = 0.0
            sub_items = []
            for ch in chunks:
                d = speak_time * len(ch) / total_chars
                sub_items.append({"text": ch, "offset": round(off, 2)})
                subs.append((t + off, t + off + d - 0.05, ch))
                off += d
            cues_out.append({
                "text": c["text"], "actions": c["actions"],
                "start": round(t, 2), "dur": dur, "subs": sub_items, "index": flat_index,
            })
            flat_index += 1
            t += dur
        out_scenes.append({"id": s["id"], "title": s["title"], "start": round(scene_start, 2),
                           "cues": cues_out})
    total = round(t, 2)

    # scenes.js ------------------------------------------------------------
    data = {"total": total, "scenes": out_scenes}
    (ROOT / "scenes.js").write_text(
        "/* AUTO-GENERATED by build.py - edit build.py, not this file. */\n"
        "window.SCENES = " + json.dumps(data, indent=1, ensure_ascii=False) + ";\n",
        encoding="utf-8")

    # subtitles -------------------------------------------------------------
    (ROOT / "subtitles").mkdir(exist_ok=True)
    srt, vtt = [], ["WEBVTT", ""]
    for n, (a, b, txt) in enumerate(subs, 1):
        wrapped = "\n".join(textwrap.wrap(txt, 46))
        srt += [str(n), f"{ts(a)} --> {ts(b)}", wrapped, ""]
        vtt += [f"{ts(a, '.')} --> {ts(b, '.')}", wrapped, ""]
    (ROOT / "subtitles" / "dma_subtitles.srt").write_text("\n".join(srt), encoding="utf-8")
    (ROOT / "subtitles" / "dma_subtitles.vtt").write_text("\n".join(vtt), encoding="utf-8")

    # narration script ---------------------------------------------------------
    total_words = sum(words(c["text"]) for s in SCENES for c in s["cues"])
    script_lines += [
        "# Video Narration Script - Direct Memory Access (DMA)",
        "",
        "**Course:** Digital Design and Computer Organization (DDCO) - Module 4, Section 4.7  ",
        f"**Estimated running time:** {mmss(total)} ({total_words} words at about 156 words/min)  ",
        "**Language:** Simple English  ",
        "",
        "> Read the narration in a calm, clear teaching voice. The timestamps match "
        "`subtitles/dma_subtitles.srt`.",
        "",
    ]
    for s, so in zip(SCENES, out_scenes):
        script_lines += [f"## Scene {SCENES.index(s) + 1}: {s['title']}  `[{mmss(so['start'])}]`", "",
                         f"*On screen:* {s['visual']}", ""]
        for c in so["cues"]:
            script_lines.append(f"- `{mmss(c['start'])}`  {c['text']}")
        script_lines.append("")
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "narration_script.md").write_text("\n".join(script_lines), encoding="utf-8")

    print(f"Scenes: {len(SCENES)}   Cues: {flat_index}   Words: {total_words}")
    print(f"Estimated duration: {mmss(total)} ({total:.0f} s)   Subtitle entries: {len(subs)}")


if __name__ == "__main__":
    main()
