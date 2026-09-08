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

---

## Visual Showcase & Model Snapshots

The virtual stage in Blender 5.0 features a broadcast television newsroom environment, an expressive presenter rig, dynamic contextual displays, and automated multi-camera director cutting.

### 1. Studio Set Overview (`CAM_WIDE`)
![Studio Wide Shot](images/01_wide_establishing.png)
*Establishing wide shot showcasing the executive desk with cyan LED accent, forward-facing illuminated wall emblem (`Studio_Wall_Logo`), 1:1 desk modesty badge (`Desk_Logo_Badge`), 16:9 contextual screen displaying episode motion graphics, and the presenter seated naturally.*

### 2. Dialogue Monologue Delivery (`CAM_MEDIUM`)
![Dialogue Medium Shot](images/02_medium_gesture.png)
*Mid-shot (52mm lens) capturing natural conversational body gestures (`explain_left`), head tilt, medium camera eye tracking, and synchronized acoustic speech visemes.*

### 3. Radical Premise Delivery (`CAM_CLOSEUP`)
![Close-Up Portrait](images/03_closeup_radical_idea.png)
*Close-up portrait (85mm lens) emphasizing subtle facial expressions (`eyebrow_raise`), high-contrast lip contouring (`M_PCVF_Lips`), and realistic 3D oral cavity depth (`M_PCVF_MouthDark`) during speech articulation.*

### 4. Contextual Screen Pointing Gesture (`CAM_WIDE`)
![Point at Screen Gesture](images/04_wide_point_screen.png)
*Dynamic presenter animation (`point_at_screen`) with coordinated head and eye gaze tracking toward the contextual display as the screen automatically switches to the 'Designed for Possibility' infographic.*

### 5. Climax & Thesis Conclusion (`CAM_CLOSEUP`)
![Thesis Conclusion Smile](images/05_closeup_conclusion.png)
*Engaging close-up capturing a confident facial smile expression and speech articulation during the episode thesis delivery.*

### 6. Articulated Broadcast Microphone Boom Arm
![Microphone Boom Arm Detail](images/06_boom_arm_detail.png)
*Mechanical boom arm assembly featuring desk clamp, swivel turret, base knuckle pivot, lower arm, elbow hinge joint, upper arm, wrist knuckle, drop stem, shockmount cradle ring, and dual-tone studio microphone capsule.*

---

## Production Pipeline Architecture

```mermaid
flowchart TD
    A["Raw Podcast Audio (.m4a/.wav)"] --> B["pcvf_audio_ingest.py"]
    B --> C["Local Whisper Transcription & Timestamps"]
    B --> D["Acoustic FFT & RMS Viseme Engine"]
    C & D --> E["performance_manifest.json"]
    E --> F["pcvf_scene_driver.py"]
    F --> G["PCVF_Rig_Test.blend"]
    G --> H["EEVEE Frame Render Sequence"]
    H & A --> I["FFmpeg Multiplexing"]
    I --> J["PCVF_Episode_Intro_38s.mp4"]
```

### PCVF 2.0: Virtual Production Subsystems

1. **Reusable Stage & Rigging (`PCVF_Rig_Test.blend`)**:
   - Modular hierarchy grouped under `PCVF_STAGE` (`PCVF_Environment`, `PCVF_Set`, `PCVF_Screen`, `PCVF_Lighting`, `PCVF_Cameras`, `PCVF_Character`, `PCVF_Controllers`).
   - 3 production cameras: `CAM_WIDE` (30mm), `CAM_MEDIUM` (52mm), and `CAM_CLOSEUP` (85mm).
   - Seated presenter mesh (`Presenter_Mesh`) and rig (`Presenter_Rig`) with 8 NLA body actions (`idle_listening`, `speaking_neutral`, `explain_left`, `explain_right`, `point_at_screen`, `thinking`, `laugh_small`, `agreement_nod`).
   - High-contrast lip contour (`M_PCVF_Lips`) and darkened internal oral cavity pocket (`M_PCVF_MouthDark`) with inward depth deformation during speech phonemes (`viseme_aa`, `viseme_oh`, `viseme_ee`, `viseme_mbp`, `viseme_fv`, `viseme_sil`, `viseme_rest`).
   - Master empty `GAZE_TARGET` driving head and eye tracking constraints.

2. **Audio-to-Viseme Ingest Engine (`pcvf_audio_ingest.py`)**:
   - Automatically normalizes input audio to 16kHz 16-bit mono PCM via FFmpeg.
   - Integrates local Whisper model (`ggml-tiny.en.bin`) via FFmpeg's built-in whisper filter for millisecond-accurate timestamped transcription with zero cloud dependencies.
   - Computes frame-by-frame RMS volume tracking for mouth aperture scaling.
   - Extracts spectral formant ratios (low vowel resonance: 180–900 Hz, spread formant: 900–2400 Hz, sibilance: 2400–5500 Hz).
   - Detects bilabial closure dips for 'M', 'B', 'P' consonants (`viseme_mbp`).
   - Smooths co-articulation using a 3-frame convolution window.
   - Automatically maps speech cadence to camera cut markers, emotional reactions, natural blinking, and screen graphic switches.

3. **Scene Driver & Automation Controller (`pcvf_scene_driver.py`)**:
   - **Character Mapping Layer (`CharacterMapping`)**: Decouples manifest tokens from rig-specific bone, shape-key, action, and camera datablocks.
   - **VSE Audio Integration**: Automatically imports the podcast audio file into Blender's Video Sequencer (VSE) at Frame 1 for real-time viewport playback and synchronized rendering.
   - **Dynamic Screen Event Handler**: Evaluates timeline frame updates to swap display screen textures on cue.
   - **Multi-Camera Batch Rendering**: Renders full sequences using timeline camera markers or isolated single shots.

---

## Architectural Principles

- **Manifest-driven:** Analysis produces explicit production instructions (`performance_manifest.json`) rather than hiding decisions inside one large script.
- **Resumable & Shot-based:** Every expensive stage records inputs/outputs, and single shots can be re-rendered without regenerating the whole sequence.
- **Character-independent:** Episode manifests use semantic actions while character mappings translate them into rig-specific controls.
- **Automation-first:** Routine episode builds run deterministically via Blender command line without requiring a graphical session.
- **Replaceable components:** Transcription, language models, image generators, renderers, and encoders remain modular behind stable stage contracts.

---

## Deliverables & Asset Inventory

| File / Directory | Purpose |
| :--- | :--- |
| [`PCVF_Rig_Test.blend`](PCVF_Rig_Test.blend) | Complete production Blender 5.0 stage file |
| [`pcvf_audio_ingest.py`](pcvf_audio_ingest.py) | Audio-to-viseme ingest tool and manifest builder |
| [`pcvf_scene_driver.py`](pcvf_scene_driver.py) | Scene automation controller, validation tool, and render executor |
| [`performance_manifest.json`](performance_manifest.json) | Active performance manifest synced to episode audio |
| [`performance_manifest_intro.json`](performance_manifest_intro.json) | Documented 38-second intro manifest (912 frames @ 24fps) |
| [`render_intro_animation.py`](render_intro_animation.py) | Headless batch rendering execution script |
| [`build_stage.py`](build_stage.py) | Procedural builder reconstructing stage geometry, rigs, and materials |
| [`logo.png`](logo.png) | 1254x1254 transparent brand logo emblem |
| [`pcvf_screen_misfit_brain.jpg`](pcvf_screen_misfit_brain.jpg) | 1920x1080 16:9 episode title broadcast screen graphic |
| [`pcvf_screen_possibility.jpg`](pcvf_screen_possibility.jpg) | 1920x1080 16:9 'Designed for Possibility' infographic display |
| [`images/`](images/) | Curated visual snapshot gallery embedded in documentation |
| [`You_Are_Not_Broken...m4a`](You_Are_Not_Broken__How_to_Rewire_Your__Misfit_Brain__and_Thriv.m4a) | Full 17-minute source podcast episode audio file |

---

## Quick Start & CLI Workflow Guide

### 1. Ingest Podcast Audio & Generate Manifest
Process any raw audio file (e.g. 38-second intro teaser):
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.0\5.0\python\bin\python.exe" "S:\podcastFactory\pcvf_audio_ingest.py" --audio "S:\podcastFactory\You_Are_Not_Broken__How_to_Rewire_Your__Misfit_Brain__and_Thriv.m4a" --duration 38.0 --sync-master
```

### 2. Validate Scene Hierarchy
Verify that all cameras, rigs, shape keys, and actions exist:
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" -b "S:\podcastFactory\PCVF_Rig_Test.blend" --python "S:\podcastFactory\pcvf_scene_driver.py" -- --validate
```

### 3. Apply Performance Manifest (Update Scene)
Apply audio track, camera cuts, body actions, expressions, and visemes without rendering:
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" -b "S:\podcastFactory\PCVF_Rig_Test.blend" --python "S:\podcastFactory\pcvf_scene_driver.py" -- --manifest "S:\podcastFactory\performance_manifest_intro.json" --apply-only
```

### 4. Render a Single Shot
Render a specific timeline range from an individual camera angle:
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" -b "S:\podcastFactory\PCVF_Rig_Test.blend" --python "S:\podcastFactory\pcvf_scene_driver.py" -- --manifest "S:\podcastFactory\performance_manifest_intro.json" --render shot --camera CAM_MEDIUM --start 145 --end 312 --output "S:\podcastFactory\renders\shot_medium_"
```

### 5. Render Full Sequence with Multi-Camera Cuts & Audio
Execute full sequence animation rendering and multiplex synchronous audio:
```powershell
# 1. Render image sequence in Blender
& "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" -b "S:\podcastFactory\PCVF_Rig_Test.blend" --python "S:\podcastFactory\render_intro_animation.py"

# 2. Multiplex frames with source podcast audio via FFmpeg
ffmpeg -y -framerate 24 -i "S:\podcastFactory\renders\intro_frames_%04d.png" -ss 0 -t 38.0 -i "S:\podcastFactory\You_Are_Not_Broken__How_to_Rewire_Your__Misfit_Brain__and_Thriv.m4a" -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest "S:\podcastFactory\renders\PCVF_Episode_Intro_38s.mp4"
```

---

## Roadmap

- [x] **Phase 1 — Animated Presenter Prototype**: Complete manifest-driven Blender stage, 3 cameras, 8 actions, shape keys, and materials.
- [x] **Phase 2 — Audio-Driven Performance**: Automated audio ingestion, local Whisper transcription, acoustic visemes, and multiplexed video output.
- [ ] **Phase 3 — Automated Direction**: Automated B-roll requests, LLM-generated emotional cues, and speech pacing analysis.
- [ ] **Phase 4 — Multi-Character Productions**: Speaker diarization, co-host rigs, and interactive conversational turns.
- [ ] **Phase 5 — Production Hardening**: Render queue distribution, resumable job caches, and cloud rendering sidecars.

---

## License

This project is licensed under the terms contained in [LICENSE](LICENSE).
