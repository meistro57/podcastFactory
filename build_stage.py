"""
PCVF Stage & Character Rig Builder (Enhanced with Logo Integration)
Creates PCVF_Rig_Test.blend with:
- PCVF Logo badge on desk front panel
- PCVF Logo broadcast screen graphics
- Illuminated studio wall logo emblem
- Brand-aligned cyan/magenta 3-point lighting
- Articulated scissor microphone boom arm
- Refined presenter character and shape keys
- 8 NLA body actions and 20-second demonstration timeline
"""

import bpy
import math
import os
import numpy as np
from mathutils import Vector, Euler

def build_pcvf_stage(blend_filepath="S:/podcastFactory/PCVF_Rig_Test.blend"):
    print("Initializing PCVF Stage Generation (Enhanced with Brand Assets)...")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    
    scene = bpy.context.scene
    scene.name = "PCVF_Production"
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 480
    
    # -------------------------------------------------------------
    # 1. COLLECTIONS SETUP
    # -------------------------------------------------------------
    stage_col = bpy.data.collections.new("PCVF_STAGE")
    scene.collection.children.link(stage_col)
    
    env_col = bpy.data.collections.new("PCVF_Environment")
    set_col = bpy.data.collections.new("PCVF_Set")
    screen_col = bpy.data.collections.new("PCVF_Screen")
    lights_col = bpy.data.collections.new("PCVF_Lighting")
    cams_col = bpy.data.collections.new("PCVF_Cameras")
    char_col = bpy.data.collections.new("PCVF_Character")
    ctrls_col = bpy.data.collections.new("PCVF_Controllers")
    
    for c in [env_col, set_col, screen_col, lights_col, cams_col, char_col, ctrls_col]:
        stage_col.children.link(c)
        
    # -------------------------------------------------------------
    # 2. MATERIALS
    # -------------------------------------------------------------
    def create_pbr_material(name, base_color, roughness=0.4, metallic=0.0, emission_color=None, emission_strength=0.0):
        mat = bpy.data.materials.new(name=name)
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        nodes.clear()
        
        node_out = nodes.new(type="ShaderNodeOutputMaterial")
        node_out.location = (300, 0)
        
        node_bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
        node_bsdf.location = (0, 0)
        node_bsdf.inputs["Base Color"].default_value = base_color
        node_bsdf.inputs["Roughness"].default_value = roughness
        node_bsdf.inputs["Metallic"].default_value = metallic
        
        if emission_color:
            if "Emission Color" in node_bsdf.inputs:
                node_bsdf.inputs["Emission Color"].default_value = emission_color
                node_bsdf.inputs["Emission Strength"].default_value = emission_strength
            elif "Emission" in node_bsdf.inputs:
                node_bsdf.inputs["Emission"].default_value = emission_color
                if "Emission Strength" in node_bsdf.inputs:
                    node_bsdf.inputs["Emission Strength"].default_value = emission_strength
                    
        links.new(node_bsdf.outputs["BSDF"], node_out.inputs["Surface"])
        return mat

    def create_image_material(name, image_path, emission_strength=1.0, transparent=False):
        mat = bpy.data.materials.new(name=name)
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        nodes.clear()
        
        node_out = nodes.new(type="ShaderNodeOutputMaterial")
        node_out.location = (400, 0)
        
        node_bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
        node_bsdf.location = (150, 0)
        node_bsdf.inputs["Roughness"].default_value = 0.2
        
        node_tex = nodes.new(type="ShaderNodeTexImage")
        node_tex.location = (-150, 0)
        if os.path.exists(image_path):
            node_tex.image = bpy.data.images.load(image_path, check_existing=True)
            
        links.new(node_tex.outputs["Color"], node_bsdf.inputs["Base Color"])
        if "Emission Color" in node_bsdf.inputs:
            links.new(node_tex.outputs["Color"], node_bsdf.inputs["Emission Color"])
            node_bsdf.inputs["Emission Strength"].default_value = emission_strength
        elif "Emission" in node_bsdf.inputs:
            links.new(node_tex.outputs["Color"], node_bsdf.inputs["Emission"])
            if "Emission Strength" in node_bsdf.inputs:
                node_bsdf.inputs["Emission Strength"].default_value = emission_strength
                
        if transparent and "Alpha" in node_tex.outputs:
            links.new(node_tex.outputs["Alpha"], node_bsdf.inputs["Alpha"])
            
        links.new(node_bsdf.outputs["BSDF"], node_out.inputs["Surface"])
        return mat, node_tex

    mat_floor = create_pbr_material("M_PCVF_Floor", (0.04, 0.04, 0.05, 1.0), roughness=0.25, metallic=0.1)
    mat_wall = create_pbr_material("M_PCVF_Backdrop", (0.02, 0.03, 0.05, 1.0), roughness=0.85, metallic=0.0)
    mat_fin = create_pbr_material("M_PCVF_AcousticFin", (0.07, 0.06, 0.05, 1.0), roughness=0.5, metallic=0.0)
    mat_desk = create_pbr_material("M_PCVF_Desk", (0.07, 0.06, 0.06, 1.0), roughness=0.25, metallic=0.05)
    mat_desk_front = create_pbr_material("M_PCVF_DeskFront", (0.04, 0.04, 0.05, 1.0), roughness=0.3, metallic=0.2)
    mat_desk_legs = create_pbr_material("M_PCVF_MetalLegs", (0.15, 0.15, 0.16, 1.0), roughness=0.3, metallic=0.9)
    mat_desk_led = create_pbr_material("M_PCVF_DeskLED", (0.0, 0.75, 1.0, 1.0), roughness=0.1, emission_color=(0.0, 0.8, 1.0, 1.0), emission_strength=4.5)
    mat_chair = create_pbr_material("M_PCVF_Chair", (0.05, 0.05, 0.06, 1.0), roughness=0.6, metallic=0.2)
    mat_mic = create_pbr_material("M_PCVF_Microphone", (0.03, 0.03, 0.03, 1.0), roughness=0.35, metallic=0.8)
    mat_mic_ring = create_pbr_material("M_PCVF_MicGoldRing", (0.9, 0.65, 0.1, 1.0), roughness=0.2, metallic=0.9)
    mat_screen_bezel = create_pbr_material("M_PCVF_ScreenBezel", (0.02, 0.02, 0.02, 1.0), roughness=0.3, metallic=0.8)
    
    # Character materials
    mat_skin = create_pbr_material("M_PCVF_Skin", (0.86, 0.68, 0.58, 1.0), roughness=0.45, metallic=0.0)
    mat_hair = create_pbr_material("M_PCVF_Hair", (0.08, 0.05, 0.04, 1.0), roughness=0.5, metallic=0.1)
    mat_clothes = create_pbr_material("M_PCVF_Clothing", (0.08, 0.14, 0.24, 1.0), roughness=0.6, metallic=0.0)
    mat_eyes = create_pbr_material("M_PCVF_Eyes", (0.05, 0.50, 0.90, 1.0), roughness=0.1, metallic=0.0)
    mat_lips = create_pbr_material("M_PCVF_Lips", (0.58, 0.20, 0.24, 1.0), roughness=0.35, metallic=0.0)
    mat_mouth_dark = create_pbr_material("M_PCVF_MouthDark", (0.05, 0.012, 0.018, 1.0), roughness=0.85, metallic=0.0)

    # Branded Image Materials using logo.png
    logo_path = "S:/podcastFactory/logo.png"
    screen_broadcast_path = "S:/podcastFactory/pcvf_screen_broadcast_logo.png"
    
    # Material for Contextual Screen Display
    mat_screen, screen_tex_node = create_image_material("M_PCVF_Screen", screen_broadcast_path, emission_strength=1.8)
    screen_tex_node.name = "PCVF_Screen_Texture"

    # Material for Desk Logo Badge (alpha transparent with soft emission)
    mat_desk_logo, _ = create_image_material("M_PCVF_DeskLogo", logo_path, emission_strength=1.3, transparent=True)
    
    # Material for Studio Wall Emblem
    mat_wall_logo, _ = create_image_material("M_PCVF_WallSign", logo_path, emission_strength=2.2, transparent=True)

    # -------------------------------------------------------------
    # 3. STAGE ENVIRONMENT (Floor & Cyclorama Backdrop)
    # -------------------------------------------------------------
    bpy.ops.mesh.primitive_cylinder_add(radius=6.0, depth=0.04, vertices=64, location=(0, 0, -0.02))
    floor_obj = bpy.context.active_object
    floor_obj.name = "Studio_Floor"
    floor_obj.data.materials.append(mat_floor)
    env_col.objects.link(floor_obj)
    bpy.context.collection.objects.unlink(floor_obj)
    
    wall_mesh = bpy.data.meshes.new("Studio_Backdrop_Mesh")
    wall_obj = bpy.data.objects.new("Studio_Backdrop", wall_mesh)
    env_col.objects.link(wall_obj)
    
    num_segs = 36
    wall_r = 4.5
    wall_h = 3.6
    verts = []
    faces = []
    angles = np.linspace(-math.radians(82), math.radians(82), num_segs)
    for i, a in enumerate(angles):
        x = wall_r * math.sin(a)
        y = wall_r * math.cos(a) + 0.8
        verts.append((x, y, 0.0))
        verts.append((x, y, wall_h))
        if i > 0:
            idx = i * 2
            faces.append((idx - 2, idx, idx + 1, idx - 1))
            
    wall_mesh.from_pydata(verts, [], faces)
    wall_mesh.update()
    wall_obj.data.materials.append(mat_wall)
    
    # Acoustic Fins along cyclorama wall
    for fi in range(-6, 7):
        fa = math.radians(fi * 12.5)
        fx = (wall_r - 0.08) * math.sin(fa)
        fy = (wall_r - 0.08) * math.cos(fa) + 0.8
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(fx, fy, wall_h / 2.0))
        fin_obj = bpy.context.active_object
        fin_obj.name = f"Acoustic_Fin_{fi+6}"
        fin_obj.scale = (0.05, 0.15, wall_h / 2.0)
        fin_obj.rotation_euler = (0, 0, -fa)
        bpy.ops.object.transform_apply(scale=True)
        fin_obj.data.materials.append(mat_fin)
        env_col.objects.link(fin_obj)
        bpy.context.collection.objects.unlink(fin_obj)

    # Studio Wall Illuminated Logo Sign
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 4.45, 2.45))
    wall_logo = bpy.context.active_object
    wall_logo.name = "Studio_Wall_Logo"
    wall_logo.scale = (0.95 / 2.0, 0.95 / 2.0, 1.0)
    wall_logo.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    wall_logo.data.materials.append(mat_wall_logo)
    env_col.objects.link(wall_logo)
    bpy.context.collection.objects.unlink(wall_logo)

    # -------------------------------------------------------------
    # 4. SET FURNITURE (Desk with Logo Badge, Chair, Scissor Mic)
    # -------------------------------------------------------------
    # Desk Top (Curved front)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.42, 0.72))
    desk_top = bpy.context.active_object
    desk_top.name = "Desk_Top"
    desk_top.scale = (1.95, 0.78, 0.05)
    bpy.ops.object.transform_apply(scale=True)
    desk_top.data.materials.append(mat_desk)
    set_col.objects.link(desk_top)
    bpy.context.collection.objects.unlink(desk_top)
    
    # Desk LED Rim (Cyan)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.80, 0.69))
    desk_led = bpy.context.active_object
    desk_led.name = "Desk_LED_Rim"
    desk_led.scale = (1.93, 0.02, 0.015)
    bpy.ops.object.transform_apply(scale=True)
    desk_led.data.materials.append(mat_desk_led)
    set_col.objects.link(desk_led)
    bpy.context.collection.objects.unlink(desk_led)
    
    # Desk Front Modesty Panel
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.74, 0.35))
    desk_front = bpy.context.active_object
    desk_front.name = "Desk_Front_Panel"
    desk_front.scale = (1.75, 0.04, 0.64)
    bpy.ops.object.transform_apply(scale=True)
    desk_front.data.materials.append(mat_desk_front)
    set_col.objects.link(desk_front)
    bpy.context.collection.objects.unlink(desk_front)

    # Branded PCVF Logo Badge on Front of Desk
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, -0.765, 0.44))
    desk_logo_obj = bpy.context.active_object
    desk_logo_obj.name = "Desk_Logo_Badge"
    desk_logo_obj.scale = (0.50 / 2.0, 0.50 / 2.0, 1.0)
    desk_logo_obj.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    desk_logo_obj.data.materials.append(mat_desk_logo)
    set_col.objects.link(desk_logo_obj)
    bpy.context.collection.objects.unlink(desk_logo_obj)
    
    # Desk Legs
    for lx in [-0.78, 0.78]:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=0.70, vertices=16, location=(lx, -0.42, 0.35))
        leg = bpy.context.active_object
        leg.name = f"Desk_Leg_{'L' if lx > 0 else 'R'}"
        leg.data.materials.append(mat_desk_legs)
        set_col.objects.link(leg)
        bpy.context.collection.objects.unlink(leg)
        
    # Podcast Chair
    bpy.ops.mesh.primitive_cylinder_add(radius=0.32, depth=0.08, vertices=24, location=(0, 0.20, 0.48))
    chair_seat = bpy.context.active_object
    chair_seat.name = "Chair_Seat"
    chair_seat.data.materials.append(mat_chair)
    set_col.objects.link(chair_seat)
    bpy.context.collection.objects.unlink(chair_seat)
    
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.46, 0.85))
    chair_back = bpy.context.active_object
    chair_back.name = "Chair_Backrest"
    chair_back.scale = (0.50, 0.06, 0.38)
    chair_back.rotation_euler = (math.radians(-6), 0, 0)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    chair_back.data.materials.append(mat_chair)
    set_col.objects.link(chair_back)
    bpy.context.collection.objects.unlink(chair_back)
    
    bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=0.45, vertices=16, location=(0, 0.20, 0.23))
    chair_post = bpy.context.active_object
    chair_post.name = "Chair_Post"
    chair_post.data.materials.append(mat_desk_legs)
    set_col.objects.link(chair_post)
    bpy.context.collection.objects.unlink(chair_post)
    
    # Broadcast Microphone with articulated scissor boom arm
    def add_boom_strut(p1, p2, radius, name, mat, col):
        p1 = Vector(p1)
        p2 = Vector(p2)
        vec = p2 - p1
        length = vec.length
        if length < 1e-6:
            return None
        mid = (p1 + p2) / 2.0
        rot = Vector((0, 0, 1)).rotation_difference(vec).to_euler()
        bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=length, vertices=16, location=mid, rotation=rot)
        obj = bpy.context.active_object
        obj.name = name
        bpy.ops.object.transform_apply(scale=True)
        obj.data.materials.append(mat)
        col.objects.link(obj)
        bpy.context.collection.objects.unlink(obj)
        return obj

    def add_boom_knuckle(pos, radius, name, mat, col):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, segments=16, ring_count=12, location=pos)
        obj = bpy.context.active_object
        obj.name = name
        bpy.ops.object.transform_apply(scale=True)
        obj.data.materials.append(mat)
        col.objects.link(obj)
        bpy.context.collection.objects.unlink(obj)
        return obj

    # Clamp base on desk top
    bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.04, vertices=16, location=(0.55, -0.38, 0.765))
    clamp_obj = bpy.context.active_object
    clamp_obj.name = "Microphone_DeskClamp"
    clamp_obj.data.materials.append(mat_desk_legs)
    set_col.objects.link(clamp_obj)
    bpy.context.collection.objects.unlink(clamp_obj)

    # Swivel turret socket
    bpy.ops.mesh.primitive_cylinder_add(radius=0.020, depth=0.03, vertices=16, location=(0.55, -0.38, 0.795))
    turret_obj = bpy.context.active_object
    turret_obj.name = "Microphone_SwivelTurret"
    turret_obj.data.materials.append(mat_desk_legs)
    set_col.objects.link(turret_obj)
    bpy.context.collection.objects.unlink(turret_obj)

    # Articulated joint positions
    p_base = Vector((0.55, -0.38, 0.815))
    p_elbow = Vector((0.44, -0.32, 1.045))
    p_wrist = Vector((0.28, -0.27, 1.075))
    p_mount = Vector((0.22, -0.25, 1.085))
    p_mic_center = Vector((0.17, -0.23, 1.100))

    # Knuckle hinge joints
    add_boom_knuckle(p_base, 0.020, "Boom_Joint_Base", mat_desk_legs, set_col)
    add_boom_knuckle(p_elbow, 0.018, "Boom_Joint_Elbow", mat_desk_legs, set_col)
    add_boom_knuckle(p_wrist, 0.015, "Boom_Joint_Wrist", mat_desk_legs, set_col)
    add_boom_knuckle(p_mount, 0.014, "Boom_Joint_Mount", mat_desk_legs, set_col)

    # Connecting boom arm struts
    add_boom_strut(p_base, p_elbow, 0.012, "Microphone_BoomArm_Lower", mat_desk_legs, set_col)
    add_boom_strut(p_elbow, p_wrist, 0.011, "Microphone_BoomArm_Upper", mat_desk_legs, set_col)
    add_boom_strut(p_wrist, p_mount, 0.009, "Microphone_BoomArm_MountDrop", mat_desk_legs, set_col)

    # Microphone capsule axis aimed at presenter mouth
    mic_target = Vector((0.0, -0.09, 1.26))
    mic_dir = (mic_target - p_mic_center).normalized()
    mic_rot = Vector((0, 0, 1)).rotation_difference(mic_dir).to_euler()

    # Microphone body
    bpy.ops.mesh.primitive_cylinder_add(radius=0.026, depth=0.15, vertices=20, location=p_mic_center, rotation=mic_rot)
    mic_body = bpy.context.active_object
    mic_body.name = "Microphone"
    mic_body.data.materials.append(mat_mic)
    set_col.objects.link(mic_body)
    bpy.context.collection.objects.unlink(mic_body)

    # Microphone Gold Accent Ring
    bpy.ops.mesh.primitive_torus_add(major_radius=0.027, minor_radius=0.003, major_segments=24, minor_segments=8, location=p_mic_center, rotation=mic_rot)
    mic_ring = bpy.context.active_object
    mic_ring.name = "Microphone_GoldRing"
    mic_ring.data.materials.append(mat_mic_ring)
    set_col.objects.link(mic_ring)
    bpy.context.collection.objects.unlink(mic_ring)

    # Shockmount outer cradle ring
    bpy.ops.mesh.primitive_torus_add(major_radius=0.042, minor_radius=0.004, major_segments=24, minor_segments=8, location=p_mount, rotation=mic_rot)
    sm_obj = bpy.context.active_object
    sm_obj.name = "Microphone_Shockmount"
    sm_obj.data.materials.append(mat_desk_legs)
    set_col.objects.link(sm_obj)
    bpy.context.collection.objects.unlink(sm_obj)

    # -------------------------------------------------------------
    # 5. CONTEXTUAL DISPLAY SCREEN
    # -------------------------------------------------------------
    screen_x, screen_y, screen_z = -1.55, 0.45, 1.35
    screen_rot_z = math.radians(-26)
    
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(screen_x, screen_y, screen_z))
    screen_bezel = bpy.context.active_object
    screen_bezel.name = "Screen_Frame"
    screen_bezel.scale = (1.42, 0.05, 0.82)
    screen_bezel.rotation_euler = (0, 0, screen_rot_z)
    bpy.ops.object.transform_apply(scale=True)
    screen_bezel.data.materials.append(mat_screen_bezel)
    screen_col.objects.link(screen_bezel)
    bpy.context.collection.objects.unlink(screen_bezel)
    
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(screen_x, screen_y - 0.028, screen_z))
    screen_disp = bpy.context.active_object
    screen_disp.name = "Screen_Display"
    screen_disp.scale = (1.36 / 2.0, 0.76 / 2.0, 1.0)
    screen_disp.rotation_euler = (math.radians(90), 0, screen_rot_z)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    screen_disp.data.materials.append(mat_screen)
    screen_col.objects.link(screen_disp)
    bpy.context.collection.objects.unlink(screen_disp)
    
    bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=screen_z, vertices=16, location=(screen_x, screen_y, screen_z / 2.0))
    screen_pole = bpy.context.active_object
    screen_pole.name = "Screen_Stand_Pole"
    screen_pole.data.materials.append(mat_screen_bezel)
    screen_col.objects.link(screen_pole)
    bpy.context.collection.objects.unlink(screen_pole)
    
    bpy.ops.mesh.primitive_cylinder_add(radius=0.35, depth=0.03, vertices=24, location=(screen_x, screen_y, 0.015))
    screen_base = bpy.context.active_object
    screen_base.name = "Screen_Stand_Base"
    screen_base.data.materials.append(mat_screen_bezel)
    screen_col.objects.link(screen_base)
    bpy.context.collection.objects.unlink(screen_base)

    # -------------------------------------------------------------
    # 6. LIGHTING (Aligned to PCVF Brand Palette)
    # -------------------------------------------------------------
    # Key Light (Warm golden podcast host light)
    key_light_data = bpy.data.lights.new(name="LIGHT_KEY", type='AREA')
    key_light_data.energy = 240.0
    key_light_data.color = (1.0, 0.94, 0.86)
    key_light_data.size = 1.3
    key_light_obj = bpy.data.objects.new("LIGHT_KEY", key_light_data)
    key_light_obj.location = (-1.4, -2.2, 2.3)
    key_light_obj.rotation_euler = (math.radians(52), 0, math.radians(-30))
    lights_col.objects.link(key_light_obj)
    
    # Fill Light (Soft Cyan fill matching logo aperture)
    fill_light_data = bpy.data.lights.new(name="LIGHT_FILL", type='AREA')
    fill_light_data.energy = 110.0
    fill_light_data.color = (0.15, 0.75, 1.0)
    fill_light_data.size = 1.8
    fill_light_obj = bpy.data.objects.new("LIGHT_FILL", fill_light_data)
    fill_light_obj.location = (1.8, -1.8, 1.9)
    fill_light_obj.rotation_euler = (math.radians(48), 0, math.radians(38))
    lights_col.objects.link(fill_light_obj)
    
    # Rim Light (Vibrant Magenta/Pink backlight matching logo aperture)
    rim_light_data = bpy.data.lights.new(name="LIGHT_RIM", type='AREA')
    rim_light_data.energy = 190.0
    rim_light_data.color = (1.0, 0.20, 0.65)
    rim_light_data.size = 0.9
    rim_light_obj = bpy.data.objects.new("LIGHT_RIM", rim_light_data)
    rim_light_obj.location = (0.7, 1.6, 2.4)
    rim_light_obj.rotation_euler = (math.radians(-55), 0, math.radians(160))
    lights_col.objects.link(rim_light_obj)
    
    # Studio Left Accent (Cyan Wall Wash)
    accent_l_data = bpy.data.lights.new(name="LIGHT_ACCENT_CYAN", type='POINT')
    accent_l_data.energy = 85.0
    accent_l_data.color = (0.0, 0.70, 1.0)
    accent_l_obj = bpy.data.objects.new("LIGHT_ACCENT_CYAN", accent_l_data)
    accent_l_obj.location = (-2.4, 2.2, 1.6)
    lights_col.objects.link(accent_l_obj)

    # Studio Right Accent (Magenta Wall Wash)
    accent_r_data = bpy.data.lights.new(name="LIGHT_ACCENT_MAGENTA", type='POINT')
    accent_r_data.energy = 85.0
    accent_r_data.color = (1.0, 0.15, 0.70)
    accent_r_obj = bpy.data.objects.new("LIGHT_ACCENT_MAGENTA", accent_r_data)
    accent_r_obj.location = (2.4, 2.2, 1.6)
    lights_col.objects.link(accent_r_obj)

    # -------------------------------------------------------------
    # 7. CAMERAS
    # -------------------------------------------------------------
    cam_w_data = bpy.data.cameras.new("CAM_WIDE")
    cam_w_data.lens = 30.0
    cam_w_obj = bpy.data.objects.new("CAM_WIDE", cam_w_data)
    cam_w_obj.location = (0.0, -3.8, 1.42)
    cam_w_obj.rotation_euler = (math.radians(82.0), 0, 0)
    cams_col.objects.link(cam_w_obj)
    
    cam_m_data = bpy.data.cameras.new("CAM_MEDIUM")
    cam_m_data.lens = 52.0
    cam_m_obj = bpy.data.objects.new("CAM_MEDIUM", cam_m_data)
    cam_m_obj.location = (-0.35, -2.4, 1.25)
    cam_m_obj.rotation_euler = (math.radians(85.0), 0, math.radians(-8.0))
    cams_col.objects.link(cam_m_obj)
    
    cam_c_data = bpy.data.cameras.new("CAM_CLOSEUP")
    cam_c_data.lens = 85.0
    cam_c_obj = bpy.data.objects.new("CAM_CLOSEUP", cam_c_data)
    cam_c_obj.location = (0.0, -1.5, 1.34)
    cam_c_obj.rotation_euler = (math.radians(90.0), 0, 0)
    cams_col.objects.link(cam_c_obj)
    
    scene.camera = cam_w_obj

    # -------------------------------------------------------------
    # 8. GAZE CONTROLLERS
    # -------------------------------------------------------------
    gaze_master = bpy.data.objects.new("GAZE_TARGET", None)
    gaze_master.empty_display_type = 'SPHERE'
    gaze_master.empty_display_size = 0.15
    gaze_master.location = (0.0, -2.5, 1.28)
    ctrls_col.objects.link(gaze_master)
    
    gaze_head = bpy.data.objects.new("GAZE_TARGET_HEAD", None)
    gaze_head.empty_display_type = 'SINGLE_ARROW'
    gaze_head.empty_display_size = 0.12
    gaze_head.location = (0.0, -2.5, 1.28)
    ctrls_col.objects.link(gaze_head)
    gaze_head.parent = gaze_master
    
    gaze_eyes = bpy.data.objects.new("GAZE_TARGET_EYES", None)
    gaze_eyes.empty_display_type = 'SINGLE_ARROW'
    gaze_eyes.empty_display_size = 0.10
    gaze_eyes.location = (0.0, -2.5, 1.28)
    ctrls_col.objects.link(gaze_eyes)
    gaze_eyes.parent = gaze_master
    
    pres_pos = bpy.data.objects.new("PRESENTER_POSITION", None)
    pres_pos.empty_display_type = 'PLAIN_AXES'
    pres_pos.empty_display_size = 0.3
    pres_pos.location = (0.0, 0.12, 0.0)
    char_col.objects.link(pres_pos)

    # -------------------------------------------------------------
    # 9. PRESENTER RIG
    # -------------------------------------------------------------
    arm_data = bpy.data.armatures.new("Presenter_Rig_Data")
    arm_obj = bpy.data.objects.new("Presenter_Rig", arm_data)
    char_col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')
    
    b_root = arm_data.edit_bones.new("root")
    b_root.head = (0.0, 0.15, 0.50)
    b_root.tail = (0.0, 0.15, 0.72)
    
    b_spine = arm_data.edit_bones.new("spine")
    b_spine.head = (0.0, 0.15, 0.72)
    b_spine.tail = (0.0, 0.12, 0.95)
    b_spine.parent = b_root
    
    b_chest = arm_data.edit_bones.new("chest")
    b_chest.head = (0.0, 0.12, 0.95)
    b_chest.tail = (0.0, 0.08, 1.16)
    b_chest.parent = b_spine
    
    b_neck = arm_data.edit_bones.new("neck")
    b_neck.head = (0.0, 0.08, 1.16)
    b_neck.tail = (0.0, 0.05, 1.26)
    b_neck.parent = b_chest
    
    b_head = arm_data.edit_bones.new("head")
    b_head.head = (0.0, 0.05, 1.26)
    b_head.tail = (0.0, -0.15, 1.26)
    b_head.parent = b_neck
    
    b_eye_l = arm_data.edit_bones.new("eye.L")
    b_eye_l.head = (0.065, -0.06, 1.34)
    b_eye_l.tail = (0.065, -0.22, 1.34)
    b_eye_l.parent = b_head
    
    b_eye_r = arm_data.edit_bones.new("eye.R")
    b_eye_r.head = (-0.065, -0.06, 1.34)
    b_eye_r.tail = (-0.065, -0.22, 1.34)
    b_eye_r.parent = b_head
    
    b_clav_l = arm_data.edit_bones.new("clavicle.L")
    b_clav_l.head = (0.04, 0.08, 1.14)
    b_clav_l.tail = (0.18, 0.08, 1.15)
    b_clav_l.parent = b_chest
    
    b_uarm_l = arm_data.edit_bones.new("upper_arm.L")
    b_uarm_l.head = (0.18, 0.08, 1.15)
    b_uarm_l.tail = (0.24, -0.04, 0.90)
    b_uarm_l.parent = b_clav_l
    
    b_farm_l = arm_data.edit_bones.new("forearm.L")
    b_farm_l.head = (0.24, -0.04, 0.90)
    b_farm_l.tail = (0.18, -0.32, 0.74)
    b_farm_l.parent = b_uarm_l
    
    b_hand_l = arm_data.edit_bones.new("hand.L")
    b_hand_l.head = (0.18, -0.32, 0.74)
    b_hand_l.tail = (0.14, -0.40, 0.73)
    b_hand_l.parent = b_farm_l
    
    b_clav_r = arm_data.edit_bones.new("clavicle.R")
    b_clav_r.head = (-0.04, 0.08, 1.14)
    b_clav_r.tail = (-0.18, 0.08, 1.15)
    b_clav_r.parent = b_chest
    
    b_uarm_r = arm_data.edit_bones.new("upper_arm.R")
    b_uarm_r.head = (-0.18, 0.08, 1.15)
    b_uarm_r.tail = (-0.24, -0.04, 0.90)
    b_uarm_r.parent = b_clav_r
    
    b_farm_r = arm_data.edit_bones.new("forearm.R")
    b_farm_r.head = (-0.24, -0.04, 0.90)
    b_farm_r.tail = (-0.18, -0.32, 0.74)
    b_farm_r.parent = b_uarm_r
    
    b_hand_r = arm_data.edit_bones.new("hand.R")
    b_hand_r.head = (-0.18, -0.32, 0.74)
    b_hand_r.tail = (-0.14, -0.40, 0.73)
    b_hand_r.parent = b_farm_r
    
    bpy.ops.object.mode_set(mode='POSE')
    
    p_head = arm_obj.pose.bones["head"]
    c_head = p_head.constraints.new(type='DAMPED_TRACK')
    c_head.target = gaze_head
    c_head.track_axis = 'TRACK_Y'
    c_head.influence = 0.65
    
    p_eye_l = arm_obj.pose.bones["eye.L"]
    c_eye_l = p_eye_l.constraints.new(type='DAMPED_TRACK')
    c_eye_l.target = gaze_eyes
    c_eye_l.track_axis = 'TRACK_Y'
    c_eye_l.influence = 1.0
    
    p_eye_r = arm_obj.pose.bones["eye.R"]
    c_eye_r = p_eye_r.constraints.new(type='DAMPED_TRACK')
    c_eye_r.target = gaze_eyes
    c_eye_r.track_axis = 'TRACK_Y'
    c_eye_r.influence = 1.0
    
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'
        
    bpy.ops.object.mode_set(mode='OBJECT')

    # -------------------------------------------------------------
    # 10. PRESENTER CHARACTER MESH WITH MATERIAL INDICES
    # -------------------------------------------------------------
    mesh = bpy.data.meshes.new("Presenter_Mesh_Data")
    char_mesh_obj = bpy.data.objects.new("Presenter_Mesh", mesh)
    char_col.objects.link(char_mesh_obj)
    
    verts = []
    faces = []
    face_mat_indices = []
    vertex_bone_weights = {}
    
    def add_box(center, size, bone_name, mat_idx=0):
        cx, cy, cz = center
        sx, sy, sz = size[0]/2.0, size[1]/2.0, size[2]/2.0
        v_start = len(verts)
        box_verts = [
            (cx - sx, cy - sy, cz - sz),
            (cx + sx, cy - sy, cz - sz),
            (cx + sx, cy + sy, cz - sz),
            (cx - sx, cy + sy, cz - sz),
            (cx - sx, cy - sy, cz + sz),
            (cx + sx, cy - sy, cz + sz),
            (cx + sx, cy + sy, cz + sz),
            (cx - sx, cy + sy, cz + sz),
        ]
        verts.extend(box_verts)
        box_faces = [
            (v_start+0, v_start+1, v_start+2, v_start+3),
            (v_start+4, v_start+7, v_start+6, v_start+5),
            (v_start+0, v_start+4, v_start+5, v_start+1),
            (v_start+2, v_start+6, v_start+7, v_start+3),
            (v_start+0, v_start+3, v_start+7, v_start+4),
            (v_start+1, v_start+5, v_start+6, v_start+2),
        ]
        faces.extend(box_faces)
        face_mat_indices.extend([mat_idx] * 6)
        if bone_name not in vertex_bone_weights:
            vertex_bone_weights[bone_name] = []
        for vi in range(v_start, v_start + 8):
            vertex_bone_weights[bone_name].append((vi, 1.0))
        return list(range(v_start, v_start + 8))

    # Clothing (mat_idx=2)
    add_box((0.0, 0.12, 0.82), (0.38, 0.26, 0.22), "spine", mat_idx=2)
    add_box((0.0, 0.08, 1.05), (0.42, 0.28, 0.24), "chest", mat_idx=2)
    add_box((0.11, -0.05, 0.58), (0.16, 0.44, 0.18), "root", mat_idx=2)
    add_box((-0.11, -0.05, 0.58), (0.16, 0.44, 0.18), "root", mat_idx=2)
    add_box((0.21, 0.02, 1.02), (0.12, 0.12, 0.26), "upper_arm.L", mat_idx=2)
    add_box((0.20, -0.18, 0.82), (0.10, 0.24, 0.10), "forearm.L", mat_idx=2)
    add_box((-0.21, 0.02, 1.02), (0.12, 0.12, 0.26), "upper_arm.R", mat_idx=2)
    add_box((-0.20, -0.18, 0.82), (0.10, 0.24, 0.10), "forearm.R", mat_idx=2)
    
    # Skin (mat_idx=0)
    add_box((0.0, 0.06, 1.20), (0.14, 0.14, 0.12), "neck", mat_idx=0)
    add_box((0.16, -0.36, 0.74), (0.11, 0.14, 0.04), "hand.L", mat_idx=0)
    add_box((-0.16, -0.36, 0.74), (0.11, 0.14, 0.04), "hand.R", mat_idx=0)
    
    # Head & Face Construction
    head_center = (0.0, 0.04, 1.34)
    head_rx, head_ry, head_rz = 0.14, 0.15, 0.17
    u_steps, v_steps = 24, 18
    head_v_start = len(verts)
    
    for vi in range(v_steps + 1):
        v_norm = vi / float(v_steps)
        phi = v_norm * math.pi
        for ui in range(u_steps):
            u_norm = ui / float(u_steps)
            theta = u_norm * 2.0 * math.pi
            vx = head_center[0] + head_rx * math.sin(phi) * math.sin(theta)
            vy = head_center[1] - head_ry * math.sin(phi) * math.cos(theta)
            vz = head_center[2] + head_rz * math.cos(phi)
            verts.append((vx, vy, vz))
            
    for vi in range(v_steps):
        for ui in range(u_steps):
            p1 = head_v_start + vi * u_steps + ui
            p2 = head_v_start + vi * u_steps + ((ui + 1) % u_steps)
            p3 = head_v_start + (vi + 1) * u_steps + ((ui + 1) % u_steps)
            p4 = head_v_start + (vi + 1) * u_steps + ui
            faces.append((p1, p2, p3, p4))
            
            mid_z = (verts[p1][2] + verts[p3][2]) / 2.0
            mid_y = (verts[p1][1] + verts[p3][1]) / 2.0
            mid_x = (verts[p1][0] + verts[p3][0]) / 2.0
            if 1.22 < mid_z < 1.27 and mid_y < -0.06 and abs(mid_x) < 0.06:
                if 1.235 < mid_z < 1.255 and abs(mid_x) < 0.030:
                    face_mat_indices.append(5) # Dark oral pocket / cavity
                elif mid_z >= 1.235:
                    face_mat_indices.append(4) # Lips (upper lip and corners)
                else:
                    face_mat_indices.append(0) # Skin (clean lower boundary)
            else:
                face_mat_indices.append(0) # Skin
            
    if "head" not in vertex_bone_weights:
        vertex_bone_weights["head"] = []
    for vi in range(head_v_start, len(verts)):
        vertex_bone_weights["head"].append((vi, 1.0))
        
    # Eyes (mat_idx=3)
    add_box((0.06, -0.10, 1.35), (0.045, 0.02, 0.045), "eye.L", mat_idx=3)
    add_box((-0.06, -0.10, 1.35), (0.045, 0.02, 0.045), "eye.R", mat_idx=3)
    
    # Eyebrows (mat_idx=1 - Hair)
    add_box((0.06, -0.105, 1.40), (0.06, 0.02, 0.015), "head", mat_idx=1)
    add_box((-0.06, -0.105, 1.40), (0.06, 0.02, 0.015), "head", mat_idx=1)
    
    # Hair style cap (mat_idx=1)
    add_box((0.0, 0.06, 1.45), (0.30, 0.32, 0.12), "head", mat_idx=1)

    mesh.from_pydata(verts, [], faces)
    mesh.update()
    
    for p_idx, p in enumerate(mesh.polygons):
        if p_idx < len(face_mat_indices):
            p.material_index = face_mat_indices[p_idx]
        p.use_smooth = True
            
    char_mesh_obj.data.materials.append(mat_skin)       # 0
    char_mesh_obj.data.materials.append(mat_hair)       # 1
    char_mesh_obj.data.materials.append(mat_clothes)    # 2
    char_mesh_obj.data.materials.append(mat_eyes)       # 3
    char_mesh_obj.data.materials.append(mat_lips)       # 4
    char_mesh_obj.data.materials.append(mat_mouth_dark) # 5
    
    arm_mod = char_mesh_obj.modifiers.new(name="Armature", type='ARMATURE')
    arm_mod.object = arm_obj
    
    for bone_name, weights in vertex_bone_weights.items():
        vg = char_mesh_obj.vertex_groups.new(name=bone_name)
        for v_idx, w in weights:
            vg.add([v_idx], w, 'REPLACE')

    # -------------------------------------------------------------
    # 11. FACIAL SHAPE KEYS
    # -------------------------------------------------------------
    sk_basis = char_mesh_obj.shape_key_add(name="Basis", from_mix=False)
    
    def create_facial_shape(name, deform_func):
        sk = char_mesh_obj.shape_key_add(name=name, from_mix=False)
        for i in range(len(sk.data)):
            orig_co = sk_basis.data[i].co
            new_co = deform_func(i, orig_co)
            if new_co is not None:
                sk.data[i].co = new_co
        return sk
    
    def deform_aa(i, co):
        if co.y < -0.06 and abs(co.x) < 0.08:
            if 1.255 < co.z < 1.280:
                factor = (co.z - 1.255) / 0.025
                return (co.x, co.y - 0.005, co.z + 0.010 * factor)
            elif 1.230 < co.z <= 1.255:
                return (co.x * 1.10, co.y + 0.025, co.z - 0.038)
            elif co.z <= 1.230:
                return (co.x, co.y + 0.008, co.z - 0.035)
        return None
    create_facial_shape("viseme_aa", deform_aa)
    
    def deform_oh(i, co):
        if 1.22 < co.z < 1.28 and co.y < -0.06 and abs(co.x) < 0.08:
            kx = 0.65
            if co.z > 1.255:
                return (co.x * kx, co.y - 0.018, co.z + 0.010)
            else:
                return (co.x * kx, co.y + 0.015, co.z - 0.025)
        return None
    create_facial_shape("viseme_oh", deform_oh)
    
    def deform_ee(i, co):
        if 1.22 < co.z < 1.28 and co.y < -0.06 and abs(co.x) < 0.11:
            dx = 0.025 if co.x >= 0 else -0.025
            return (co.x + dx, co.y, co.z + 0.008)
        return None
    create_facial_shape("viseme_ee", deform_ee)
    
    def deform_mbp(i, co):
        if 1.22 < co.z < 1.28 and co.y < -0.07 and abs(co.x) < 0.08:
            target_z = 1.25
            dz = (target_z - co.z) * 0.7
            return (co.x, co.y + 0.012, co.z + dz)
        return None
    create_facial_shape("viseme_mbp", deform_mbp)
    
    def deform_fv(i, co):
        if 1.21 < co.z < 1.25 and co.y < -0.07 and abs(co.x) < 0.07:
            return (co.x, co.y + 0.02, co.z + 0.025)
        return None
    create_facial_shape("viseme_fv", deform_fv)
    
    create_facial_shape("viseme_sil", lambda i, co: None)
    create_facial_shape("viseme_rest", lambda i, co: None)
    
    def deform_blink_l(i, co):
        if 0.025 < co.x < 0.11 and co.y < -0.07 and 1.33 < co.z < 1.38:
            return (co.x, co.y, co.z - 0.038)
        return None
    create_facial_shape("blink_left", deform_blink_l)
    
    def deform_blink_r(i, co):
        if -0.11 < co.x < -0.025 and co.y < -0.07 and 1.33 < co.z < 1.38:
            return (co.x, co.y, co.z - 0.038)
        return None
    create_facial_shape("blink_right", deform_blink_r)
    
    def deform_smile(i, co):
        if 1.21 < co.z < 1.29 and co.y < -0.06 and abs(co.x) < 0.12:
            dx = 0.02 if co.x >= 0 else -0.02
            dz = 0.028 * (abs(co.x) / 0.08)
            return (co.x + dx, co.y - 0.01, co.z + dz)
        return None
    create_facial_shape("smile", deform_smile)
    
    def deform_concerned(i, co):
        if abs(co.x) < 0.06 and co.y < -0.07 and 1.38 < co.z < 1.44:
            return (co.x * 0.75, co.y, co.z + 0.030)
        if 1.21 < co.z < 1.27 and co.y < -0.06 and 0.05 < abs(co.x) < 0.11:
            return (co.x, co.y, co.z - 0.018)
        return None
    create_facial_shape("concerned", deform_concerned)
    
    def deform_amused(i, co):
        if 1.22 < co.z < 1.28 and co.y < -0.06 and -0.11 < co.x < -0.02:
            return (co.x - 0.018, co.y - 0.01, co.z + 0.035)
        return None
    create_facial_shape("amused", deform_amused)
    
    def deform_surprised(i, co):
        if abs(co.x) < 0.11 and co.y < -0.07 and 1.37 < co.z < 1.45:
            return (co.x, co.y, co.z + 0.045)
        if co.z < 1.26 and co.y < -0.05 and abs(co.x) < 0.08:
            return (co.x * 0.8, co.y - 0.02, co.z - 0.045)
        return None
    create_facial_shape("surprised", deform_surprised)
    
    def deform_brow_raise(i, co):
        if abs(co.x) < 0.12 and co.y < -0.07 and 1.37 < co.z < 1.45:
            return (co.x, co.y, co.z + 0.038)
        return None
    create_facial_shape("eyebrow_raise", deform_brow_raise)

    # -------------------------------------------------------------
    # 12. BODY ACTIONS (NLA COMPATIBLE)
    # -------------------------------------------------------------
    def create_action(name, keyframes_dict):
        act = bpy.data.actions.new(name=name)
        act.use_fake_user = True
        arm_obj.animation_data_create()
        arm_obj.animation_data.action = act
        
        for pb in arm_obj.pose.bones:
            pb.location = (0, 0, 0)
            pb.rotation_euler = (0, 0, 0)
            pb.scale = (1, 1, 1)
            
        for bone_name, props in keyframes_dict.items():
            pb = arm_obj.pose.bones.get(bone_name)
            if not pb:
                continue
            for prop, frames in props.items():
                for f, val in frames:
                    setattr(pb, prop, val)
                    pb.keyframe_insert(data_path=prop, frame=f)
                    
        arm_obj.animation_data.action = None
        return act

    act_idle = create_action("idle_listening", {
        "chest": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (30, (math.radians(2.0), 0.0, math.radians(0.8))),
            (60, (0.0, 0.0, 0.0)),
        ]},
        "spine": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (30, (0.0, math.radians(1.2), 0.0)),
            (60, (0.0, 0.0, 0.0)),
        ]},
        "head": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (25, (math.radians(-1.5), 0.0, math.radians(1.0))),
            (60, (0.0, 0.0, 0.0)),
        ]},
    })

    act_speak = create_action("speaking_neutral", {
        "chest": {"rotation_euler": [
            (1, (math.radians(3.0), 0.0, 0.0)),
            (16, (math.radians(6.0), math.radians(2.0), math.radians(1.0))),
            (32, (math.radians(2.0), math.radians(-1.5), math.radians(-1.0))),
            (48, (math.radians(3.0), 0.0, 0.0)),
        ]},
        "head": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (14, (math.radians(4.0), 0.0, math.radians(-3.0))),
            (30, (math.radians(-2.0), 0.0, math.radians(2.5))),
            (48, (0.0, 0.0, 0.0)),
        ]},
        "forearm.L": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (20, (math.radians(8.0), 0.0, math.radians(-5.0))),
            (48, (0.0, 0.0, 0.0)),
        ]},
        "forearm.R": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (28, (math.radians(10.0), 0.0, math.radians(6.0))),
            (48, (0.0, 0.0, 0.0)),
        ]},
    })

    act_explain_l = create_action("explain_left", {
        "chest": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (24, (math.radians(4.0), math.radians(3.0), math.radians(-8.0))),
            (44, (math.radians(4.0), math.radians(3.0), math.radians(-8.0))),
            (60, (0.0, 0.0, 0.0)),
        ]},
        "clavicle.L": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (20, (0.0, 0.0, math.radians(6.0))),
            (45, (0.0, 0.0, math.radians(6.0))),
            (60, (0.0, 0.0, 0.0)),
        ]},
        "upper_arm.L": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (22, (math.radians(-15.0), math.radians(-20.0), math.radians(25.0))),
            (44, (math.radians(-15.0), math.radians(-20.0), math.radians(25.0))),
            (60, (0.0, 0.0, 0.0)),
        ]},
        "forearm.L": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (24, (math.radians(35.0), math.radians(15.0), math.radians(-20.0))),
            (44, (math.radians(35.0), math.radians(15.0), math.radians(-20.0))),
            (60, (0.0, 0.0, 0.0)),
        ]},
        "hand.L": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (24, (math.radians(15.0), 0.0, math.radians(15.0))),
            (44, (math.radians(15.0), 0.0, math.radians(15.0))),
            (60, (0.0, 0.0, 0.0)),
        ]},
    })

    act_explain_r = create_action("explain_right", {
        "chest": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (24, (math.radians(4.0), math.radians(-3.0), math.radians(8.0))),
            (44, (math.radians(4.0), math.radians(-3.0), math.radians(8.0))),
            (60, (0.0, 0.0, 0.0)),
        ]},
        "clavicle.R": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (20, (0.0, 0.0, math.radians(-6.0))),
            (45, (0.0, 0.0, math.radians(-6.0))),
            (60, (0.0, 0.0, 0.0)),
        ]},
        "upper_arm.R": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (22, (math.radians(-15.0), math.radians(20.0), math.radians(-25.0))),
            (44, (math.radians(-15.0), math.radians(20.0), math.radians(-25.0))),
            (60, (0.0, 0.0, 0.0)),
        ]},
        "forearm.R": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (24, (math.radians(35.0), math.radians(-15.0), math.radians(20.0))),
            (44, (math.radians(35.0), math.radians(-15.0), math.radians(20.0))),
            (60, (0.0, 0.0, 0.0)),
        ]},
        "hand.R": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (24, (math.radians(15.0), 0.0, math.radians(-15.0))),
            (44, (math.radians(15.0), 0.0, math.radians(-15.0))),
            (60, (0.0, 0.0, 0.0)),
        ]},
    })

    act_point = create_action("point_at_screen", {
        "chest": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (20, (math.radians(2.0), math.radians(6.0), math.radians(-18.0))),
            (50, (math.radians(2.0), math.radians(6.0), math.radians(-18.0))),
            (72, (0.0, 0.0, 0.0)),
        ]},
        "clavicle.L": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (18, (0.0, 0.0, math.radians(12.0))),
            (50, (0.0, 0.0, math.radians(12.0))),
            (72, (0.0, 0.0, 0.0)),
        ]},
        "upper_arm.L": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (20, (math.radians(-32.0), math.radians(-40.0), math.radians(50.0))),
            (50, (math.radians(-32.0), math.radians(-40.0), math.radians(50.0))),
            (72, (0.0, 0.0, 0.0)),
        ]},
        "forearm.L": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (22, (math.radians(28.0), math.radians(25.0), math.radians(-25.0))),
            (50, (math.radians(28.0), math.radians(25.0), math.radians(-25.0))),
            (72, (0.0, 0.0, 0.0)),
        ]},
        "hand.L": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (22, (math.radians(20.0), math.radians(10.0), math.radians(25.0))),
            (50, (math.radians(20.0), math.radians(10.0), math.radians(25.0))),
            (72, (0.0, 0.0, 0.0)),
        ]},
    })

    act_think = create_action("thinking", {
        "chest": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (18, (math.radians(-4.0), math.radians(2.0), math.radians(4.0))),
            (45, (math.radians(-4.0), math.radians(2.0), math.radians(4.0))),
            (60, (0.0, 0.0, 0.0)),
        ]},
        "head": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (20, (math.radians(6.0), math.radians(-4.0), math.radians(8.0))),
            (45, (math.radians(6.0), math.radians(-4.0), math.radians(8.0))),
            (60, (0.0, 0.0, 0.0)),
        ]},
        "upper_arm.R": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (20, (math.radians(-35.0), math.radians(10.0), math.radians(-15.0))),
            (45, (math.radians(-35.0), math.radians(10.0), math.radians(-15.0))),
            (60, (0.0, 0.0, 0.0)),
        ]},
        "forearm.R": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (20, (math.radians(75.0), math.radians(-25.0), math.radians(20.0))),
            (45, (math.radians(75.0), math.radians(-25.0), math.radians(20.0))),
            (60, (0.0, 0.0, 0.0)),
        ]},
        "hand.R": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (20, (math.radians(18.0), 0.0, math.radians(-10.0))),
            (45, (math.radians(18.0), 0.0, math.radians(-10.0))),
            (60, (0.0, 0.0, 0.0)),
        ]},
    })

    act_laugh = create_action("laugh_small", {
        "chest": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (8, (math.radians(-6.0), 0.0, 0.0)),
            (14, (math.radians(-2.0), 0.0, 0.0)),
            (20, (math.radians(-6.0), 0.0, 0.0)),
            (26, (math.radians(-3.0), 0.0, 0.0)),
            (48, (0.0, 0.0, 0.0)),
        ]},
        "head": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (8, (math.radians(-8.0), 0.0, math.radians(-3.0))),
            (20, (math.radians(-6.0), 0.0, math.radians(2.0))),
            (48, (0.0, 0.0, 0.0)),
        ]},
        "clavicle.L": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (8, (0.0, 0.0, math.radians(8.0))),
            (20, (0.0, 0.0, math.radians(6.0))),
            (48, (0.0, 0.0, 0.0)),
        ]},
        "clavicle.R": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (8, (0.0, 0.0, math.radians(-8.0))),
            (20, (0.0, 0.0, math.radians(-6.0))),
            (48, (0.0, 0.0, 0.0)),
        ]},
    })

    act_nod = create_action("agreement_nod", {
        "head": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (10, (math.radians(12.0), 0.0, 0.0)),
            (18, (math.radians(-2.0), 0.0, 0.0)),
            (26, (math.radians(8.0), 0.0, 0.0)),
            (34, (math.radians(0.0), 0.0, 0.0)),
            (48, (0.0, 0.0, 0.0)),
        ]},
        "chest": {"rotation_euler": [
            (1, (0.0, 0.0, 0.0)),
            (10, (math.radians(2.5), 0.0, 0.0)),
            (26, (math.radians(1.5), 0.0, 0.0)),
            (48, (0.0, 0.0, 0.0)),
        ]},
    })

    # -------------------------------------------------------------
    # 13. 20-SECOND DEMONSTRATION TIMELINE (FRAMES 1 TO 480)
    # -------------------------------------------------------------
    scene.timeline_markers.clear()
    
    m1 = scene.timeline_markers.new(name="CUT_WIDE_INTRO", frame=1)
    m1.camera = cam_w_obj
    
    m2 = scene.timeline_markers.new(name="CUT_MEDIUM_SPEECH", frame=73)
    m2.camera = cam_m_obj
    
    m3 = scene.timeline_markers.new(name="CUT_WIDE_SCREEN", frame=265)
    m3.camera = cam_w_obj
    
    m4 = scene.timeline_markers.new(name="CUT_CLOSEUP_REACT", frame=361)
    m4.camera = cam_c_obj

    # Body Actions on NLA Track
    arm_obj.animation_data_create()
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = "PCVF_Performance"
    
    s1 = track.strips.new("Idle_Intro", 1, act_idle)
    s1.repeat = 1.2
    s1.blend_in = 0
    s1.blend_out = 8
    
    s2 = track.strips.new("Speaking_Main", 73, act_speak)
    s2.repeat = 2.0
    s2.blend_in = 8
    s2.blend_out = 8
    
    s3 = track.strips.new("Explain_Left", 169, act_explain_l)
    s3.blend_in = 8
    s3.blend_out = 8
    
    s4 = track.strips.new("Point_Screen", 265, act_point)
    s4.blend_in = 8
    s4.blend_out = 8
    
    s5 = track.strips.new("Nod_Agree", 361, act_nod)
    s5.blend_in = 8
    s5.blend_out = 8
    
    s6 = track.strips.new("Laugh_Outro", 433, act_laugh)
    s6.blend_in = 6
    s6.blend_out = 0

    # Gaze Target Animation
    gaze_master.animation_data_create()
    gaze_master.location = (0.0, -2.5, 1.28)
    gaze_master.keyframe_insert(data_path="location", frame=1)
    gaze_master.keyframe_insert(data_path="location", frame=250)
    
    gaze_master.location = (screen_x, screen_y, screen_z)
    gaze_master.keyframe_insert(data_path="location", frame=272)
    gaze_master.keyframe_insert(data_path="location", frame=345)
    
    gaze_master.location = (0.0, -1.5, 1.34)
    gaze_master.keyframe_insert(data_path="location", frame=368)
    gaze_master.keyframe_insert(data_path="location", frame=480)

    # Facial Expressions & Speech Visemes
    skeys = char_mesh_obj.data.shape_keys.key_blocks
    
    def key_sk(name, frame, val):
        sk = skeys.get(name)
        if sk:
            sk.value = val
            sk.keyframe_insert(data_path="value", frame=frame)
            
    for b in ["blink_left", "blink_right"]:
        key_sk(b, 20, 0.0)
        key_sk(b, 25, 1.0)
        key_sk(b, 30, 0.0)
        
    key_sk("smile", 70, 0.0)
    key_sk("smile", 85, 0.55)
    key_sk("smile", 150, 0.55)
    key_sk("smile", 168, 0.0)
    
    key_sk("eyebrow_raise", 85, 0.0)
    key_sk("eyebrow_raise", 100, 0.4)
    key_sk("eyebrow_raise", 125, 0.4)
    key_sk("eyebrow_raise", 140, 0.0)
    
    for b in ["blink_left", "blink_right"]:
        key_sk(b, 116, 0.0)
        key_sk(b, 120, 1.0)
        key_sk(b, 124, 0.0)

    viseme_sequence = [
        (76, "viseme_aa", 0.8),
        (82, "viseme_ee", 0.6),
        (88, "viseme_mbp", 0.9),
        (94, "viseme_oh", 0.7),
        (100, "viseme_aa", 0.85),
        (108, "viseme_fv", 0.6),
        (114, "viseme_ee", 0.75),
        (122, "viseme_oh", 0.65),
        (130, "viseme_mbp", 0.85),
        (138, "viseme_aa", 0.7),
        (146, "viseme_ee", 0.5),
        (154, "viseme_oh", 0.6),
    ]
    for f, vis, w in viseme_sequence:
        key_sk(vis, f - 2, 0.0)
        key_sk(vis, f, w)
        key_sk(vis, f + 3, 0.0)

    key_sk("amused", 170, 0.0)
    key_sk("amused", 190, 0.65)
    key_sk("amused", 240, 0.65)
    key_sk("amused", 260, 0.0)

    key_sk("surprised", 266, 0.0)
    key_sk("surprised", 280, 0.6)
    key_sk("surprised", 335, 0.6)
    key_sk("surprised", 355, 0.0)

    key_sk("concerned", 362, 0.0)
    key_sk("concerned", 375, 0.45)
    key_sk("concerned", 395, 0.0)
    
    for b in ["blink_left", "blink_right"]:
        key_sk(b, 384, 0.0)
        key_sk(b, 388, 1.0)
        key_sk(b, 392, 0.0)
        
    key_sk("smile", 398, 0.0)
    key_sk("smile", 415, 0.7)
    key_sk("smile", 475, 0.7)
    key_sk("smile", 480, 0.0)
    
    key_sk("amused", 432, 0.0)
    key_sk("amused", 445, 0.75)
    key_sk("amused", 470, 0.75)
    key_sk("amused", 480, 0.0)

    # -------------------------------------------------------------
    # 14. SAVE BLEND FILE
    # -------------------------------------------------------------
    os.makedirs(os.path.dirname(blend_filepath), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=blend_filepath)
    print(f"Successfully generated PCVF stage with Brand Assets: {blend_filepath}")
    return True

if __name__ == "__main__":
    build_pcvf_stage()
