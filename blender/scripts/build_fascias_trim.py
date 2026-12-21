"""
Stage 3 (Pass 2 Upgraded): Front & Rear Fascias, Lights, 3D Honeycomb Grilles, Spoilers, Diffuser, Exhausts & Emblems
Pass 2 Fixes:
  - Eliminated triangular protruding flap under headlight on Body_Front_NoseBridge!
  - Positioned Nose Lamborghini Golden Bull Crest proudly on sculpted gold bezel above nose crease!
  - Added crisp gloss-black lower intake bezel surrounding the 3D honeycomb mesh!
  - Made Headlight Y-DRL bolder, crisper, and fully visible in its recessed dark smoked optical housing!
  - Refined Side Fender Vents to be sleek, flush-contoured & aerodynamic!
  - FIXED Rear Taillight Bar solidify direction so glowing crimson Y-LEDs & 3D Chrome LAMBORGHINI letters shine proudly!
  - FIXED Rear License Plate horizontal UV orientation so "U R U S" reads cleanly left-to-right!
  - Curved Rear Lip Spoiler & Rear Bumper corners seamlessly into the rear haunches (zero gap, zero vertical fin)!
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix
from config import (
    PROFILE_CENTER_Z, PROFILE_BELTLINE_Z, PROFILE_BELTLINE_X,
    PROFILE_LOWER_X, PROFILE_SILL_Z,
    interp_curve, body_surface_point,
    get_or_create_collection, create_mesh_object, build_loft_grid,
    add_mirror, add_subsurf, add_solidify, add_bevel, assign_mat, set_smooth
)


def _create_uv_quad(name, pts, col, mat, uvs=None):
    bm = bmesh.new()
    vs = [bm.verts.new(Vector(p)) for p in pts]
    f = bm.faces.new(tuple(vs))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    if uvs is None:
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_object(name, bm, col, mat=mat, smooth=False)


def _build_3d_hex_honeycomb(name, x_min, x_max, z_min, z_max, y_func, col, mat,
                            cell_r=0.022, wall=0.0045, depth=0.026, y_dir=-1.0):
    bm = bmesh.new()
    dx = cell_r * 1.5
    dy = cell_r * math.sqrt(3.0)
    r_out = cell_r
    r_in = max(0.004, cell_r - wall)

    nx = int((x_max - x_min) / dx) + 2
    nz = int((z_max - z_min) / dy) + 2

    for ix in range(nx):
        cx = x_min + ix * dx
        for iz in range(nz):
            cz = z_min + iz * dy + (0.5 * dy if (ix % 2 == 1) else 0.0)
            if cx < x_min - 0.005 or cx > x_max + 0.005 or cz < z_min - 0.005 or cz > z_max + 0.005:
                continue
            v_fo, v_fi, v_bo, v_bi = [], [], [], []
            for k in range(6):
                ang = math.radians(60 * k)
                ca, sa = math.cos(ang), math.sin(ang)
                px_o = max(x_min, min(x_max, cx + r_out * ca))
                pz_o = max(z_min, min(z_max, cz + r_out * sa))
                px_i = max(x_min, min(x_max, cx + r_in * ca))
                pz_i = max(z_min, min(z_max, cz + r_in * sa))
                yo = y_func(px_o, pz_o)
                yi = y_func(px_i, pz_i)
                v_fo.append(bm.verts.new(Vector((px_o, yo, pz_o))))
                v_fi.append(bm.verts.new(Vector((px_i, yi, pz_i))))
                v_bo.append(bm.verts.new(Vector((px_o, yo + y_dir * depth, pz_o))))
                v_bi.append(bm.verts.new(Vector((px_i, yi + y_dir * depth, pz_i))))
            for k in range(6):
                nk = (k + 1) % 6
                try:
                    bm.faces.new((v_fo[k], v_fo[nk], v_fi[nk], v_fi[k]))
                    bm.faces.new((v_fi[k], v_fi[nk], v_bi[nk], v_bi[k]))
                except ValueError:
                    pass

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_object(name, bm, col, mat=mat, smooth=False)


def _front_y_curve(x, z):
    ax = abs(x)
    t_x = min(1.0, ax / 0.94)
    y_nose = 2.556 - 0.255 * (t_x ** 1.75)
    if z < 0.28:
        y_z = 0.008
    elif z < 0.56:
        y_z = -0.026 * math.sin(((z - 0.28) / 0.28) * math.pi)
    elif z < 0.72:
        y_z = 0.014 * math.sin(((z - 0.56) / 0.16) * math.pi)
    else:
        y_z = -0.090 * ((z - 0.72) / 0.16)
    return y_nose + y_z


def build_front_fascia(col, mats):
    """Seamless Aggressive Urus Front Fascia with zero headlight notch, crisp grille bezel, & proud bull crest."""
    objs = []

    # 1. Unified Painted Upper Nose Bridge (smoothly sweeps beneath headlights without any protruding triangle!)
    u_vals = [0.0, 0.12, 0.25, 0.38, 0.54, 0.70, 0.85, 1.0]
    z_nose_rows = [0.555, 0.605, 0.655, 0.695, 0.735, 0.768]
    nose_grid = []
    for r_i, zr in enumerate(z_nose_rows):
        row = []
        for u in u_vals:
            px = u * 0.915
            py = _front_y_curve(px, zr)
            # Smoothly dip the outer upper edge under the headlight silhouette (hl_bot = 0.725 + 0.105*u_hl)!
            pz = zr
            if u > 0.38:
                u_hl = (u - 0.38) / 0.62
                hl_bot = 0.720 + 0.102 * (u_hl ** 1.15)
                # Keep upper nose rows gracefully following the exact lower rim of the swept headlight!
                t_top = r_i / (len(z_nose_rows) - 1)
                pz = 0.555 + (hl_bot - 0.555) * t_top
                py = _front_y_curve(px, pz)
            row.append((px, py, pz))
        nose_grid.append(row)
    nose_grid.insert(0, [(x, y - 0.035, z - 0.008) for (x, y, z) in nose_grid[0]])
    nose_grid.append([(x, y - 0.035, z - 0.008) for (x, y, z) in nose_grid[-1]])
    nose_obj = build_loft_grid("Body_Front_NoseBridge", nose_grid, col, mat=mats['paint'],
                               creased_rows=[1, 3, len(nose_grid) - 2], crease_val=0.82)
    add_mirror(nose_obj, 'X', use_clip=True)
    add_subsurf(nose_obj, levels=2, render_levels=2)
    objs.append(nose_obj)

    # 2. Painted Outer Bumper Cheeks (connects seamlessly to front fender & lower headlight corner with zero ridge!)
    cheek_z = [0.220, 0.30, 0.40, 0.50, 0.565, 0.65, 0.785]
    cheek_grid = []
    for cz in cheek_z:
        t_z = (cz - 0.220) / (0.785 - 0.220)
        x_in = 0.775 - 0.025 * math.sin(t_z * math.pi)
        x_out = 0.915 + 0.032 * math.sin(t_z * math.pi)
        # Smoothly tuck cheek slightly rearward above z=0.56 so NoseBridge flows continuously across the front!
        recess = 0.018 * max(0.0, (cz - 0.55) / 0.24)
        y_in = _front_y_curve(x_in, min(0.68, cz)) - recess
        y_mid = _front_y_curve(x_out, min(0.68, cz)) - 0.022 - recess * 0.5
        y_back = 1.94 + 0.24 * t_z
        row = [
            (x_in - 0.015, y_in - 0.065, cz),
            (x_in,         y_in,         cz),
            (x_out - 0.015, y_mid,       cz),
            (x_out + 0.018, y_back,      cz),
        ]
        cheek_grid.append(row)
    cheek_obj = build_loft_grid("Body_Front_BumperCheeks", cheek_grid, col, mat=mats['paint'],
                                creased_cols=[1, 2], crease_val=0.80)
    add_mirror(cheek_obj, 'X', use_clip=False)
    add_subsurf(cheek_obj, levels=2, render_levels=2)
    objs.append(cheek_obj)

    # 3. Gloss-Black Front Grille Perimeter Bezel & Deep Radiator / Intercooler Core
    brow_grid = []
    for u in [0.0, 0.20, 0.42, 0.66, 0.86, 1.0]:
        px = u * 0.79
        py = _front_y_curve(px, 0.555)
        brow_grid.append([
            (px, py - 0.065, 0.542),
            (px, py + 0.002, 0.545),
            (px, py + 0.002, 0.562),
            (px, py - 0.065, 0.562),
        ])
    brow = build_loft_grid("Trim_Front_GrilleUpperBezel", brow_grid, col, mat=mats['gloss_black'], close_v=True)
    add_mirror(brow, 'X', use_clip=True)
    objs.append(brow)

    rad_grid = [[(u * 0.80, _front_y_curve(u * 0.80, z) - 0.11, z) for u in [0.0, 0.25, 0.50, 0.75, 1.0]]
                for z in [0.22, 0.32, 0.44, 0.57, 0.64]]
    rad_back = build_loft_grid("Chassis_Front_IntakeBacking", rad_grid, col, mat=mats['underbody'])
    add_mirror(rad_back, 'X', use_clip=True)
    objs.append(rad_back)

    bm_ic = bmesh.new()
    for iz in range(14):
        fz = 0.25 + iz * 0.022
        ret = bmesh.ops.create_cube(bm_ic, size=1.0)
        bmesh.ops.scale(bm_ic, vec=(1.42, 0.035, 0.006), verts=ret['verts'])
        bmesh.ops.translate(bm_ic, vec=(0.0, 2.34, fz), verts=ret['verts'])
    bmesh.ops.recalc_face_normals(bm_ic, faces=bm_ic.faces)
    objs.append(create_mesh_object("Chassis_Front_IntercoolerFins", bm_ic, col, mat=mats['satin_black'], smooth=False))

    # 4. REAL 3D EXTRUDED HEXAGONAL HONEYCOMB GRILLE MESH
    hc_right = _build_3d_hex_honeycomb(
        "Grille_Front_Honeycomb", x_min=0.0, x_max=0.775, z_min=0.232, z_max=0.555,
        y_func=lambda x, z: _front_y_curve(x, z) - 0.030, col=col, mat=mats['satin_black'],
        cell_r=0.023, wall=0.0048, depth=0.028, y_dir=-1.0
    )
    add_mirror(hc_right, 'X', use_clip=False)
    objs.append(hc_right)

    # 5. SIGNATURE FLOATING Y-SHAPED FRONT BUMPER STRAKES
    def _build_curved_bar(name, pts_3d, thick_y, thick_z, mat_use, mirror=True):
        grid = []
        for (px, py, pz) in pts_3d:
            grid.append([
                (px, py - thick_y, pz - thick_z * 0.5),
                (px, py + thick_y * 0.5, pz - thick_z * 0.4),
                (px, py + thick_y * 0.5, pz + thick_z * 0.4),
                (px, py - thick_y, pz + thick_z * 0.5),
            ])
        o = build_loft_grid(name, grid, col, mat=mat_use, close_v=True, creased_cols=[1, 2], crease_val=0.88)
        if mirror:
            add_mirror(o, 'X', use_clip=False)
        add_subsurf(o, levels=1, render_levels=2)
        return o

    stem_pts = [(x, _front_y_curve(x, 0.405) + 0.006, 0.405 - 0.015 * ((x - 0.36) / 0.35))
                for x in [0.33, 0.40, 0.48, 0.56, 0.64]]
    objs.append(_build_curved_bar("Trim_Front_YStrake_Stem", stem_pts, 0.045, 0.036, mats['paint']))

    up_arm = [
        (0.62, _front_y_curve(0.62, 0.400) + 0.006, 0.400),
        (0.70, _front_y_curve(0.70, 0.455) + 0.006, 0.455),
        (0.79, _front_y_curve(0.79, 0.515) + 0.002, 0.515),
    ]
    objs.append(_build_curved_bar("Trim_Front_YStrake_UpperArm", up_arm, 0.042, 0.032, mats['paint']))

    lo_arm = [
        (0.62, _front_y_curve(0.62, 0.395) + 0.006, 0.395),
        (0.70, _front_y_curve(0.70, 0.325) + 0.006, 0.325),
        (0.78, _front_y_curve(0.78, 0.255) + 0.002, 0.255),
    ]
    objs.append(_build_curved_bar("Trim_Front_YStrake_LowerArm", lo_arm, 0.042, 0.032, mats['paint']))

    div_pts = [
        (0.37, _front_y_curve(0.37, 0.232) + 0.005, 0.232),
        (0.34, _front_y_curve(0.34, 0.395) + 0.008, 0.395),
        (0.39, _front_y_curve(0.39, 0.555) + 0.005, 0.555),
    ]
    objs.append(_build_curved_bar("Trim_Front_IntakeDividers", div_pts, 0.040, 0.034, mats['gloss_black']))

    ctr_bar = [(x, _front_y_curve(x, 0.405) - 0.004, 0.405) for x in [0.0, 0.12, 0.24, 0.35]]
    objs.append(_build_curved_bar("Trim_Front_CenterBlade", ctr_bar, 0.032, 0.026, mats['gloss_black'], mirror=True))

    bm_rd = bmesh.new()
    ret = bmesh.ops.create_uvsphere(bm_rd, u_segments=20, v_segments=12, radius=0.042)
    bmesh.ops.scale(bm_rd, vec=(1.0, 0.45, 1.0), verts=ret['verts'])
    bmesh.ops.translate(bm_rd, vec=(0.24, _front_y_curve(0.24, 0.405) - 0.012, 0.405), verts=ret['verts'])
    radar = create_mesh_object("Trim_Front_RadarDomes", bm_rd, col, mat=mats['gloss_black'], smooth=True)
    add_mirror(radar, 'X', use_clip=False)
    objs.append(radar)

    # 6. Sculpted Carbon-Fiber Front Splitter Lip
    sp_grid = []
    for u in [0.0, 0.14, 0.30, 0.48, 0.66, 0.82, 0.94, 1.0]:
        px = u * 0.935
        py = _front_y_curve(px, 0.225) + 0.028 * (1.0 - 0.4 * u)
        pz = 0.212 + 0.016 * (1.0 - min(1.0, u / 0.32)) if u < 0.32 else 0.205
        sp_grid.append([
            (px, py - 0.140, pz - 0.006), (px, py + 0.012, pz - 0.004),
            (px, py + 0.016, pz + 0.026), (px, py - 0.080, pz + 0.036),
        ])
    splitter = build_loft_grid("Trim_Front_Splitter_Carbon", sp_grid, col, mat=mats['carbon'],
                               close_v=True, creased_cols=[1, 2], crease_val=0.90)
    add_mirror(splitter, 'X', use_clip=True)
    add_subsurf(splitter, levels=1, render_levels=2)
    objs.append(splitter)

    # 7. UPRIGHT Proudly Mounted Lamborghini Golden Bull Nose Crest Emblem!
    # In local XZ plane facing +Y: rotate around X by +32 deg so top (+Z) leans smoothly back with the nose slope!
    cx, cy, cz = 0.0, _front_y_curve(0.0, 0.715) + 0.012, 0.715
    rot_m = Matrix.Rotation(math.radians(34.0), 4, 'X')
    hw, hh = 0.036, 0.042
    # Gold shield base bezel (flat top at +hh, pointed shield tip at -hh!)
    bm_bz = bmesh.new()
    bz_pts = [
        Vector((-hw * 1.08, -0.004,  hh * 1.05)),
        Vector(( hw * 1.08, -0.004,  hh * 1.05)),
        Vector(( hw * 0.92, -0.004, -hh * 0.30)),
        Vector(( 0.0,       -0.004, -hh * 1.12)),
        Vector((-hw * 0.92, -0.004, -hh * 0.30)),
    ]
    vs_b = [bm_bz.verts.new(Vector((cx, cy, cz)) + (rot_m @ p)) for p in bz_pts]
    bm_bz.faces.new(tuple(vs_b))
    bmesh.ops.recalc_face_normals(bm_bz, faces=bm_bz.faces)
    bez = create_mesh_object("Badge_Nose_CrestBezel", bm_bz, col, mat=mats['gold'], smooth=False)
    add_solidify(bez, thickness=0.006, offset=1.0)
    objs.append(bez)

    # UV-mapped bull crest cleanly proud (+0.006 in local Y) in front of the gold shield bezel!
    local_pts = [
        Vector((+hw, 0.006, -hh)), Vector((-hw, 0.006, -hh)),
        Vector((-hw, 0.006, +hh)), Vector((+hw, 0.006, +hh)),
    ]
    world_pts = [Vector((cx, cy, cz)) + (rot_m @ p) for p in local_pts]
    crest = _create_uv_quad("Badge_Nose_Crest", world_pts, col, mats['lambo_crest'],
                            uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    objs.append(crest)

    return objs


def build_headlights(col, mats):
    """
    Ultra-Detailed Swept Lamborghini Urus Multi-Element LED Headlights:
      - Recessed Gloss-Black Smoked Optical Housing with Crisp Perimeter Bezel
      - Bold Blazing Horizontal Y-Shaped White-Blue LED DRL Light Pipe
      - Dual Matrix Bi-LED Projectors in Brushed Chrome Rings
      - Flush Crystal-Clear Curved Polycarbonate Outer Lens
    """
    objs = []

    def hl_pt(u, v, depth_off=0.0):
        x = 0.36 + 0.54 * u
        y_front = _front_y_curve(x, 0.76) - 0.018 * (u ** 1.35)
        h_env = math.sin(math.pi * max(0.06, min(0.94, u))) ** 0.50
        z_bot = 0.722 + 0.100 * (u ** 1.15)
        z_top = z_bot + 0.048 + 0.062 * h_env
        z = z_bot + (z_top - z_bot) * v
        y = y_front - 0.060 * v + depth_off
        return (x, y, z)

    u_steps = [0.0, 0.15, 0.32, 0.52, 0.72, 0.88, 1.0]
    v_steps = [0.0, 0.30, 0.65, 1.0]

    # 1. Deep Recessed Gloss-Black Optical Bucket Housing
    bucket_grid = []
    for u in u_steps:
        row = []
        for v in v_steps:
            d = -0.095 * math.sin(math.pi * max(0.05, min(0.95, u))) * math.sin(math.pi * max(0.05, min(0.95, v))) - 0.008
            row.append(hl_pt(u, v, depth_off=d))
        bucket_grid.append(row)
    bucket = build_loft_grid("Headlight_Housing_Bucket", bucket_grid, col, mat=mats['gloss_black'])
    add_mirror(bucket, 'X', use_clip=False)
    add_subsurf(bucket, levels=1, render_levels=2)
    objs.append(bucket)

    # Crisp Gloss-Black Outer Perimeter Gasket Ring around Headlight Cutout
    bm_g = bmesh.new()
    perim = [hl_pt(u, 0.0, 0.008) for u in u_steps] + [hl_pt(1.0, v, 0.008) for v in v_steps[1:]] + \
            [hl_pt(u, 1.0, 0.008) for u in reversed(u_steps[:-1])] + [hl_pt(0.0, v, 0.008) for v in reversed(v_steps[1:-1])]
    n_p = len(perim)
    v_f = [bm_g.verts.new(Vector(p)) for p in perim]
    v_b = [bm_g.verts.new(Vector((p[0], p[1] - 0.025, p[2]))) for p in perim]
    for i in range(n_p):
        ni = (i + 1) % n_p
        bm_g.faces.new((v_f[i], v_f[ni], v_b[ni], v_b[i]))
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
    gasket = create_mesh_object("Headlight_Perimeter_Bezel", bm_g, col, mat=mats['gloss_black'], smooth=True)
    add_mirror(gasket, 'X', use_clip=False)
    add_solidify(gasket, thickness=0.009, offset=0.0)
    objs.append(gasket)

    # 2. Bold Blazing Horizontal Y-Shaped White-Blue LED DRL Light Pipe!
    def _build_led_tube(name, pts_3d, r=0.0115, mat_use=mats['led_drl']):
        bm = bmesh.new()
        rings = []
        n_seg = 12
        for idx, pt in enumerate(pts_3d):
            p = Vector(pt)
            tang = (Vector(pts_3d[idx + 1]) - p).normalized() if idx < len(pts_3d) - 1 else (p - Vector(pts_3d[idx - 1])).normalized()
            side = tang.cross(Vector((0, 0, 1))).normalized()
            if side.length < 1e-4:
                side = Vector((1, 0, 0))
            n_up = side.cross(tang).normalized()
            rings.append([bm.verts.new(p + side * (r * math.cos(2 * math.pi * k / n_seg)) + n_up * (r * 0.78 * math.sin(2 * math.pi * k / n_seg))) for k in range(n_seg)])
        for i in range(len(rings) - 1):
            for k in range(n_seg):
                nk = (k + 1) % n_seg
                bm.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
        bm.faces.new(tuple(reversed(rings[0]))); bm.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        o = create_mesh_object(name, bm, col, mat=mat_use, smooth=True)
        add_mirror(o, 'X', use_clip=False)
        return o

    drl_stem = [hl_pt(u, 0.36, depth_off=-0.010) for u in [0.05, 0.18, 0.32, 0.45, 0.56]]
    drl_up = [hl_pt(0.54, 0.38, -0.010), hl_pt(0.68, 0.62, -0.012), hl_pt(0.84, 0.84, -0.014), hl_pt(0.95, 0.92, -0.014)]
    drl_lo = [hl_pt(0.54, 0.34, -0.010), hl_pt(0.68, 0.20, -0.008), hl_pt(0.84, 0.12, -0.008), hl_pt(0.95, 0.14, -0.010)]
    objs.append(_build_led_tube("Headlight_LED_Y_Stem", drl_stem, r=0.0115))
    objs.append(_build_led_tube("Headlight_LED_Y_UpperBranch", drl_up, r=0.0100))
    objs.append(_build_led_tube("Headlight_LED_Y_LowerBranch", drl_lo, r=0.0100))

    # 3. Dual Matrix Bi-LED Projectors + Chrome Optical Bezels
    bm_bez = bmesh.new()
    bm_proj = bmesh.new()
    for pu, pv, rad in [(0.25, 0.68, 0.025), (0.47, 0.68, 0.027), (0.76, 0.50, 0.022)]:
        px, py, pz = hl_pt(pu, pv, depth_off=-0.032)
        ret_b = bmesh.ops.create_cone(bm_bez, cap_ends=False, cap_tris=False, segments=18,
                                      radius1=rad + 0.004, radius2=rad + 0.007, depth=0.036)
        bmesh.ops.rotate(bm_bez, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'), verts=ret_b['verts'])
        bmesh.ops.rotate(bm_bez, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-18 * pu), 3, 'Z'), verts=ret_b['verts'])
        bmesh.ops.translate(bm_bez, vec=(px, py, pz), verts=ret_b['verts'])

        ret_p = bmesh.ops.create_uvsphere(bm_proj, u_segments=16, v_segments=10, radius=rad * 0.78)
        bmesh.ops.scale(bm_proj, vec=(1.0, 0.45, 1.0), verts=ret_p['verts'])
        bmesh.ops.translate(bm_proj, vec=(px, py + 0.008, pz), verts=ret_p['verts'])

    bmesh.ops.recalc_face_normals(bm_bez, faces=bm_bez.faces)
    bez_obj = create_mesh_object("Headlight_Projector_Bezels", bm_bez, col, mat=mats['chrome'], smooth=True)
    add_mirror(bez_obj, 'X', use_clip=False)
    objs.append(bez_obj)

    bmesh.ops.recalc_face_normals(bm_proj, faces=bm_proj.faces)
    proj_obj = create_mesh_object("Headlight_Projector_LEDs", bm_proj, col, mat=mats['led_projector'], smooth=True)
    add_mirror(proj_obj, 'X', use_clip=False)
    objs.append(proj_obj)

    # 4. Flush Curved Crystal-Clear Polycarbonate Outer Lens
    lens_grid = [[hl_pt(u, v, depth_off=0.012) for v in v_steps] for u in u_steps]
    lens = build_loft_grid("Headlight_Outer_Lens", lens_grid, col, mat=mats['glass_headlight'])
    add_mirror(lens, 'X', use_clip=False)
    add_subsurf(lens, levels=2, render_levels=2)
    objs.append(lens)

    return objs


def build_side_vents(col, mats):
    """Sleek, flush-contoured Front Fender Side Air Vent with slim aero blade & Italian Tricolor URUS badge."""
    objs = []
    y0, y1 = 0.905, 1.035
    z0, z1 = 0.835, 0.900
    x_mid, _, _ = body_surface_point((y0 + y1) * 0.5, 0.68)

    bm = bmesh.new()
    # Sleek low-profile black recessed surround hugging fender contour
    ret = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.014, y1 - y0, z1 - z0), verts=ret['verts'])
    bmesh.ops.translate(bm, vec=(x_mid + 0.002, (y0 + y1) * 0.5, (z0 + z1) * 0.5), verts=ret['verts'])
    # Slim swept horizontal trim fin
    ret_f = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.020, (y1 - y0) * 1.08, 0.014), verts=ret_f['verts'])
    bmesh.ops.translate(bm, vec=(x_mid + 0.006, (y0 + y1) * 0.5 - 0.010, (z0 + z1) * 0.5), verts=ret_f['verts'])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    vent = create_mesh_object("Trim_SideFender_Vents", bm, col, mat=mats['gloss_black'], smooth=True)
    add_mirror(vent, 'X', use_clip=False)
    add_bevel(vent, width=0.0025, segments=2)
    objs.append(vent)

    for side in [1.0, -1.0]:
        xm = (x_mid + 0.017) * side
        pts = [
            (xm, y0 + 0.008, (z0 + z1) * 0.5 - 0.009),
            (xm, y1 - 0.014, (z0 + z1) * 0.5 - 0.009),
            (xm, y1 - 0.014, (z0 + z1) * 0.5 + 0.009),
            (xm, y0 + 0.008, (z0 + z1) * 0.5 + 0.009),
        ]
        if side < 0:
            pts = [pts[1], pts[0], pts[3], pts[2]]
        objs.append(_create_uv_quad(f"Badge_SideVent_{'R' if side > 0 else 'L'}", pts, col, mats['side_vent_badge']))

    return objs


def build_rear_fascia(col, mats):
    """
    Upgraded Signature Lamborghini Urus Rear Fascia:
      - Blazing Crimson Y-Shaped LED Taillights + 3D Chrome LAMBORGHINI Wordmark clearly proud of gloss-black center strip!
      - Properly oriented left-to-right "U R U S" show license plate!
      - Smooth curved rear lip spoiler & seamless rear bumper-to-quarter wrap!
    """
    objs = []

    def rear_y_curve(x, z):
        ax = abs(x)
        t_x = min(1.0, ax / 0.94)
        y_base = -2.556 + 0.220 * (t_x ** 1.9)
        if z > 1.00:
            y_base += 0.075 * ((z - 1.00) / 0.20)
        elif z < 0.45:
            y_base += 0.04 * ((0.45 - z) / 0.22)
        return y_base

    # 1. Upper Rear Roof Spoiler + Gloss-Black Side Glass Aero Blades
    sp_grid = []
    for u in [0.0, 0.22, 0.45, 0.70, 0.90, 1.0]:
        px = u * 0.64
        py_f = -1.94 + 0.04 * (u ** 1.6)
        py_b = -2.18 + 0.07 * (u ** 1.6)
        pz_t = 1.535 - 0.032 * (u ** 1.7)
        sp_grid.append([
            (px, py_f, pz_t - 0.036), (px, py_b, pz_t - 0.014),
            (px, py_b - 0.010, pz_t + 0.008), (px, py_f, pz_t + 0.006),
        ])
    roof_sp = build_loft_grid("Body_Rear_RoofSpoiler", sp_grid, col, mat=mats['paint'],
                              close_v=True, creased_cols=[1, 2], crease_val=0.85)
    add_mirror(roof_sp, 'X', use_clip=True)
    add_subsurf(roof_sp, levels=2, render_levels=2)
    objs.append(roof_sp)

    bm_sf = bmesh.new()
    sf_pts = [
        (0.61, -2.02, 1.495), (0.63, -2.14, 1.480),
        (0.71, -2.38, 1.210), (0.69, -2.30, 1.220)
    ]
    vl = [bm_sf.verts.new(Vector((p[0] - 0.012, p[1], p[2]))) for p in sf_pts]
    vr = [bm_sf.verts.new(Vector((p[0] + 0.012, p[1], p[2]))) for p in sf_pts]
    for i in range(4):
        ni = (i + 1) % 4
        bm_sf.faces.new((vl[i], vl[ni], vr[ni], vr[i]))
    bm_sf.faces.new(tuple(vl)); bm_sf.faces.new(tuple(reversed(vr)))
    bmesh.ops.recalc_face_normals(bm_sf, faces=bm_sf.faces)
    side_fins = create_mesh_object("Trim_Rear_GlassAeroFins", bm_sf, col, mat=mats['gloss_black'], smooth=True)
    add_mirror(side_fins, 'X', use_clip=False)
    add_bevel(side_fins, width=0.003, segments=2)
    objs.append(side_fins)

    # 2. Integrated Curved Carbon Ducktail Lip Spoiler (hugs rear tailgate deck cleanly!)
    lip_grid = []
    for u in [0.0, 0.25, 0.52, 0.78, 1.0]:
        px = u * 0.72
        py = -2.385 + 0.090 * (u ** 1.8)
        pz = 1.192 - 0.032 * (u ** 1.6)
        lip_grid.append([
            (px, py + 0.028, pz - 0.012), (px, py - 0.042, pz + 0.014),
            (px, py - 0.035, pz + 0.028), (px, py + 0.032, pz + 0.004),
        ])
    lip_sp = build_loft_grid("Trim_Rear_LipSpoiler_Carbon", lip_grid, col, mat=mats['carbon'],
                             close_v=True, creased_cols=[1, 2], crease_val=0.88)
    add_mirror(lip_sp, 'X', use_clip=True)
    add_subsurf(lip_sp, levels=1, render_levels=2)
    objs.append(lip_sp)

    # 3. Full-Width Gloss-Black Taillight Bar (Explicitly recessed +Y inward so LEDs & Letters sit PROUD in front!)
    tl_grid = []
    for z in [0.955, 0.990, 1.035, 1.078]:
        row = [(u * 0.875, rear_y_curve(u * 0.875, z) + 0.018, z) for u in [0.0, 0.16, 0.34, 0.52, 0.70, 0.86, 1.0]]
        tl_grid.append(row)
    # Build explicit closed thick box extending INWARD (+Y) so nothing ever pokes outward toward -Y!
    bm_tl = bmesh.new()
    nrows, ncols = len(tl_grid), len(tl_grid[0])
    vf = [[bm_tl.verts.new(Vector(p)) for p in r] for r in tl_grid]
    vb = [[bm_tl.verts.new(Vector((p[0], p[1] + 0.045, p[2]))) for p in r] for r in tl_grid]
    for r in range(nrows - 1):
        for c in range(ncols - 1):
            bm_tl.faces.new((vf[r][c], vf[r][c + 1], vf[r + 1][c + 1], vf[r + 1][c]))
            bm_tl.faces.new((vb[r][c + 1], vb[r][c], vb[r + 1][c], vb[r + 1][c + 1]))
    for c in range(ncols - 1):
        bm_tl.faces.new((vf[0][c + 1], vf[0][c], vb[0][c], vb[0][c + 1]))
        bm_tl.faces.new((vf[-1][c], vf[-1][c + 1], vb[-1][c + 1], vb[-1][c]))
    bmesh.ops.recalc_face_normals(bm_tl, faces=bm_tl.faces)
    tl_bar = create_mesh_object("Trim_Rear_TaillightBar", bm_tl, col, mat=mats['gloss_black'], smooth=True)
    add_mirror(tl_bar, 'X', use_clip=True)
    objs.append(tl_bar)

    # Blazing Crimson Y-Shaped LED Taillights (clearly proud of gloss-black backing at rear_y_curve + 0.002!)
    def _build_tail_bar(name, pts, r=0.011):
        bm = bmesh.new()
        rings = []
        for idx, pt in enumerate(pts):
            p = Vector(pt)
            tang = (Vector(pts[idx + 1]) - p).normalized() if idx < len(pts) - 1 else (p - Vector(pts[idx - 1])).normalized()
            side = tang.cross(Vector((0, 0, 1))).normalized()
            if side.length < 1e-4:
                side = Vector((0, 1, 0))
            nup = side.cross(tang).normalized()
            rings.append([bm.verts.new(p + side * (r * math.cos(2 * math.pi * k / 12)) + nup * (r * math.sin(2 * math.pi * k / 12))) for k in range(12)])
        for i in range(len(rings) - 1):
            for k in range(12):
                nk = (k + 1) % 12
                bm.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
        bm.faces.new(tuple(reversed(rings[0]))); bm.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        o = create_mesh_object(name, bm, col, mat=mats['led_tail'], smooth=True)
        add_mirror(o, 'X', use_clip=False)
        return o

    t_stem = [(x, rear_y_curve(x, 1.018) + 0.003, 1.018) for x in [0.34, 0.45, 0.56, 0.67]]
    t_up = [(0.66, rear_y_curve(0.66, 1.020) + 0.003, 1.020),
            (0.76, rear_y_curve(0.76, 1.052) + 0.003, 1.052),
            (0.85, rear_y_curve(0.85, 1.064) + 0.003, 1.064)]
    t_lo = [(0.66, rear_y_curve(0.66, 1.014) + 0.003, 1.014),
            (0.76, rear_y_curve(0.76, 0.984) + 0.003, 0.984),
            (0.85, rear_y_curve(0.85, 0.974) + 0.003, 0.974)]
    t_center = [(x, rear_y_curve(x, 0.974) + 0.005, 0.974) for x in [0.0, 0.12, 0.24, 0.36]]
    objs.append(_build_tail_bar("Taillight_LED_Y_Stem", t_stem, r=0.0125))
    objs.append(_build_tail_bar("Taillight_LED_Y_Upper", t_up, r=0.0105))
    objs.append(_build_tail_bar("Taillight_LED_Y_Lower", t_lo, r=0.0105))
    objs.append(_build_tail_bar("Taillight_LED_CenterBlade", t_center, r=0.0065))

    # Flush Subtle Smoked-Red Outer Taillight Lenses (standing cleanly outside LEDs at rear_y_curve - 0.012!)
    lens_g = [[(x, rear_y_curve(x, z) - 0.012, z) for x in [0.32, 0.50, 0.68, 0.875]] for z in [0.958, 1.018, 1.076]]
    t_lens = build_loft_grid("Taillight_Smoked_Lens", lens_g, col, mat=mats['glass_taillight'])
    add_mirror(t_lens, 'X', use_clip=False)
    add_subsurf(t_lens, levels=1, render_levels=2)
    objs.append(t_lens)

    # 3D Brushed-Silver Spaced "L A M B O R G H I N I" Wordmark PROUDLY mounted on center gloss-black strip!
    txt_curve = bpy.data.curves.new(name="Badge_Rear_LAMBORGHINI_Curve", type='FONT')
    txt_curve.body = "LAMBORGHINI"
    txt_curve.align_x = 'CENTER'
    txt_curve.align_y = 'CENTER'
    txt_curve.size = 0.044
    txt_curve.space_character = 1.65
    txt_curve.extrude = 0.004
    txt_curve.bevel_depth = 0.0008
    txt_curve.bevel_resolution = 2
    txt_obj = bpy.data.objects.new("Badge_Rear_LAMBORGHINI", txt_curve)
    col.objects.link(txt_obj)
    txt_obj.location = (0.0, rear_y_curve(0.0, 1.028) - 0.004, 1.028)
    txt_obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    txt_obj.data.materials.append(mats['brushed_alu'])
    objs.append(txt_obj)

    # 4. Sculpted Angular Rear Bumper (smooth liquid reflections + organic wrap into rear haunch!)
    rb_z = [0.440, 0.540, 0.660, 0.780, 0.880, 0.960]
    rb_grid = []
    for rz in rb_z:
        row = []
        for u in [0.0, 0.14, 0.28, 0.44, 0.62, 0.78, 0.90, 1.0]:
            px = u * 0.968
            py = rear_y_curve(px, rz)
            # Clean shallow crisp horizontal crease below taillight & smooth gentle wrap around outer corner!
            if rz <= 0.48:
                py += 0.024
            if u > 0.78:
                t_wrap = (u - 0.78) / 0.22
                py += 0.068 * (t_wrap ** 1.6)
            row.append((px, py, rz))
        rb_grid.append(row)
    rb_obj = build_loft_grid("Body_Rear_Bumper", rb_grid, col, mat=mats['paint'],
                             creased_rows=[0, 1, 5], crease_val=0.80)
    add_mirror(rb_obj, 'X', use_clip=True)
    add_subsurf(rb_obj, levels=2, render_levels=2)
    objs.append(rb_obj)

    # Clean Left-to-Right "U R U S" Show License Plate in thin gloss-black bezel frame
    pw, ph = 0.255, 0.062
    py_p = rear_y_curve(0.0, 0.69) - 0.012
    plate_pts = [
        (-pw, py_p, 0.69 - ph),
        ( pw, py_p, 0.69 - ph),
        ( pw, py_p, 0.69 + ph),
        (-pw, py_p, 0.69 + ph),
    ]
    plate = _create_uv_quad("Plate_Rear_URUS", plate_pts, col, mats['license_plate'])
    add_solidify(plate, thickness=0.008, offset=-1.0)
    objs.append(plate)

    # Dark Backing Cavity + Perimeter Bezel behind Rear Side Air Extractor Vents (so yellow paint NEVER shows through!)
    rv_back_g = [[(x, rear_y_curve(x, z) - 0.004, z) for x in [0.71, 0.80, 0.88]] for z in [0.53, 0.65, 0.77]]
    rv_back = build_loft_grid("Trim_Rear_SideVentBacking", rv_back_g, col, mat=mats['gloss_black'])
    add_mirror(rv_back, 'X', use_clip=False)
    add_solidify(rv_back, thickness=0.010, offset=1.0)
    objs.append(rv_back)

    rv_hc = _build_3d_hex_honeycomb(
        "Grille_Rear_SideVents", x_min=0.72, x_max=0.87, z_min=0.54, z_max=0.76,
        y_func=lambda x, z: rear_y_curve(x, z) - 0.016, col=col, mat=mats['satin_black'],
        cell_r=0.016, wall=0.0040, depth=0.014, y_dir=1.0
    )
    add_mirror(rv_hc, 'X', use_clip=False)
    objs.append(rv_hc)

    # 5. Aggressive Carbon-Fiber Rear Diffuser + 6 Prominent Vertical Aero Fins
    diff_z = [0.245, 0.305, 0.385, 0.455]
    diff_grid = [[(u * 0.905, rear_y_curve(u * 0.905, dz) + 0.030 * (1.0 - (dz - 0.245) / 0.21), dz)
                  for u in [0.0, 0.18, 0.38, 0.58, 0.78, 0.92, 1.0]] for dz in diff_z]
    diff_obj = build_loft_grid("Trim_Rear_Diffuser_Carbon", diff_grid, col, mat=mats['carbon'],
                               creased_rows=[0, 3], crease_val=0.88)
    add_mirror(diff_obj, 'X', use_clip=True)
    add_solidify(diff_obj, thickness=0.016, offset=1.0)
    add_subsurf(diff_obj, levels=1, render_levels=2)
    objs.append(diff_obj)

    bm_fin = bmesh.new()
    for fx in [0.115, 0.265, 0.415]:
        fy_b = rear_y_curve(fx, 0.30) - 0.012
        fin_poly = [
            (fx, fy_b + 0.36, 0.235), (fx, fy_b + 0.02, 0.252),
            (fx, fy_b - 0.018, 0.335), (fx, fy_b + 0.035, 0.435), (fx, fy_b + 0.32, 0.410),
        ]
        vl = [bm_fin.verts.new(Vector((p[0] - 0.008, p[1], p[2]))) for p in fin_poly]
        vr = [bm_fin.verts.new(Vector((p[0] + 0.008, p[1], p[2]))) for p in fin_poly]
        n = len(fin_poly)
        for i in range(n):
            ni = (i + 1) % n
            bm_fin.faces.new((vl[i], vl[ni], vr[ni], vr[i]))
        bm_fin.faces.new(tuple(vl)); bm_fin.faces.new(tuple(reversed(vr)))
    bmesh.ops.recalc_face_normals(bm_fin, faces=bm_fin.faces)
    fins = create_mesh_object("Trim_Rear_DiffuserFins", bm_fin, col, mat=mats['gloss_black'], smooth=True)
    add_mirror(fins, 'X', use_clip=False)
    add_bevel(fins, width=0.0025, segments=2)
    objs.append(fins)

    # 6. Quad Large Round Beveled Metallic Exhaust Outlets
    bm_ex_out = bmesh.new()
    bm_ex_in = bmesh.new()
    for ex_x in [0.575, 0.705]:
        ex_z = 0.340
        ex_y_tip = rear_y_curve(ex_x, ex_z) - 0.030
        r_out, r_in, n_seg = 0.052, 0.044, 32
        rings_o = []
        for s_y, r_mod in [(0.16, 0.96), (0.04, 1.00), (0.00, 1.00), (-0.005, 0.93)]:
            rings_o.append([bm_ex_out.verts.new(Vector((
                ex_x + r_out * r_mod * math.cos(2 * math.pi * k / n_seg),
                ex_y_tip + s_y + (-0.012 * math.sin(2 * math.pi * k / n_seg) if s_y <= 0.0 else 0.0),
                ex_z + r_out * r_mod * math.sin(2 * math.pi * k / n_seg)
            ))) for k in range(n_seg)])
        for i in range(len(rings_o) - 1):
            for k in range(n_seg):
                nk = (k + 1) % n_seg
                bm_ex_out.faces.new((rings_o[i][k], rings_o[i][nk], rings_o[i + 1][nk], rings_o[i + 1][k]))

        in_f = [bm_ex_in.verts.new(Vector((ex_x + r_in * math.cos(2 * math.pi * k / n_seg),
                                           ex_y_tip - 0.002 - 0.010 * math.sin(2 * math.pi * k / n_seg),
                                           ex_z + r_in * math.sin(2 * math.pi * k / n_seg)))) for k in range(n_seg)]
        in_b = [bm_ex_in.verts.new(Vector((ex_x + (r_in * 0.85) * math.cos(2 * math.pi * k / n_seg),
                                           ex_y_tip + 0.18,
                                           ex_z + (r_in * 0.85) * math.sin(2 * math.pi * k / n_seg)))) for k in range(n_seg)]
        for k in range(n_seg):
            nk = (k + 1) % n_seg
            bm_ex_in.faces.new((in_f[k], in_b[k], in_b[nk], in_f[nk]))
        bm_ex_in.faces.new(tuple(in_b))

    bmesh.ops.recalc_face_normals(bm_ex_out, faces=bm_ex_out.faces)
    ex_outer = create_mesh_object("Exhaust_QuadTips_Metallic", bm_ex_out, col, mat=mats['exhaust_outer'], smooth=True)
    add_mirror(ex_outer, 'X', use_clip=False)
    objs.append(ex_outer)

    bmesh.ops.recalc_face_normals(bm_ex_in, faces=bm_ex_in.faces)
    ex_inner = create_mesh_object("Exhaust_QuadTips_InnerBarrel", bm_ex_in, col, mat=mats['exhaust_inner'], smooth=True)
    add_mirror(ex_inner, 'X', use_clip=False)
    objs.append(ex_inner)

    return objs


def build_fascias_and_trim(mats):
    col = get_or_create_collection("02_Fascias_Lights_Trim")
    build_front_fascia(col, mats)
    build_headlights(col, mats)
    build_side_vents(col, mats)
    build_rear_fascia(col, mats)
    return col
