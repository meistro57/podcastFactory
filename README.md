<p align="center">
  <img src="assets/podcast-factory-logo.png" alt="Podcast Factory logo" width="360">
</p>

<h1 align="center">Podcast Factory</h1>

<p align="center">
  <strong>Turn long-form audio into directed, animated video productions.</strong>
</p>

<p align="center">
  Transcript-aware visuals · generated media · rigged presenters · automated editing
</p>

---

## What is Podcast Factory?

Podcast Factory (PCVF) is an experimental production pipeline for transforming podcasts, interviews, narration, and other long-form audio into finished video.

The project began as an automated illustrated-video pipeline: transcribe the source, divide it into meaningful timed segments, generate matching visuals and subtitles, and assemble everything into a final video. Its next evolution adds a Blender-based virtual-production layer with persistent rigged presenters, facial performance, gestures, gaze, contextual screens, lighting, and automatic camera direction.

The goal is not merely to put a waveform over an audio file. It is to build a small, programmable studio that can interpret an episode and stage it.

> **Project status:** early development and architecture. There is not yet a packaged public release. Follow the [issues](https://github.com/meistro57/podcastFactory/issues) for active implementation work.

## Production pipeline

```mermaid
flowchart TD
    A["Audio or media"] --> B["Transcription and timing"]
    B --> C["Segment and performance analysis"]
    C --> D["Production manifest"]
    D --> E["ComfyUI visual assets"]
    D --> F["Blender performance and cameras"]
    E --> G["Render and composite"]
    F --> G
    G --> H["Subtitles and FFmpeg master"]
```

### Original visual pipeline

1. **Ingest** audio or source media.
2. **Transcribe** speech with timestamped output.
3. **Segment** the transcript into meaningful visual beats.
4. **Direct** each beat into prompts and production instructions.
5. **Generate** supporting imagery through ComfyUI/SDXL.
6. **Create subtitles** in ASS format.
7. **Assemble and encode** the final video with FFmpeg.
8. **Record stage results** so completed work can be resumed instead of regenerated.

### PCVF 2.0: virtual production

The Blender expansion introduces:

- persistent, reusable rigged presenters
- phoneme/viseme-driven lip sync
- layered facial expressions and natural blinking
- reusable body gestures through NLA actions
- eye and head gaze targets
- automatic wide, medium, close-up, and reaction shots
- contextual-screen graphics tied to transcript beats
- reusable sets, cameras, lighting, and character mappings
- shot-level rendering and recovery
- command-line Blender execution for repeatable batch production

ComfyUI remains the visual asset department. Blender becomes the stage. Podcast Factory becomes the director and production manager.

## Architectural principles

- **Manifest-driven:** analysis produces explicit production instructions rather than hiding decisions inside one large script.
- **Resumable:** every expensive stage records its inputs, outputs, status, and failure details.
- **Shot-based:** a failed or changed shot can be rebuilt without rerendering the whole episode.
- **Character-independent:** episode manifests use semantic actions while character mappings translate them into rig-specific controls.
- **Agent-assisted, automation-first:** tools such as AGY may help construct and repair the Blender machinery, but routine episode builds must run deterministically without a conversational session.
- **Replaceable components:** transcription, language models, image generators, renderers, and encoders should be swappable behind stable stage contracts.

## Current milestone

Development begins with a focused 60-second proof of concept:

- one rigged presenter
- one reusable studio set
- lip sync, expressions, gestures, and gaze
- three automatically selected cameras
- a contextual display screen
- a JSON performance manifest
- a reusable Blender Python scene driver
- full-sequence and individual-shot rendering

See [Issue #1: PCVF 2.0 — Build reusable Blender character performance pipeline](https://github.com/meistro57/podcastFactory/issues/1).

## Planned project shape

The exact structure will evolve as implementation lands, but the intended separation is:

```text
podcastFactory/
├── pcvf/                 # Core orchestration and stage contracts
├── transcription/        # Audio transcription and timing
├── direction/            # Segmentation, emotion and shot planning
├── comfyui/              # Generated visual asset integration
├── blender/              # Scene driver, rig mappings and templates
├── subtitles/            # Caption generation and styling
├── render/               # Shot rendering and compositing
├── schemas/              # Versioned production manifests
├── examples/             # Small reproducible demo projects
├── tests/                # Pipeline and schema tests
└── docs/                 # Architecture and production guides
```

## Roadmap

### Phase 1 — Animated presenter prototype

Build the manifest-driven Blender stage described in Issue #1 and render a short repeatable demonstration.

### Phase 2 — Audio-driven performance

Connect transcript timing and phoneme analysis to visemes, facial emphasis, gestures, gaze, and reaction behaviour.

### Phase 3 — Automated direction

Generate motivated camera cuts, screen inserts, visual beats, B-roll requests, and reusable scene plans from the transcript.

### Phase 4 — Multi-character productions

Add speaker diarization, co-host interaction, listening behaviour, interruption handling, and character-specific performance styles.

### Phase 5 — Production hardening

Add caching, resumability, validation, render queues, failure recovery, reproducible builds, and project-level configuration.

## Expected toolchain

The implementation is expected to use:

- Python
- Blender and Blender Python
- Whisper-compatible transcription
- ComfyUI with SD/SDXL-compatible workflows
- FFmpeg
- ASS subtitles
- optional AI direction and analysis providers

Exact versions and installation instructions will be documented once the first runnable implementation lands.

## Contributing

Podcast Factory is currently taking shape in public. The most useful contributions at this stage are architecture feedback, small reproducible prototypes, Blender automation experiments, rig-mapping ideas, and focused work against an existing issue.

Please open an issue before beginning a large change so the production contracts can remain coherent.

## Licence

This project is licensed under the terms contained in [LICENSE](LICENSE).
