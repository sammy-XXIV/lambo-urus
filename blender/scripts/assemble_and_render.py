"""
Master Assembly, Quality Verification & Multi-Mode Renderer for Lamborghini Urus
Usage:
  /home/antigravity/blender42/blender -b --python /home/antigravity/lamborghini_urus/scripts/assemble_and_render.py -- [mode] [cams...]
Modes:
  build          - Assemble complete scene, verify dimensions/bounds, save lamborghini_urus.blend
  preview        - Build + render fast 960x540 OIDN previews of all 8 (or selected) cameras into previews/
  final          - Build + render final 2560x1440 high-sample OIDN renders into renders/
  render_only    - Open existing lamborghini_urus.blend and render final 2560x1440 shots (optional cam filter)
"""

import os
import sys
import time
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/antigravity/lamborghini_urus/scripts"
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from config import BASE_DIR, PREV_DIR, RENDER_DIR
from materials import create_all_materials
from build_body import build_exterior_body
from build_fascias_trim import build_fascias_and_trim
from build_wheels import build_all_wheels
from build_interior import build_interior
from build_studio import build_studio_and_lighting, build_cameras, configure_cycles_render


BLEND_PATH = os.path.join(BASE_DIR, "lamborghini_urus.blend")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # Remove any default objects
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def inspect_vehicle_bounds():
    """Verify real-world scale, wheel-to-ground contact, and symmetry bounds."""
    deps = bpy.context.evaluated_depsgraph_get()
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    wheel_min_z = 1e9
    total_polys = 0
    total_objs = 0

    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        if obj.name.startswith("Studio_"):
            continue
        total_objs += 1
        eval_obj = obj.evaluated_get(deps)
        mesh = eval_obj.to_mesh()
        total_polys += len(mesh.polygons)
        mat_w = eval_obj.matrix_world
        for v in mesh.vertices:
            pw = mat_w @ v.co
            min_v.x = min(min_v.x, pw.x)
            min_v.y = min(min_v.y, pw.y)
            min_v.z = min(min_v.z, pw.z)
            max_v.x = max(max_v.x, pw.x)
            max_v.y = max(max_v.y, pw.y)
            max_v.z = max(max_v.z, pw.z)
            if obj.name.startswith("Tire_"):
                wheel_min_z = min(wheel_min_z, pw.z)
        eval_obj.to_mesh_clear()

    print("=" * 68)
    print("LAMBORGHINI URUS GEOMETRY & SCALE VERIFICATION")
    print(f"  Vehicle Mesh Objects : {total_objs}")
    print(f"  Evaluated Polygons   : {total_polys:,}")
    print(f"  Length (Y)           : {max_v.y - min_v.y:.3f} m  (target 5.112 m)  [{min_v.y:.3f} .. {max_v.y:.3f}]")
    print(f"  Width  (X, w/mirrors): {max_v.x - min_v.x:.3f} m  (target 2.181 m)  [{min_v.x:.3f} .. {max_v.x:.3f}]")
    print(f"  Height (Z)           : {max_v.z - min_v.z:.3f} m  (target 1.625 m)  [{min_v.z:.3f} .. {max_v.z:.3f}]")
    print(f"  Lowest Tire Z        : {wheel_min_z:.4f} m  (ground = 0.0000 m)")
    print("=" * 68)


def build_full_scene():
    t0 = time.time()
    clear_scene()
    mats = create_all_materials()
    build_exterior_body(mats)
    build_fascias_and_trim(mats)
    build_all_wheels(mats)
    build_interior(mats)
    build_studio_and_lighting(mats)
    cams = build_cameras()
    configure_cycles_render(res_x=2560, res_y=1440, samples=128, noise_thresh=0.015)

    # Pack all generated textures into the .blend file so it is 100% self-contained!
    try:
        bpy.ops.file.pack_all()
    except Exception as e:
        print("Warning packing files:", e)

    inspect_vehicle_bounds()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"Saved complete editable project to {BLEND_PATH} in {time.time() - t0:.1f}s")
    return cams


def render_cameras(out_dir, res_x, res_y, samples, noise_thresh, cam_filter=None):
    os.makedirs(out_dir, exist_ok=True)
    configure_cycles_render(res_x=res_x, res_y=res_y, samples=samples, noise_thresh=noise_thresh)

    cam_col = bpy.data.collections.get("06_Cameras")
    cams = sorted([o for o in cam_col.objects if o.type == 'CAMERA'], key=lambda o: o.name)
    if cam_filter:
        cams = [c for c in cams if any(f in c.name for f in cam_filter)]

    # Soft sculpted cabin fill for Interior Cockpit shot so black calfskin grain & screens pop naturally!
    cabin_light = bpy.data.objects.get("Light_Interior_CabinFill")
    base_cabin_energy = cabin_light.data.energy if cabin_light else 8.0

    for c in cams:
        t_start = time.time()
        bpy.context.scene.camera = c
        if cabin_light:
            if "07_Interior" in c.name:
                cabin_light.data.energy = 18.0
                bpy.context.scene.view_settings.exposure = -0.05
            else:
                cabin_light.data.energy = base_cabin_energy
                bpy.context.scene.view_settings.exposure = -0.22

        out_path = os.path.join(out_dir, f"{c.name}.png")
        bpy.context.scene.render.filepath = out_path
        print(f"Rendering {c.name} ({res_x}x{res_y}, {samples} samples) -> {out_path} ...", flush=True)
        bpy.ops.render.render(write_still=True)
        print(f"  Done {c.name} in {time.time() - t_start:.1f}s", flush=True)

    if cabin_light:
        cabin_light.data.energy = base_cabin_energy
    bpy.context.scene.view_settings.exposure = -0.22


if __name__ == "__main__":
    argv = sys.argv
    args = argv[argv.index("--") + 1:] if "--" in argv else ["preview"]
    mode = args[0] if len(args) > 0 else "preview"
    cam_filter = args[1:] if len(args) > 1 else None

    if mode == "build":
        build_full_scene()
    elif mode == "preview":
        build_full_scene()
        render_cameras(PREV_DIR, res_x=800, res_y=450, samples=20, noise_thresh=0.045, cam_filter=cam_filter)
    elif mode == "final":
        build_full_scene()
        render_cameras(RENDER_DIR, res_x=2560, res_y=1440, samples=36, noise_thresh=0.028, cam_filter=cam_filter)
    elif mode == "render_only":
        bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
        render_cameras(RENDER_DIR, res_x=2560, res_y=1440, samples=36, noise_thresh=0.028, cam_filter=cam_filter)
    else:
        print(f"Unknown mode: {mode}")
