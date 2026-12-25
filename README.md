# SceneLoom

SceneLoom is a local studio for multilingual short videos. Start with a question, script, article or PDF. Review the narration scene by scene, adjust visual prompts and timing, then export a vertical MP4 with or without captions.

## Language support

Three languages are supported across narration and subtitles. Choose the voice and caption languages independently.

| Language | Narration | Subtitles |
| --- | --- | --- |
| English | Yes | Yes |
| Telugu | Yes | Yes |
| Hindi | Planned | Yes |

For example, pair English narration with Hindi subtitles or Telugu narration with English subtitles. Captions can also be turned off. The editor exports SRT tracks in all three languages.

**Roadmap** — Expand narration and captions to more Indian and international languages. New languages will be added as voice quality, pronunciation, script rendering and timing can be tested.

## What runs locally

The editor, project library, animation renderer and FFmpeg export run on your computer. Online voices and optional writing services need a connection. The experimental Dynamic scenes mode uses Gemini for scene planning and a separate local image model. Its weights and runtime are not included in this repository. Cloud GPU rendering is experimental research, not an included service.

New users can start with [Windows installation](#installation-on-another-windows-pc).

## Run on this PC

Double-click **Start Studio.cmd**. Use the dashboard opened by the launcher. It normally runs at http://127.0.0.1:7865/ and uses another available port if that address is occupied. Keep the server running while editing or rendering. Use the same tab to keep your session connection. The app runs locally and processes one job at a time per server.

Select **New reel**. Enter a specific question, paste your own script, give a direct HTTPS article URL, or select a PDF containing text. Pick a duration, narration language, voice and subtitle language. **Voice sample** plays an example before generation. A preview in the editor uses your actual first lines. Choose **Generate reel** for a complete export or **Draft script** to check the claims and translations first.

### Narrators

- Edge has Shruti and Mohan in Telugu plus nine English voices including Neerja, Neerja Expressive and Prabhat for Indian English.
- Six optional offline Telugu narrators use [Hima Nano ONNX](https://huggingface.co/Prahaladha/hima-tts-nano-te-ONNX). On a fresh machine, run `python install_telugu.py` after installing the requirements. The model card lists its license as “other”. Check the rights before using it commercially. Hima word timing is estimated using word lengths and nearby pauses.
- Choose a delivery profile and adjust speed, pitch and the pause between lines. Preview before exporting. Fixed shot durations constrain timing, so increasing a shot's seconds gives a slower read more space. Edge pitch uses Hz offsets. Hima pitch is shifted locally.
- Run `python voice_demo.py te`, `python voice_demo.py en`, then `python voice_demo.py compare` to recreate the audition files.

### Writer options

For a new topic, Gemini suggests article titles. After the app retrieves excerpts, one combined request checks the evidence and drafts the English, Telugu and Hindi versions together. A cached topic can bypass those calls. The Gold sample always follows a curated storyboard. Select Draft script to proofread a new question before recording. A model can produce awkward or inaccurate text despite the evidence check.

- Local Qwen uses the 4B GGUF model on your computer. It can be slow on a laptop and needs about 2.5 GB for the model file. On first use, the app downloads the model and checks its hash. Exact repeat requests can use the local story cache.
- For optional Gemini writing and Cartesia Sindhu narration, create a private `.env` file next to `main.py`. Use `GOOGLE_API_KEY=` and `CARTESIA_API_KEY=` on separate lines with your own values. Leave unused providers blank. Never commit this file. Confirm that billing and overages are disabled before connecting. Live checks and generation can consume quota. Disconnect clears the session, while keys remain in the local file until removed.
- Gemini receives inputs and article excerpts if you choose it. Do not use sensitive documents. Google may use free-tier content for product improvement. The local writer only sends article requests outside the machine. Both writers use external Edge speech for new voice lines. See [Google pricing](https://ai.google.dev/gemini-api/docs/pricing) and [key setup](https://ai.google.dev/gemini-api/docs/api-key).

### Editing

- Click a project or a featured language button. Click a timeline number to jump to a shot. The small players are silent. Each card has delivery, object, seconds, narration and two editable translations. Text edits apply only to the language you edit.
- Motion commands go before the • symbol, for example "spiral fast close • Two cores approach". Choose an object from the menu. Commands include fast, slow, close and reverse. The portion after the separator is a production note. **Regenerate shot** produces only that animation. **Export reel** rebuilds the final video, reusing compatible clips and speech. **Save draft** creates a revision. Use Save before leaving the editor. When you delete a project it moves into recoverable Trash, so disk space remains allocated.
- **Studio lighting** changes the color treatment. Save your own colors with a preset name. Browser-local lighting presets belong to the current site origin. Set caption position, weight appearance through size, font and highlight separately. The default font is Segoe UI for English and Nirmala UI for Indic scripts.
- Review research notes and post copy before publishing. Copy the title, description and hashtags. Download a captioned MP4, clean MP4 or an MP4 with player-selectable text tracks. SRT is plain text. ASS on disk carries the animated karaoke styling.
- Script input accepts two to 32 lines and works best with a two-second hook and 3–5 seconds per following line. For full control use object|Telugu|English|Hindi on every line. Uploaded text PDFs use the first 12 pages and up to 5,200 characters. No OCR. Web input expects the final public HTTPS URL without redirects. If a site blocks extraction, use Script.

## Installation on another Windows PC

Use Python 3.12 x64, FFmpeg with ffprobe, libass, loudnorm, atempo and x264 on PATH, OpenGL 3.3 drivers, Nirmala UI and Segoe UI. Run the commands below in PowerShell from the repository root. The showcase includes example scripts and subtitle tracks. Rendered videos, local models, private projects and credentials are excluded.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --studio
~~~

The optional offline English fallback uses [Piper Lessac](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/lessac/medium). Keep lessac.onnx and lessac.onnx.json in the project root. For the default Qwen route see [Qwen GGUF](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF). A source-only copy can regenerate the showcase by running python sample_run.py and then python -c "from library import *;cover(ROOT/'showcase')" using the installed environment. Wait for the export to finish before testing.

## Structure

| Path | Purpose |
| --- | --- |
| main.py, library.py | Local server, background worker and project history |
| home.html, studio.css, studio.js | Original dashboard, creation and editing interface |
| catalog.py, sources.py, story.py, gemini.py, model.py | Template and source handling, drafting, translation and model clients |
| animate.py, render.py, studio.frag, cosmos.glsl | Local animated 3D shots, orbital motion and transitions |
| dub.py, voice.py, offline.py, mix.py | Speech, music, impacts, subtitles, encoding |
| pipeline.py, sample_run.py | Job orchestration and gold showcase build |
| showcase/ | New 60-second gold sample with six SRT and ASS pairs |
| projects/ | Local revisions, drafts, run logs and exports |

Voice and subtitles use recorded speech boundaries. Translated word timing is interpolated within each spoken shot. The speakers are synthetic. Claims generated from new sources need review. For manually entered scripts, no independent research is performed. Project requests, imported materials, voice caches and results remain on this PC. This server is for personal loopback use only.

### Test commands

~~~powershell
python -m unittest test_app test_site.StudioTests
python main.py "Gold ela, ekkada thayyaraithundhi?" --duration 60 --voice te --sub hi
~~~

Read REFERENCE.md for the feature comparison and limits. The gold sources are [DOE](https://www.energy.gov/science/doe-explainsneutron-stars), [NASA](https://astrobiology.nasa.gov/education/alp/how-did-our-solar-system-form/) and [USGS](https://pubs.usgs.gov/of/2005/1294/d/of2005-1294d.pdf).

## Story studio v3
Start Studio.cmd opens the local site. Select the water origin (60 s) or cold glass (30 s) example for an editorial script. Fresh requests a new draft. Five candidate questions are ranked by brevity, question form and everyday details. Inspect hooks and evidence before publishing. Gemini drafts may require a second pass. Automated checks cannot verify every fact or translation.
The local renderer animates photographic plates with shaders, including moving rain, refraction and vapor. Molecular views are diagrams. The scene library is finite. Unsupported topics may need a different scene or script. Telugu and English narration are independent of the Telugu, Hindi, English or disabled subtitle setting.
Water story references include https://cdn3.eso.org/public/news/eso2302/ and https://nasa.gov/specials/ocean-worlds/index.html . Condensation reference https://www.usgs.gov/water-science-school/science/condensation-and-water-cycle

## Voice-directed motion

### Timing and rendering

The editor shows the selected camera view and spoken cue in each rendered card. The cue offset is in seconds from the shot's start. New topic renders fit speech to a 25 fps timeline and trim only measured quiet gaps. Manual durations remain editable. Each project stores beats.json and profile.json. Look in usage.json for model-reported token counts after a Gemini job. Translated caption timing is interpolated across the spoken line.

On Windows, an optional locally installed FFmpeg build can enable NVIDIA encoding on older drivers. Run `python -m pip install --target .video-deps --no-deps imageio-ffmpeg==0.6.0` in the project folder. The worker probes the encoder and otherwise uses libx264. Set ASTRA_CPU=1 before launch to force software encoding. Hardware quality settings can produce larger files. No driver changes are required. The .shot-cache folder uses hard links where supported and can retain completed video data after deleting a project. Clear it only when idle. Do not edit linked outputs in place.

To repeat the local render benchmark with the saved sample and speech cache available, run `python benchmark.py trial1` using a new folder name for each run. This measures voice processing, full frame generation, joining, MP4 export and thumbnail generation. It excludes remote script creation. Use `python -m unittest test_beats test_site.StudioTests` for regression checks.
With a connected Gemini free-tier project, choose Topic and Fresh story, then Generate reel. The Gemini topic path sends topic and evidence, then narration text and word offsets to the connected model. Edge receives spoken lines. The reference MP3 stays local. Use a key with billing disabled. Each generation consumes free quota.
The model writes a multilingual script and then designs a scene graph with materials, dimensions, cameras, flow and word-triggered motion. Inspect direction.json and plan.json in the original project. Stage renders the generated data with local OpenGL. Mechanical constraints refine the contact between liquid and sensor on compatible nozzle layouts. This is a stylized cutaway renderer with simple solids, not a diffusion video generator. Generally suited to mechanisms. Arbitrary organic scenes, text and human action are unreliable. Edits reuse the design and retime existing cues. Generate a fresh topic for a new design. Local and sample modes retain older visuals.

See [Voice choices and safeguards](VOICES.md) for ElevenLabs imports, free-plan limits and offline alternatives.
