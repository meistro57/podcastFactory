"""
PCVF Scene Driver (pcvf_scene_driver.py)
Podcast Video Factory - Virtual Stage Performance Controller

This module provides programmatic control over the PCVF stage, driving:
1. Camera cuts and markers
2. Reusable NLA body actions
3. Facial expression and speech viseme shape keys
4. Eye and head gaze targets
5. Contextual display screen imagery
6. Render output settings and batch execution (single shot or full sequence)

All character-specific bone names, shape-key names, and action names are abstracted
behind a configurable CharacterMapping layer.
"""

import bpy
import json
import math
import os
import sys
import argparse

# =============================================================================
# CHARACTER MAPPING LAYER
# =============================================================================

DEFAULT_MAPPING = {
    "character_name": "DefaultPresenter",
    "armature_object": "Presenter_Rig",
    "mesh_object": "Presenter_Mesh",
    "gaze_object": "GAZE_TARGET",
    "screen_object": "Screen_Display",
    "screen_material": "M_PCVF_Screen",
    "screen_texture_node": "PCVF_Screen_Texture",
    "bones": {
        "root": "root",
        "spine": "spine",
        "chest": "chest",
        "neck": "neck",
        "head": "head",
        "left_clavicle": "clavicle.L",
        "left_upper_arm": "upper_arm.L",
        "left_forearm": "forearm.L",
        "left_hand": "hand.L",
        "right_clavicle": "clavicle.R",
        "right_upper_arm": "upper_arm.R",
        "right_forearm": "forearm.R",
        "right_hand": "hand.R",
    },
    "actions": {
        "idle_listening": "idle_listening",
        "speaking_neutral": "speaking_neutral",
        "explain_left": "explain_left",
        "explain_right": "explain_right",
        "point_at_screen": "point_at_screen",
        "thinking": "thinking",
        "laugh_small": "laugh_small",
        "agreement_nod": "agreement_nod",
    },
    "expressions": {
        "blink_left": "blink_left",
        "blink_right": "blink_right",
        "smile": "smile",
        "concerned": "concerned",
        "amused": "amused",
        "surprised": "surprised",
        "eyebrow_raise": "eyebrow_raise",
    },
    "visemes": {
        "viseme_sil": "viseme_sil",
        "viseme_aa": "viseme_aa",
        "viseme_oh": "viseme_oh",
        "viseme_ee": "viseme_ee",
        "viseme_mbp": "viseme_mbp",
        "viseme_fv": "viseme_fv",
        "viseme_rest": "viseme_rest",
    },
    "gaze_targets": {
        "camera_wide": "CAM_WIDE",
        "camera_medium": "CAM_MEDIUM",
        "camera_closeup": "CAM_CLOSEUP",
        "screen": "Screen_Display",
        "desk": [0.0, -0.4, 0.75],
        "center": [0.0, -2.5, 1.28],
    },
    "cameras": {
        "wide": "CAM_WIDE",
        "medium": "CAM_MEDIUM",
        "closeup": "CAM_CLOSEUP",
        "CAM_WIDE": "CAM_WIDE",
        "CAM_MEDIUM": "CAM_MEDIUM",
        "CAM_CLOSEUP": "CAM_CLOSEUP",
    },
}


class CharacterMapping:
    """
    Mapping abstraction translating abstract performance manifest tokens
    into character-specific and rig-specific Blender datablock identifiers.
    """

    def __init__(self, mapping_dict=None):
        self.data = dict(DEFAULT_MAPPING)
        if mapping_dict:
            self.update(mapping_dict)

    def update(self, new_data):
        for k, v in new_data.items():
            if isinstance(v, dict) and k in self.data and isinstance(self.data[k], dict):
                self.data[k].update(v)
            else:
                self.data[k] = v

    def get_armature_name(self):
        return self.data.get("armature_object", "Presenter_Rig")

    def get_mesh_name(self):
        return self.data.get("mesh_object", "Presenter_Mesh")

    def get_gaze_object_name(self):
        return self.data.get("gaze_object", "GAZE_TARGET")

    def get_screen_object_name(self):
        return self.data.get("screen_object", "Screen_Display")

    def get_screen_material_name(self):
        return self.data.get("screen_material", "M_PCVF_Screen")

    def get_screen_node_name(self):
        return self.data.get("screen_texture_node", "PCVF_Screen_Texture")

    def map_bone(self, token):
        return self.data.get("bones", {}).get(token, token)

    def map_action(self, token):
        return self.data.get("actions", {}).get(token, token)

    def map_expression(self, token):
        return self.data.get("expressions", {}).get(token, token)

    def map_viseme(self, token):
        return self.data.get("visemes", {}).get(token, token)

    def map_camera(self, token):
        return self.data.get("cameras", {}).get(token, token)

    def resolve_gaze_target(self, token):
        if isinstance(token, (list, tuple)) and len(token) == 3:
            return list(token)
        targets = self.data.get("gaze_targets", {})
        if token in targets:
            val = targets[token]
            if isinstance(val, (list, tuple)):
                return list(val)
            # Reference to object name
            obj = bpy.data.objects.get(val)
            if obj:
                return list(obj.location)
        # Try direct object lookup
        obj = bpy.data.objects.get(token)
        if obj:
            return list(obj.location)
        # Fallback default
        return [0.0, -2.5, 1.28]


# =============================================================================
# SCENE DRIVER CORE ENGINE
# =============================================================================

class PCVFDriver:
    """
    Main driver engine to orchestrate Blender playback, NLA tracks, shape keys,
    cameras, screen content, and rendering from a performance manifest.
    """

    def __init__(self, scene=None, mapping=None):
        self.scene = scene or bpy.context.scene
        self.mapping = CharacterMapping(mapping)
        self.manifest = None

    def load_manifest(self, filepath):
        """Load and parse a JSON performance manifest."""
        abs_path = os.path.abspath(filepath)
        if not os.path.exists(abs_path):
            raise FileNotFoundError(f"Performance manifest not found: {abs_path}")
        with open(abs_path, "r", encoding="utf-8") as f:
            self.manifest = json.load(f)
        
        # Merge any custom mapping bundled in manifest
        custom_mapping = self.manifest.get("character_mapping")
        if custom_mapping:
            self.mapping.update(custom_mapping)
            print(f"[PCVFDriver] Loaded custom character mapping for '{self.mapping.data.get('character_name')}'")

        print(f"[PCVFDriver] Successfully loaded manifest: {abs_path}")
        return self.manifest

    def configure_output(self, render_config=None):
        """Configure Blender render settings from manifest."""
        if not render_config and self.manifest:
            render_config = self.manifest.get("render_settings", {})
        if not render_config:
            return

        engine = render_config.get("engine", "BLENDER_EEVEE")
        if engine in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]:
            self.scene.render.engine = engine

        if "resolution_x" in render_config:
            self.scene.render.resolution_x = int(render_config["resolution_x"])
        if "resolution_y" in render_config:
            self.scene.render.resolution_y = int(render_config["resolution_y"])
        if "fps" in render_config:
            self.scene.render.fps = int(render_config["fps"])
        if "output_path" in render_config:
            self.scene.render.filepath = render_config["output_path"]
        if "file_format" in render_config:
            self.scene.render.image_settings.file_format = render_config["file_format"]
        if "color_mode" in render_config:
            self.scene.render.image_settings.color_mode = render_config["color_mode"]

        print(f"[PCVFDriver] Render configured: {self.scene.render.resolution_x}x{self.scene.render.resolution_y} @ {self.scene.render.fps}fps [{self.scene.render.engine}]")

    def replace_screen_image(self, image_path):
        """Dynamically replace the image on the contextual display screen."""
        abs_path = os.path.abspath(image_path)
        if not os.path.exists(abs_path):
            print(f"[PCVFDriver] WARNING: Screen image not found: {abs_path}")
            return False

        mat_name = self.mapping.get_screen_material_name()
        node_name = self.mapping.get_screen_node_name()

        mat = bpy.data.materials.get(mat_name)
        if not mat or not mat.node_tree:
            print(f"[PCVFDriver] WARNING: Screen material '{mat_name}' not found")
            return False

        tex_node = mat.node_tree.nodes.get(node_name)
        if not tex_node:
            for n in mat.node_tree.nodes:
                if n.type == "TEX_IMAGE":
                    tex_node = n
                    break

        if not tex_node:
            print(f"[PCVFDriver] WARNING: Image Texture node not found in material '{mat_name}'")
            return False

        img = bpy.data.images.load(abs_path, check_existing=True)
        tex_node.image = img
        print(f"[PCVFDriver] Contextual screen texture updated to: {abs_path}")
        return True

    def setup_screen_event_handler(self):
        """Set up dynamic frame-change handler for contextual screen events."""
        if not self.manifest:
            return
        screen_data = self.manifest.get("screen_display", {})
        init_img = screen_data.get("initial_image")
        events = sorted(screen_data.get("events", []), key=lambda x: x.get("frame", 1))

        img_map = {}
        if init_img and os.path.exists(init_img):
            img_map["initial"] = bpy.data.images.load(init_img, check_existing=True)

        for ev in events:
            p = ev.get("image_path")
            if p and os.path.exists(p):
                img_map[int(ev["frame"])] = bpy.data.images.load(p, check_existing=True)

        mat_name = self.mapping.get_screen_material_name()
        node_name = self.mapping.get_screen_node_name()
        mat = bpy.data.materials.get(mat_name)
        if not mat or not mat.node_tree:
            return
        tex_node = mat.node_tree.nodes.get(node_name)
        if not tex_node:
            for n in mat.node_tree.nodes:
                if n.type == "TEX_IMAGE":
                    tex_node = n
                    break
        if not tex_node:
            return

        def on_frame_change(scene):
            cur = scene.frame_current
            target_img = img_map.get("initial")
            for ev in events:
                ev_f = int(ev.get("frame", 1))
                if cur >= ev_f and ev_f in img_map:
                    target_img = img_map[ev_f]
            if target_img and tex_node.image != target_img:
                tex_node.image = target_img

        bpy.app.handlers.frame_change_pre[:] = [
            h for h in bpy.app.handlers.frame_change_pre if getattr(h, "__name__", "") != "pcvf_screen_handler"
        ]
        on_frame_change.__name__ = "pcvf_screen_handler"
        bpy.app.handlers.frame_change_pre.append(on_frame_change)
        on_frame_change(self.scene)
        print(f"[PCVFDriver] Registered dynamic screen handler for {len(events)} screen events")

    def place_camera_cuts(self, camera_cuts=None):
        """Set timeline camera markers for automated multi-camera editing."""
        if camera_cuts is None and self.manifest:
            camera_cuts = self.manifest.get("camera_cuts", [])
        if not camera_cuts:
            return

        self.scene.timeline_markers.clear()
        first_cam = None

        for cut in camera_cuts:
            frame = int(cut.get("frame", 1))
            cam_token = cut.get("camera", "CAM_WIDE")
            cam_name = self.mapping.map_camera(cam_token)
            cam_obj = bpy.data.objects.get(cam_name)

            if not cam_obj:
                print(f"[PCVFDriver] WARNING: Camera object '{cam_name}' not found for cut at frame {frame}")
                continue

            marker_name = f"CUT_{cam_name}_{frame}"
            marker = self.scene.timeline_markers.new(name=marker_name, frame=frame)
            marker.camera = cam_obj

            if first_cam is None or frame == 1:
                first_cam = cam_obj

        if first_cam:
            self.scene.camera = first_cam

        print(f"[PCVFDriver] Placed {len(self.scene.timeline_markers)} camera cut markers on timeline")

    def assign_actions(self, body_actions=None):
        """Assign body actions to timeline ranges using NLA strips on the presenter rig."""
        if body_actions is None and self.manifest:
            body_actions = self.manifest.get("body_actions", [])
        if not body_actions:
            return

        arm_name = self.mapping.get_armature_name()
        arm_obj = bpy.data.objects.get(arm_name)
        if not arm_obj:
            print(f"[PCVFDriver] ERROR: Armature object '{arm_name}' not found")
            return

        if not arm_obj.animation_data:
            arm_obj.animation_data_create()

        track_name = "PCVF_Performance"
        track = arm_obj.animation_data.nla_tracks.get(track_name)
        if track:
            for s in list(track.strips):
                track.strips.remove(s)
        else:
            track = arm_obj.animation_data.nla_tracks.new()
            track.name = track_name

        arm_obj.animation_data.action = None

        for entry in body_actions:
            act_token = entry.get("action")
            act_name = self.mapping.map_action(act_token)
            action = bpy.data.actions.get(act_name)
            if not action:
                print(f"[PCVFDriver] WARNING: Action '{act_name}' not found for strip '{act_token}'")
                continue

            start_f = float(entry.get("start_frame", 1))
            strip_name = f"{act_token}_{int(start_f)}"
            strip = track.strips.new(name=strip_name, start=int(start_f), action=action)

            strip.blend_in = float(entry.get("blend_in", 8))
            strip.blend_out = float(entry.get("blend_out", 8))
            strip.repeat = float(entry.get("repeat", 1.0))
            strip.extrapolation = "HOLD"

            if "end_frame" in entry:
                end_f = float(entry["end_frame"])
                if end_f > start_f:
                    strip.frame_end = end_f

        print(f"[PCVFDriver] Assigned {len(track.strips)} body action strips to track '{track_name}'")

    def setup_audio_strip(self, filepath, start_frame=1, channel=1):
        """Add an audio strip to the Blender Sequencer (VSE)."""
        if not os.path.exists(filepath):
            print(f"[PCVFDriver] WARNING: Audio file not found at '{filepath}'")
            return

        if not self.scene.sequence_editor:
            self.scene.sequence_editor_create()

        # Remove existing strips on same channel or named PCVF_Podcast_Audio
        for s in list(self.scene.sequence_editor.strips):
            if s.name == "PCVF_Podcast_Audio" or s.channel == channel:
                self.scene.sequence_editor.strips.remove(s)

        strip = self.scene.sequence_editor.strips.new_sound(
            name="PCVF_Podcast_Audio",
            filepath=filepath,
            channel=channel,
            frame_start=int(start_frame)
        )
        print(f"[PCVFDriver] Added audio strip '{strip.name}' at frame {start_frame} (duration: {strip.frame_final_duration} frames)")

    def animate_facial(self, expressions=None, visemes=None):
        """Animate facial expressions and speech visemes via shape keys."""
        if expressions is None and self.manifest:
            expressions = self.manifest.get("facial_expressions", [])
        if visemes is None and self.manifest:
            visemes = self.manifest.get("speech_visemes", [])

        mesh_name = self.mapping.get_mesh_name()
        mesh_obj = bpy.data.objects.get(mesh_name)
        if not mesh_obj or not mesh_obj.data.shape_keys:
            print(f"[PCVFDriver] ERROR: Mesh '{mesh_name}' or shape keys not found")
            return

        skeys = mesh_obj.data.shape_keys.key_blocks

        # Reset existing shape key values to 0 (except Basis)
        for sk in skeys:
            if sk.name != "Basis":
                sk.value = 0.0

        # Clear existing shape key animation data cleanly
        if mesh_obj.data.shape_keys.animation_data:
            mesh_obj.data.shape_keys.animation_data_clear()
        mesh_obj.data.shape_keys.animation_data_create()

        def set_sk_key(shape_name, frame, val):
            sk = skeys.get(shape_name)
            if sk:
                sk.value = max(0.0, min(1.0, float(val)))
                sk.keyframe_insert(data_path="value", frame=frame)

        # 1. Apply Facial Expressions
        for expr in expressions:
            token = expr.get("name")
            shape_name = self.mapping.map_expression(token)
            if shape_name not in skeys:
                print(f"[PCVFDriver] WARNING: Shape key '{shape_name}' not found for expression '{token}'")
                continue

            frame = int(expr.get("frame", 1))
            val = float(expr.get("value", 1.0))

            if "keyframes" in expr:
                for kf in expr["keyframes"]:
                    set_sk_key(shape_name, kf["frame"], kf["value"])
            elif "hold" in expr:
                blend_in = int(expr.get("blend_in", 10))
                hold = int(expr.get("hold", 30))
                blend_out = int(expr.get("blend_out", 10))
                set_sk_key(shape_name, frame - blend_in, 0.0)
                set_sk_key(shape_name, frame, val)
                set_sk_key(shape_name, frame + hold, val)
                set_sk_key(shape_name, frame + hold + blend_out, 0.0)
            elif "duration" in expr:
                dur = int(expr.get("duration", 4))
                set_sk_key(shape_name, frame - dur // 2, 0.0)
                set_sk_key(shape_name, frame, val)
                set_sk_key(shape_name, frame + dur // 2, 0.0)
            else:
                set_sk_key(shape_name, frame, val)

        # 2. Apply Speech Visemes
        for vis in visemes:
            token = vis.get("viseme")
            shape_name = self.mapping.map_viseme(token)
            if shape_name not in skeys:
                print(f"[PCVFDriver] WARNING: Shape key '{shape_name}' not found for viseme '{token}'")
                continue

            if "keyframes" in vis:
                for kf in vis["keyframes"]:
                    set_sk_key(shape_name, kf["frame"], kf["value"])
            elif "duration" in vis:
                frame = int(vis.get("frame", 1))
                val = float(vis.get("value", 0.8))
                dur = int(vis.get("duration", 6))
                half = max(1, dur // 2)

                set_sk_key(shape_name, frame - half, 0.0)
                set_sk_key(shape_name, frame, val)
                set_sk_key(shape_name, frame + half, 0.0)
            else:
                frame = int(vis.get("frame", 1))
                val = float(vis.get("value", 0.8))
                set_sk_key(shape_name, frame, val)

        # 3. Apply continuous Viseme Tracks if present in manifest
        viseme_tracks = self.manifest.get("viseme_tracks", {}) if self.manifest else {}
        total_track_kf = 0
        for token, kf_list in viseme_tracks.items():
            shape_name = self.mapping.map_viseme(token)
            if shape_name not in skeys:
                continue
            for kf in kf_list:
                if isinstance(kf, (list, tuple)) and len(kf) >= 2:
                    set_sk_key(shape_name, int(kf[0]), float(kf[1]))
                    total_track_kf += 1

        print(f"[PCVFDriver] Facial animation applied: {len(expressions)} expressions, {len(visemes)} visemes, {total_track_kf} track keyframes")

    def change_gaze(self, gaze_targets=None):
        """Animate the master gaze target empty with smooth transitions."""
        if gaze_targets is None and self.manifest:
            gaze_targets = self.manifest.get("gaze_targets", [])
        if not gaze_targets:
            return

        gaze_obj_name = self.mapping.get_gaze_object_name()
        gaze_obj = bpy.data.objects.get(gaze_obj_name)
        if not gaze_obj:
            print(f"[PCVFDriver] ERROR: Gaze object '{gaze_obj_name}' not found")
            return

        # Clear existing animation cleanly in Blender 5.0
        gaze_obj.animation_data_clear()
        gaze_obj.animation_data_create()

        for gt in gaze_targets:
            frame = int(gt.get("frame", 1))
            target_token = gt.get("target")
            coords = self.mapping.resolve_gaze_target(target_token)
            trans = int(gt.get("transition_frames", 10))

            if trans > 0 and frame > 1:
                gaze_obj.keyframe_insert(data_path="location", frame=frame - trans)

            gaze_obj.location = coords
            gaze_obj.keyframe_insert(data_path="location", frame=frame)

        print(f"[PCVFDriver] Gaze target animation applied: {len(gaze_targets)} gaze keyframes")

    def apply_manifest(self, filepath=None):
        """Apply all sections of the performance manifest to the Blender scene."""
        if filepath:
            self.load_manifest(filepath)
        if not self.manifest:
            raise ValueError("No manifest loaded")

        meta = self.manifest.get("metadata", {})
        total_frames = int(meta.get("total_frames", 480))
        self.scene.frame_start = 1
        self.scene.frame_end = total_frames

        self.configure_output()

        screen_data = self.manifest.get("screen_display", {})
        init_img = screen_data.get("initial_image")
        if init_img:
            self.replace_screen_image(init_img)
        self.setup_screen_event_handler()

        # Ingest Audio Track into Blender VSE if specified
        audio_data = self.manifest.get("audio_track") or meta.get("audio_track")
        if audio_data and isinstance(audio_data, dict):
            audio_path = audio_data.get("filepath")
            if audio_path:
                self.setup_audio_strip(audio_path, audio_data.get("start_frame", 1), audio_data.get("channel", 1))

        self.place_camera_cuts()
        self.assign_actions()
        self.animate_facial()
        self.change_gaze()

        print(f"[PCVFDriver] Completed applying performance manifest '{meta.get('title', 'PCVF Performance')}'")

    def validate_scene(self):
        """Validate that all referenced objects, actions, cameras, and shape keys exist."""
        issues = []
        arm_name = self.mapping.get_armature_name()
        mesh_name = self.mapping.get_mesh_name()
        gaze_name = self.mapping.get_gaze_object_name()
        screen_name = self.mapping.get_screen_object_name()

        for obj_name, label in [(arm_name, "Armature"), (mesh_name, "Mesh"), (gaze_name, "Gaze Target"), (screen_name, "Screen Display")]:
            if not bpy.data.objects.get(obj_name):
                issues.append(f"Missing {label} object: '{obj_name}'")

        for cam_alias, cam_name in self.mapping.data.get("cameras", {}).items():
            if not bpy.data.objects.get(cam_name):
                issues.append(f"Missing Camera: '{cam_name}' (alias: '{cam_alias}')")

        for act_alias, act_name in self.mapping.data.get("actions", {}).items():
            if not bpy.data.actions.get(act_name):
                issues.append(f"Missing Action: '{act_name}' (alias: '{act_alias}')")

        mesh_obj = bpy.data.objects.get(mesh_name)
        if mesh_obj and mesh_obj.data.shape_keys:
            skeys = mesh_obj.data.shape_keys.key_blocks
            for expr_alias, sk_name in self.mapping.data.get("expressions", {}).items():
                if sk_name not in skeys:
                    issues.append(f"Missing Expression Shape Key: '{sk_name}' (alias: '{expr_alias}')")
            for vis_alias, sk_name in self.mapping.data.get("visemes", {}).items():
                if sk_name not in skeys:
                    issues.append(f"Missing Viseme Shape Key: '{sk_name}' (alias: '{vis_alias}')")
        else:
            issues.append(f"Mesh '{mesh_name}' has no shape keys")

        is_valid = len(issues) == 0
        return is_valid, issues

    def render_shot(self, camera_token, start_frame, end_frame, output_filepath=None, still=False):
        """Render a specific shot segment from a single camera."""
        cam_name = self.mapping.map_camera(camera_token)
        cam_obj = bpy.data.objects.get(cam_name)
        if not cam_obj:
            raise ValueError(f"Camera '{cam_name}' not found")

        orig_cam = self.scene.camera
        orig_start = self.scene.frame_start
        orig_end = self.scene.frame_end
        orig_path = self.scene.render.filepath

        try:
            self.scene.camera = cam_obj
            self.scene.frame_start = int(start_frame)
            self.scene.frame_end = int(end_frame)
            if output_filepath:
                self.scene.render.filepath = output_filepath

            if still:
                self.scene.frame_set(int(start_frame))
                bpy.ops.render.render(write_still=True)
                print(f"[PCVFDriver] Shot still rendered: Frame {start_frame} with '{cam_name}' -> {self.scene.render.filepath}")
            else:
                bpy.ops.render.render(animation=True)
                print(f"[PCVFDriver] Shot sequence rendered: Frames {start_frame}-{end_frame} with '{cam_name}'")
        finally:
            self.scene.camera = orig_cam
            self.scene.frame_start = orig_start
            self.scene.frame_end = orig_end
            self.scene.render.filepath = orig_path

    def render_full(self, output_filepath=None):
        """Render the full sequence with automatic marker camera cuts."""
        if output_filepath:
            self.scene.render.filepath = output_filepath
        print(f"[PCVFDriver] Starting full sequence render: Frames {self.scene.frame_start}-{self.scene.frame_end} to {self.scene.render.filepath}")
        bpy.ops.render.render(animation=True)
        print("[PCVFDriver] Full sequence render finished")


# =============================================================================
# CLI EXECUTION ENTRY POINT
# =============================================================================

def parse_args():
    argv = sys.argv
    if "--" in argv:
        args_after_dash = argv[argv.index("--") + 1:]
    else:
        args_after_dash = []

    parser = argparse.ArgumentParser(description="PCVF Scene Driver")
    parser.add_argument("--manifest", "-m", default="S:/podcastFactory/performance_manifest.json", help="Path to JSON performance manifest")
    parser.add_argument("--render", choices=["none", "full", "shot", "frame"], default="none", help="Render mode")
    parser.add_argument("--camera", default="CAM_WIDE", help="Camera for shot render")
    parser.add_argument("--start", type=int, default=1, help="Start frame for shot render")
    parser.add_argument("--end", type=int, default=120, help="End frame for shot render")
    parser.add_argument("--frame", type=int, default=1, help="Frame number for still render")
    parser.add_argument("--output", "-o", default=None, help="Output filepath")
    parser.add_argument("--validate", action="store_true", help="Run validation on scene")
    parser.add_argument("--screen-image", default=None, help="Replace screen image texture")
    parser.add_argument("--apply-only", action="store_true", help="Apply manifest and save blend file without rendering")
    return parser.parse_args(args_after_dash)


def main():
    args = parse_args()
    driver = PCVFDriver()

    if args.validate:
        is_valid, issues = driver.validate_scene()
        if is_valid:
            print("[PCVF] Scene validation PASSED: All objects, actions, cameras, and shape keys verified.")
        else:
            print(f"[PCVF] Scene validation FAILED ({len(issues)} issues):")
            for iss in issues:
                print(f"  - {iss}")
        return

    if args.screen_image:
        driver.replace_screen_image(args.screen_image)

    if os.path.exists(args.manifest):
        driver.apply_manifest(args.manifest)
    else:
        print(f"[PCVF] Manifest not found at '{args.manifest}', continuing with active scene state.")

    if args.apply_only:
        bpy.ops.wm.save_mainfile()
        print("[PCVF] Manifest applied and blend file saved.")
        return

    if args.render == "frame":
        driver.render_shot(args.camera, args.frame, args.frame, output_filepath=args.output, still=True)
    elif args.render == "shot":
        driver.render_shot(args.camera, args.start, args.end, output_filepath=args.output, still=False)
    elif args.render == "full":
        driver.render_full(output_filepath=args.output)


if __name__ == "__main__":
    main()
