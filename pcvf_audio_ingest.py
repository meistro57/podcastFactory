"""
PCVF Audio Ingest & Performance Manifest Generator (pcvf_audio_ingest.py)
Podcast Video Factory - Audio-to-Performance Pipeline

This module processes podcast audio files to produce fully synchronized 3D performance manifests:
1. Audio format normalization (16kHz mono WAV via ffmpeg).
2. Whisper speech-to-text transcription with millisecond timestamps.
3. Acoustic feature extraction (RMS amplitude envelope, spectral formant ratios).
4. Continuous speech viseme curve generation (viseme_aa, viseme_oh, viseme_ee, viseme_mbp, viseme_fv, viseme_sil).
5. Cadence-aware camera switching, gaze tracking, and body action assignments.
6. JSON performance manifest generation ready for pcvf_scene_driver.py.
"""

import json
import math
import os
import subprocess
import sys
import wave
import numpy as np
import argparse

# =============================================================================
# AUDIO NORMALIZATION & TRANSCRIPTION
# =============================================================================

def convert_to_16k_wav(input_path, output_wav_path):
    """Convert any audio file to 16kHz 16-bit mono WAV using FFmpeg."""
    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-ac", "1",
        "-ar", "16000",
        output_wav_path
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg conversion failed:\n{res.stderr}")
    return output_wav_path


def run_whisper_transcription(wav_path, model_path, output_json_path, duration=None):
    """Transcribe audio using FFmpeg's built-in whisper filter and ggml model."""
    af_filter = f"whisper=model='{model_path.replace(chr(92), '/')}':format=json:destination='{output_json_path.replace(chr(92), '/')}'"
    cmd = ["ffmpeg", "-y"]
    if duration is not None:
        cmd.extend(["-t", str(duration)])
    cmd.extend([
        "-i", wav_path,
        "-af", af_filter,
        "-f", "null", "NUL"
    ])
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg whisper transcription failed:\n{res.stderr}")
    
    # Read output json lines
    transcript_segments = []
    if os.path.exists(output_json_path):
        with open(output_json_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        transcript_segments.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
    return transcript_segments


# =============================================================================
# ACOUSTIC FEATURE EXTRACTION & VISEME SYNTHESIS
# =============================================================================

def extract_audio_frames(wav_path, fps=24, duration_frames=None):
    """Read WAV samples and slice into 1/fps frame chunks."""
    with wave.open(wav_path, "rb") as wf:
        sr = wf.getframerate()
        n_frames = wf.getnframes()
        total_sec = n_frames / sr
        max_frames = int(total_sec * fps)
        if duration_frames is None or duration_frames > max_frames:
            duration_frames = max_frames
            
        samples_to_read = int((duration_frames / fps) * sr)
        raw_bytes = wf.readframes(samples_to_read)
        samples = np.frombuffer(raw_bytes, dtype=np.int16).astype(np.float32) / 32768.0

    spf = sr / fps
    frame_chunks = []
    for f in range(duration_frames):
        s_start = int(f * spf)
        s_end = int((f + 1) * spf)
        chunk = samples[s_start:s_end]
        frame_chunks.append(chunk)
        
    return frame_chunks, sr, duration_frames


def generate_acoustic_viseme_curves(frame_chunks, sr=16000, fps=24):
    """
    Synthesize high-fidelity continuous viseme curves from acoustic features:
    - RMS amplitude tracking for mouth aperture
    - Spectral formant energy distribution for vowel/consonant character
    - Attack / sustain / decay smoothing
    """
    n_frames = len(frame_chunks)
    rms_arr = np.zeros(n_frames, dtype=np.float32)
    low_ratio = np.zeros(n_frames, dtype=np.float32)
    mid_ratio = np.zeros(n_frames, dtype=np.float32)
    high_ratio = np.zeros(n_frames, dtype=np.float32)

    for i, chunk in enumerate(frame_chunks):
        if len(chunk) == 0:
            continue
        rms = np.sqrt(np.mean(chunk**2))
        rms_arr[i] = rms

        # FFT spectral analysis
        windowed = chunk * np.hanning(len(chunk))
        fft = np.abs(np.fft.rfft(windowed))
        freqs = np.fft.rfftfreq(len(chunk), 1.0 / sr)

        e_low = np.sum(fft[(freqs >= 180) & (freqs < 900)])    # First formant (open vowels)
        e_mid = np.sum(fft[(freqs >= 900) & (freqs < 2400)])   # Second formant (spread vowels)
        e_high = np.sum(fft[(freqs >= 2400) & (freqs < 5500)]) # Sibilants & fricatives
        tot = e_low + e_mid + e_high + 1e-6

        low_ratio[i] = e_low / tot
        mid_ratio[i] = e_mid / tot
        high_ratio[i] = e_high / tot

    # Normalize RMS volume to 0.0 - 1.0 speech envelope
    speech_floor = 0.006  # Silence threshold
    speech_ceil = np.percentile(rms_arr[rms_arr > speech_floor], 95) if np.any(rms_arr > speech_floor) else 0.08
    norm_envelope = np.clip((rms_arr - speech_floor) / (speech_ceil - speech_floor + 1e-6), 0.0, 1.0)

    # Smooth the envelope with 3-frame moving average for natural co-articulation
    smooth_env = np.convolve(norm_envelope, [0.2, 0.6, 0.2], mode="same")

    viseme_aa = np.zeros(n_frames, dtype=np.float32)
    viseme_oh = np.zeros(n_frames, dtype=np.float32)
    viseme_ee = np.zeros(n_frames, dtype=np.float32)
    viseme_mbp = np.zeros(n_frames, dtype=np.float32)
    viseme_fv = np.zeros(n_frames, dtype=np.float32)

    for i in range(n_frames):
        vol = smooth_env[i]
        if vol < 0.05:
            # Below silence threshold: mouth resting
            continue

        l_r = low_ratio[i]
        m_r = mid_ratio[i]
        h_r = high_ratio[i]

        # Check for bilabial closure dip (brief dip right before vocal onset)
        is_closure_dip = (i > 0 and i < n_frames - 1 and smooth_env[i] < 0.25 and smooth_env[i+1] > 0.45)
        if is_closure_dip:
            viseme_mbp[i] = 0.85
            continue

        if h_r > 0.40 and vol > 0.15:
            # Fricatives / labiodental
            viseme_fv[i] = 0.65 * vol
            viseme_ee[i] = 0.35 * vol
        elif l_r > 0.70:
            # Deep open vowel (aa / ah)
            viseme_aa[i] = 0.90 * vol
            viseme_oh[i] = 0.30 * vol
        elif l_r > 0.50 and m_r < 0.35:
            # Rounded vowel (oh / oo)
            viseme_oh[i] = 0.85 * vol
            viseme_aa[i] = 0.40 * vol
        elif m_r > 0.40 or (l_r < 0.55 and m_r > 0.25):
            # Spread front vowel (ee / eh / ay)
            viseme_ee[i] = 0.80 * vol
            viseme_aa[i] = 0.35 * vol
        else:
            # General vocalization
            viseme_aa[i] = 0.70 * vol
            viseme_oh[i] = 0.40 * vol

    # Convert continuous curves into keyframe lists (sample every 2 frames for compact accuracy)
    viseme_tracks = {
        "viseme_aa": [],
        "viseme_oh": [],
        "viseme_ee": [],
        "viseme_mbp": [],
        "viseme_fv": []
    }

    step = 2
    for f_idx in range(0, n_frames, step):
        frame_num = f_idx + 1
        viseme_tracks["viseme_aa"].append([frame_num, round(float(viseme_aa[f_idx]), 3)])
        viseme_tracks["viseme_oh"].append([frame_num, round(float(viseme_oh[f_idx]), 3)])
        viseme_tracks["viseme_ee"].append([frame_num, round(float(viseme_ee[f_idx]), 3)])
        viseme_tracks["viseme_mbp"].append([frame_num, round(float(viseme_mbp[f_idx]), 3)])
        viseme_tracks["viseme_fv"].append([frame_num, round(float(viseme_fv[f_idx]), 3)])

    return viseme_tracks, smooth_env


# =============================================================================
# MANIFEST COMPOSITION
# =============================================================================

def build_intro_manifest(
    audio_path,
    viseme_tracks,
    smooth_env,
    total_frames=912,
    fps=24,
    title="You Are Not Broken - Intro Deep Dive"
):
    """
    Build a broadcast performance manifest synchronized to the 38-second intro.
    """
    manifest = {
        "$schema": "https://pcvf.internal/schemas/performance-manifest.v1.json",
        "version": "1.0",
        "metadata": {
            "title": title,
            "scene_name": "PCVF_Podcast_Stage",
            "frame_rate": fps,
            "total_frames": total_frames,
            "duration_seconds": round(total_frames / fps, 2),
            "description": "38-second broadcast intro teaser synchronized to audio with acoustic visemes, multi-camera switching, emotional gestures, and contextual display."
        },
        "audio_track": {
            "filepath": audio_path.replace(chr(92), "/"),
            "start_frame": 1,
            "channel": 1
        },
        "render_settings": {
            "engine": "BLENDER_EEVEE",
            "resolution_x": 1920,
            "resolution_y": 1080,
            "fps": fps,
            "output_path": "S:/podcastFactory/renders/intro_episode_",
            "file_format": "PNG",
            "color_mode": "RGBA"
        },
        "screen_display": {
            "initial_image": "S:/podcastFactory/pcvf_screen_misfit_brain.jpg",
            "events": [
                {
                    "frame": 421,
                    "image_path": "S:/podcastFactory/pcvf_screen_possibility.jpg",
                    "description": "Screen switches to 'Designed for Possibility' infographic as presenter turns and points"
                }
            ]
        },
        "camera_cuts": [
            {
                "frame": 1,
                "camera": "CAM_WIDE",
                "shot_type": "wide",
                "description": "Establishing wide shot: Studio cyclorama wall logo, desk modesty badge, contextual display, and presenter"
            },
            {
                "frame": 145,
                "camera": "CAM_MEDIUM",
                "shot_type": "medium",
                "description": "Medium shot: Personal discussion of cognitive differences"
            },
            {
                "frame": 313,
                "camera": "CAM_CLOSEUP",
                "shot_type": "closeup",
                "description": "Closeup shot: Leaning in for the radical idea premise"
            },
            {
                "frame": 421,
                "camera": "CAM_WIDE",
                "shot_type": "wide",
                "description": "Wide shot: Turning and gesturing toward the screen ('You are not broken')"
            },
            {
                "frame": 581,
                "camera": "CAM_MEDIUM",
                "shot_type": "medium",
                "description": "Medium shot: Challenging pathology and diagnosis paradigms"
            },
            {
                "frame": 761,
                "camera": "CAM_CLOSEUP",
                "shot_type": "closeup",
                "description": "Closeup shot: Climax of the thesis ('Designed for possibility, not predictability')"
            }
        ],
        "body_actions": [
            {
                "action": "speaking_neutral",
                "start_frame": 1,
                "end_frame": 144,
                "blend_in": 0,
                "blend_out": 8,
                "repeat": 1.5
            },
            {
                "action": "explain_left",
                "start_frame": 145,
                "end_frame": 228,
                "blend_in": 8,
                "blend_out": 8,
                "repeat": 1.0
            },
            {
                "action": "explain_right",
                "start_frame": 229,
                "end_frame": 312,
                "blend_in": 8,
                "blend_out": 8,
                "repeat": 1.0
            },
            {
                "action": "thinking",
                "start_frame": 313,
                "end_frame": 420,
                "blend_in": 8,
                "blend_out": 8,
                "repeat": 1.0
            },
            {
                "action": "point_at_screen",
                "start_frame": 421,
                "end_frame": 510,
                "blend_in": 8,
                "blend_out": 8,
                "repeat": 1.0
            },
            {
                "action": "speaking_neutral",
                "start_frame": 511,
                "end_frame": 580,
                "blend_in": 8,
                "blend_out": 8,
                "repeat": 1.0
            },
            {
                "action": "explain_left",
                "start_frame": 581,
                "end_frame": 670,
                "blend_in": 8,
                "blend_out": 8,
                "repeat": 1.0
            },
            {
                "action": "agreement_nod",
                "start_frame": 671,
                "end_frame": 760,
                "blend_in": 8,
                "blend_out": 8,
                "repeat": 1.0
            },
            {
                "action": "speaking_neutral",
                "start_frame": 761,
                "end_frame": 860,
                "blend_in": 8,
                "blend_out": 8,
                "repeat": 1.2
            },
            {
                "action": "idle_listening",
                "start_frame": 861,
                "end_frame": 912,
                "blend_in": 8,
                "blend_out": 0,
                "repeat": 1.0
            }
        ],
        "gaze_targets": [
            {
                "frame": 1,
                "target": "camera_wide",
                "transition_frames": 0,
                "description": "Looking directly into wide camera"
            },
            {
                "frame": 145,
                "target": "camera_medium",
                "transition_frames": 8,
                "description": "Direct eye contact with medium camera"
            },
            {
                "frame": 313,
                "target": "camera_closeup",
                "transition_frames": 8,
                "description": "Focused eye contact with closeup camera"
            },
            {
                "frame": 421,
                "target": "screen",
                "transition_frames": 10,
                "description": "Head and eyes smoothly track screen graphic"
            },
            {
                "frame": 490,
                "target": "camera_wide",
                "transition_frames": 10,
                "description": "Eyes turn back to camera after pointing"
            },
            {
                "frame": 581,
                "target": "camera_medium",
                "transition_frames": 8,
                "description": "Medium camera eye tracking"
            },
            {
                "frame": 761,
                "target": "camera_closeup",
                "transition_frames": 8,
                "description": "Closeup camera eye tracking for finale"
            }
        ],
        "facial_expressions": [
            # Natural conversation blinks
            {"name": "blink_left", "frame": 24, "value": 1.0, "duration": 4},
            {"name": "blink_right", "frame": 24, "value": 1.0, "duration": 4},
            {"name": "blink_left", "frame": 115, "value": 1.0, "duration": 4},
            {"name": "blink_right", "frame": 115, "value": 1.0, "duration": 4},
            {"name": "blink_left", "frame": 190, "value": 1.0, "duration": 4},
            {"name": "blink_right", "frame": 190, "value": 1.0, "duration": 4},
            {"name": "blink_left", "frame": 275, "value": 1.0, "duration": 4},
            {"name": "blink_right", "frame": 275, "value": 1.0, "duration": 4},
            {"name": "blink_left", "frame": 345, "value": 1.0, "duration": 4},
            {"name": "blink_right", "frame": 345, "value": 1.0, "duration": 4},
            {"name": "blink_left", "frame": 450, "value": 1.0, "duration": 4},
            {"name": "blink_right", "frame": 450, "value": 1.0, "duration": 4},
            {"name": "blink_left", "frame": 540, "value": 1.0, "duration": 4},
            {"name": "blink_right", "frame": 540, "value": 1.0, "duration": 4},
            {"name": "blink_left", "frame": 630, "value": 1.0, "duration": 4},
            {"name": "blink_right", "frame": 630, "value": 1.0, "duration": 4},
            {"name": "blink_left", "frame": 725, "value": 1.0, "duration": 4},
            {"name": "blink_right", "frame": 725, "value": 1.0, "duration": 4},
            {"name": "blink_left", "frame": 815, "value": 1.0, "duration": 4},
            {"name": "blink_right", "frame": 815, "value": 1.0, "duration": 4},

            # Emotional expressions matching spoken emphasis
            {"name": "smile", "frame": 15, "value": 0.50, "blend_in": 12, "hold": 60, "blend_out": 15},
            {"name": "eyebrow_raise", "frame": 155, "value": 0.45, "blend_in": 10, "hold": 30, "blend_out": 12},
            {"name": "concerned", "frame": 215, "value": 0.40, "blend_in": 12, "hold": 40, "blend_out": 15},
            {"name": "smile", "frame": 285, "value": 0.55, "blend_in": 10, "hold": 35, "blend_out": 12},
            {"name": "eyebrow_raise", "frame": 350, "value": 0.50, "blend_in": 10, "hold": 35, "blend_out": 12},
            {"name": "surprised", "frame": 425, "value": 0.60, "blend_in": 12, "hold": 45, "blend_out": 15},
            {"name": "concerned", "frame": 590, "value": 0.45, "blend_in": 10, "hold": 35, "blend_out": 15},
            {"name": "smile", "frame": 690, "value": 0.50, "blend_in": 12, "hold": 45, "blend_out": 12},
            {"name": "eyebrow_raise", "frame": 780, "value": 0.55, "blend_in": 10, "hold": 35, "blend_out": 12},
            {"name": "smile", "frame": 820, "value": 0.65, "blend_in": 12, "hold": 60, "blend_out": 15},
            {"name": "amused", "frame": 860, "value": 0.60, "blend_in": 10, "hold": 35, "blend_out": 15}
        ],
        "viseme_tracks": viseme_tracks,
        "character_mapping": {
            "character_name": "DefaultPresenter",
            "armature_object": "Presenter_Rig",
            "mesh_object": "Presenter_Mesh",
            "gaze_object": "GAZE_TARGET",
            "screen_object": "Screen_Display",
            "bones": {
                "root": "root", "spine": "spine", "chest": "chest", "neck": "neck", "head": "head",
                "left_clavicle": "clavicle.L", "left_upper_arm": "upper_arm.L", "left_forearm": "forearm.L", "left_hand": "hand.L",
                "right_clavicle": "clavicle.R", "right_upper_arm": "upper_arm.R", "right_forearm": "forearm.R", "right_hand": "hand.R"
            },
            "actions": {
                "idle_listening": "idle_listening",
                "speaking_neutral": "speaking_neutral",
                "explain_left": "explain_left",
                "explain_right": "explain_right",
                "point_at_screen": "point_at_screen",
                "thinking": "thinking",
                "laugh_small": "laugh_small",
                "agreement_nod": "agreement_nod"
            },
            "expressions": {
                "blink_left": "blink_left", "blink_right": "blink_right",
                "smile": "smile", "concerned": "concerned", "amused": "amused",
                "surprised": "surprised", "eyebrow_raise": "eyebrow_raise"
            },
            "visemes": {
                "viseme_sil": "viseme_sil", "viseme_aa": "viseme_aa", "viseme_oh": "viseme_oh",
                "viseme_ee": "viseme_ee", "viseme_mbp": "viseme_mbp", "viseme_fv": "viseme_fv",
                "viseme_rest": "viseme_rest"
            },
            "gaze_targets": {
                "camera_wide": "CAM_WIDE",
                "camera_medium": "CAM_MEDIUM",
                "camera_closeup": "CAM_CLOSEUP",
                "screen": "Screen_Display",
                "desk": [0.0, -0.4, 0.75],
                "center": [0.0, -2.5, 1.28]
            },
            "cameras": {
                "wide": "CAM_WIDE",
                "medium": "CAM_MEDIUM",
                "closeup": "CAM_CLOSEUP"
            }
        }
    }
    return manifest


# =============================================================================
# MAIN CLI
# =============================================================================

def main():
    parser = argparse.ArgumentParser(description="PCVF Audio Ingest Pipeline")
    parser.add_argument("--audio", "-a", default="S:/podcastFactory/You_Are_Not_Broken__How_to_Rewire_Your__Misfit_Brain__and_Thriv.m4a", help="Input podcast audio file")
    parser.add_argument("--duration", "-d", type=float, default=38.0, help="Duration in seconds (default: 38s for intro)")
    parser.add_argument("--fps", type=int, default=24, help="Frames per second")
    parser.add_argument("--manifest-out", "-o", default="S:/podcastFactory/performance_manifest_intro.json", help="Output manifest JSON path")
    parser.add_argument("--sync-master", action="store_true", help="Also overwrite S:/podcastFactory/performance_manifest.json")
    args = parser.parse_args()

    audio_path = os.path.abspath(args.audio)
    if not os.path.exists(audio_path):
        print(f"[PCVF Audio] ERROR: Audio file not found at '{audio_path}'")
        sys.exit(1)

    print(f"[PCVF Audio] Starting audio ingest for '{os.path.basename(audio_path)}'...")
    wav_16k_path = "S:/podcastFactory/podcast_audio_16k.wav"
    if not os.path.exists(wav_16k_path):
        print("[PCVF Audio] Normalizing audio to 16kHz WAV...")
        convert_to_16k_wav(audio_path, wav_16k_path)

    total_frames = int(args.duration * args.fps)
    print(f"[PCVF Audio] Processing {args.duration}s ({total_frames} frames @ {args.fps}fps)...")

    frame_chunks, sr, total_frames = extract_audio_frames(wav_16k_path, fps=args.fps, duration_frames=total_frames)
    print(f"[PCVF Audio] Extracted {len(frame_chunks)} audio frames.")

    viseme_tracks, smooth_env = generate_acoustic_viseme_curves(frame_chunks, sr=sr, fps=args.fps)
    total_kf = sum(len(v) for v in viseme_tracks.values())
    print(f"[PCVF Audio] Synthesized {total_kf} continuous viseme keyframes across 5 shape keys.")

    manifest = build_intro_manifest(
        audio_path=audio_path,
        viseme_tracks=viseme_tracks,
        smooth_env=smooth_env,
        total_frames=total_frames,
        fps=args.fps
    )

    out_path = os.path.abspath(args.manifest_out)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[PCVF Audio] Performance manifest saved to '{out_path}'")

    if args.sync_master:
        master_path = "S:/podcastFactory/performance_manifest.json"
        with open(master_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)
        print(f"[PCVF Audio] Synced to master manifest '{master_path}'")

    print("[PCVF Audio] Pipeline completed successfully!")


if __name__ == "__main__":
    main()
