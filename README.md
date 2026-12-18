# Frame Studio AI

Local-first software tutorial video studio for Windows, Linux and macOS. The browser UI is served on localhost; it is **not yet an Electron installer**.

## Quick start (Windows)

1. Install Python 3.12, FFmpeg/ffprobe, Node.js 22.19+ and Git. Make sure commands are on PATH.
2. Run `start.cmd`. Open http://127.0.0.1:8765 if the browser starts before the server.
3. Import a video. Select Analysis → disable transcription if Whisper is not installed → Analyze.
4. Review clips, timing, title, zoom, engine and narration. Save, then render.

To install optional AI dependencies:
```powershell
.venv\Scripts\python.exe -m pip install -r requirements-ai.txt
```
Faster Whisper downloads its chosen model the first time. CPU int8 is the default. To rewrite narration, install Ollama and pull the model selected in the interface. Review generated text before use.

For Google TTS, configure Google Cloud Text-to-Speech and Application Default Credentials (or set GOOGLE_APPLICATION_CREDENTIALS to a credential file **outside this repository**). Select an available voice. Charges may apply. The app sends the selected clip text to Google only on explicit export with Google voice selected. Narration is speed-adjusted to fit the clip; proofread long or fast segments.

Optional render engines:
```powershell
cd renderers/remotion
npm install
cd ../hyperframes
npm install
cd ../..
```
Enter a title on a scene and select Remotion or HyperFrames to generate a two-second title card before that scene. Hybrid analysis assigns alternating engines; it does not automatically decide the best renderer semantically. Untitled scenes use the FFmpeg footage pipeline. No silent substitution occurs if a requested title renderer is unavailable. The Node adapters and cloud/local AI integrations have not been exercised in the delivery environment; validate them on your machine before relying on them.

## Linux/macOS
Run `./start.sh`. Optional dependencies are installed using `.venv/bin/python -m pip install -r requirements-ai.txt`.

## Actual implementation
- Local upload, metadata validation, project storage and reopening.
- Audio extraction, pause detection and FFmpeg clip planning.
- Manual non-destructive trim, reorder, split, zoom, text/title and individual engine selection.
- Optional Faster Whisper transcription with timestamps; optional Ollama rewriting.
- Optional Google TTS clip replacement and duration fitting.
- FFmpeg rendering, audio normalization, selectable subtitle track, final decoding check, preview, SRT and JSON download.
- Optional Remotion/HyperFrames title card adapters; hybrid per-scene dispatch.
- Single background worker and live job progress. API returns actual errors.
- RTL/LTR shell, with some mixed Arabic/English technical labels.

## Scope and limitations
This is a functional local foundation, **not the complete production-grade specification**. Automatic semantic button recognition, cursor recording, AI-directed B-roll, automatic PII blurring, advanced track/keyframe editing, brand presets, storyboard thumbnails, browser/code/OpenSpec inspection, automatic highlight overlays, fully independent Remotion/HyperFrames footage renderers, Piper, cloud LLM providers, multi-format batch output, cost estimates and Electron packaging are not implemented. Do not infer these from the design discussion. See docs/ROADMAP.md.

No claim of offline operation until optional models/packages are downloaded. Runtime/voice and third-party licenses may differ; review them before commercial distribution.

## Tests
```bash
python -m unittest discover -s tests -v
```
Requires FFmpeg and ffprobe. Start the local API:
```bash
python -m uvicorn studio.app:app --host 127.0.0.1 --port 8765
```
Project data lives in ignored `projects/`, override with FRAME_STUDIO_DATA. The single-user API must not be exposed to the Internet; it has no user authentication.
