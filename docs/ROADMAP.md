# Full studio acceptance roadmap

| Feature | State | Acceptance |
|---|---|---|
| File ingest, projects, source preview | Implemented | Upload valid MP4, reopen project |
| FFmpeg trim/reorder/zoom/audio render | Implemented | Render valid MP4 with audio and correct order |
| Real pause removal | Implemented | Known silent intervals skipped |
| Transcript with word timestamps | Adapter, unverified | Local Whisper actual Arabic recording |
| Ollama narration rewrite | Adapter, unverified | Running model returns reviewed text |
| Google TTS narration | Adapter, unverified | Real cloud request, sync and billing review |
| Remotion/HyperFrames hybrid title cards | Adapter, unverified | Both engines render independently, mixed output |
| Timeline scene editor | Implemented basic | Trim, reorder, split, persist |
| Semantic video recognition and automatic callouts | Pending | Match UI element to narration; review confidence |
| Playwright event capture and screen recording | Pending | Source timestamps match click/page events |
| Code/BRD/OpenSpec ingestion | Pending | Evidence-linked descriptions, no invented functions |
| Full multitrack, keyframes and transitions | Pending | Editable tracks, undo/redo, preview parity |
| Brand kit and motion template library | Pending | Repeatable assets across projects |
| Privacy redaction | Pending | Manual review and verification of all sensitive regions |
| Local Piper TTS, Gemini/OpenAI/Claude adapters | Pending | Explicit opt-in and actual integration tests |
| Multi-output, PDF/HTML guide | Pending | Export each profile and validate |
| Advanced QA inspector | Pending | Sync, layout, silence, privacy, screenshots |
| Desktop installer | Pending | Windows install/uninstall and clean launch |

Prioritize testing both native engines and the Arabic voice pipeline before adding automation on top. No blocked or untested feature should be reported as complete.
