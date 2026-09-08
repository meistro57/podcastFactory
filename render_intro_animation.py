"""
Script to execute full sequence rendering for the PCVF 38-second intro.
"""
import bpy
import os
import sys

sys.path.append(r"S:\podcastFactory")
from pcvf_scene_driver import PCVFDriver

driver = PCVFDriver()
manifest_path = r"S:\podcastFactory\performance_manifest_intro.json"
driver.apply_manifest(manifest_path)

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 912
scene.render.filepath = r"S:\podcastFactory\renders\intro_frames_"

print(f"[PCVF Render] Starting animation render: Frames {scene.frame_start}-{scene.frame_end} at 1080p...")
bpy.ops.render.render(animation=True)
print("[PCVF Render] Animation rendering complete.")
