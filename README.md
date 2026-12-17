# Direct Memory Access (DMA) - Animated Educational Video + Interactive DMA Studio

**Course:** Digital Design and Computer Organization (DDCO) - Module 4, Section 4.7 (DMA)
**Length:** about 6 minutes 15 seconds | **Language:** simple English | **Cost:** 100 % free tools

An animated, narrated (AI voice), subtitled explanation of DMA, built with plain HTML, CSS and JavaScript
(no frameworks, no paid services). Suitable for an engineering-college presentation.

## Two ways to use it

* **`index.html` = DMA Studio** (interactive, like a lab website): guided slow-motion **Lessons** with Prev/Play/Next/Replay,
  **Concepts** (9 cards with "Watch Animated Demo" and "Listen"), **Explore** (a Transfer Runner for cycle stealing / burst
  mode with your own address and word count, plus a Handshake Lab that warns about wrong order, e.g. bus contention),
  and a **Quiz** (8 questions with hints). It has AI voice, playback speed, Test Voice and UI sound effects.
* **`video.html` = plain video player** used to export the MP4 (6 min 15 s) and the narrated video.

Everything is free: the AI voice is your browser's built-in speech engine and the sounds are made with Web Audio.

## What the video covers

| Topic | Where it appears |
|---|---|
| What DMA is and why it is needed (programmed I/O vs DMA) | Scene 2 |
| CPU, Main Memory, DMA Controller, I/O Device, system bus, BR / BG / INT lines | Scene 3 |
| Address Register (AR), Word Count Register (WC), Status and Control Register (R/W, Done, IE, IRQ) | Scene 4 |
| Complete working of DMA, step by step (8 steps + repeat + interrupt) | Scene 5 |
| Cycle Stealing mode | Scene 6 |
| Block (Burst) mode | Scene 7 |
| Advantages of DMA (6 points) | Scene 8 |
| Summary | Scene 9 |

> The text was written to match the standard Section 4.7 content. If your own module PDF has an extra
> point, add a cue in `build.py` (see "Customize") and run `python3 build.py`.

## Project structure

```
dma-video/
|-- index.html                 DMA Studio (lessons, concepts, explore, quiz) - open this file
|-- video.html                 Plain video player (used for MP4 export)
|-- studio.js / studio.css     Studio tabs, lab, quiz, sound effects
|-- style.css                  Styling
|-- script.js                  Animation engine, narration, subtitles
|-- scenes.js                  Auto-generated scene data (from build.py)
|-- build.py                   Narration + animation cues -> scenes.js, subtitles, script
|-- dma_animation_silent.mp4   Ready-made video (animation + burned-in subtitles, no voice)
|-- subtitles/
|   |-- dma_subtitles.srt      SubRip subtitles
|   `-- dma_subtitles.vtt      WebVTT subtitles
|-- diagrams/                  PNG diagrams (block diagram, registers, steps, modes ...)
|   `-- dma_flowchart.svg      Flowchart of the DMA working
|-- docs/
|   |-- narration_script.md    Full narration script with timestamps
|   `-- viva_questions.md      15 practice questions and answers
`-- tools/
    |-- render_video.py        Export the animation to MP4 (Playwright + FFmpeg)
    |-- add_ai_voice.py        Add free AI voice -> dma_narrated_ai_voice.mp4
    `-- export_diagrams.py     Export the PNG diagrams
```

## How to run

1. Download or clone the folder.
2. Double-click **`index.html`** (the Studio; use `video.html` for the plain video) (Chrome, Edge or Firefox). No server or install needed.
3. Click **Start the DMA presentation**.

Optional local server: `python3 -m http.server 8000` and open `http://localhost:8000`.

**Controls:** Play/Pause (Space), previous/next scene (arrow keys), scene menu, seek bar,
AI voice on/off, Subtitles on/off, speed, voice choice, **Present** (full screen, key F).

The AI voice uses your browser's built-in text-to-speech (free). Pick the best voice in the voice menu (Edge "Natural" voices sound best).

## Get the narrated video with AI voice (no need to record your own voice) - free

**Option 1 - on GitHub, one click (recommended for sending to your teacher):**
1. Push this folder to your repository (see "Publish on GitHub" below).
2. Open the repository's **Actions** tab, choose **Build narrated video (AI voice)**, click **Run workflow**.
3. After 2-3 minutes the file **`dma_narrated_ai_voice.mp4`** appears in the repository (and as a download in the run).
   Send your teacher the repository link.

**Option 2 - on your own computer:**
```bash
pip install edge-tts
python3 tools/add_ai_voice.py                 # creates dma_narrated_ai_voice.mp4
python3 tools/add_ai_voice.py --voice en-US-AriaNeural   # try another voice
```
Needs Python, FFmpeg and internet (edge-tts is free, no account). Other English voices: `--list-voices`.

**Option 3 - record the live player:** press **Present** (full screen) with AI voice on and screen-record
with OBS Studio or Xbox Game Bar (`Win + G`) with system audio enabled.

## Other ways to make a video file - free

**Record the live player with your own microphone:**
1. Open `video.html`, press **Present** (full screen), and start a free screen recorder with your microphone on:
   OBS Studio (Windows/Mac/Linux), Xbox Game Bar `Win + G` (Windows), or `Shift + Cmd + 5` (macOS).
2. Press Start. The subtitles are burned into the picture. Stop recording after "Thank you for watching".

**Or use the ready-made silent MP4** (`dma_animation_silent.mp4`) and record your own voice-over
with the script in `docs/narration_script.md` (e.g. in the free Clipchamp, DaVinci Resolve or Audacity + FFmpeg).

**Re-render the MP4 yourself:**
```bash
pip install playwright && playwright install chromium
python3 tools/render_video.py --fps 15 --start 0 --end 190
python3 tools/render_video.py --fps 15 --start 190 --end 0
python3 tools/render_video.py --assemble --fps 15
```

**Add an audio track to the MP4 (FFmpeg, free):**
```bash
ffmpeg -i dma_animation_silent.mp4 -i my_voice.mp3 -c:v copy -c:a aac -shortest dma_final.mp4
```

**Use the external subtitles instead of burned-in ones:** open the MP4 in VLC and load
`subtitles/dma_subtitles.srt`, or upload both to YouTube (Subtitles > Upload file).

## Customize

* Your name / USN on the title slide: edit the "Presented by" line in `index.html` and `video.html`.
* Wording, timing or animation steps: edit the `SCENES` list in `build.py`, then run `python3 build.py`
  (regenerates `scenes.js`, both subtitle files and the narration script).
* Colours and fonts: `style.css`.

## Publish on GitHub (free)

```bash
git init
git add .
git commit -m "DMA animated video - DDCO Module 4"
git branch -M main
git remote add origin https://github.com/<your-username>/dma-video.git
git push -u origin main
```
To get a live link: repository **Settings > Pages > Deploy from branch > main / root**.

## How it works (for the report)

* `build.py` holds the narration and, for every sentence, a list of animation actions
  (`packet`, `hl`, `text`, `wire`, `tl`, `reveal` ...). It computes the timing and writes all outputs.
* `script.js` runs the cues: packets move along SVG paths with `getPointAtLength`, blocks glow,
  registers update, and each sentence is spoken with the Web Speech API and shown as a subtitle.
* The page can also run on a virtual clock (`video.html?render=1`) so that `tools/render_video.py`
  can capture exact frames for the MP4.

## Credits

Made with HTML, CSS, JavaScript, Python, Playwright and FFmpeg - all free and open source. MIT License.
