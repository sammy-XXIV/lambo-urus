"""
Stage 2 (Pass 2 Upgraded): High-Precision Lamborghini Urus Exterior Body Shell
Pass 2 Improvements:
  - Eliminated protruding front fender & rear quarter corner flanges -> seamless wrap into front/rear bumpers!
  - Extended windshield, side, and rear glass into pillar channels -> ZERO greenhouse gaps!
  - Extended C-pillar sail forward to meet Countach-kicked rear quarter window seamlessly!
  - Added full Charcoal Alcantara inner pillar & roof cabin liner -> zero yellow underside visible inside cabin!
  - Upgraded side mirrors to sharper, 22% larger two-tone angular Lamborghini hexagonal housings!
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix
from config import (
    Y_FRONT_AXLE, Y_REAR_AXLE, ARCH_FRONT_R, ARCH_REAR_R, ARCH_CENTER_Z,
    PROFILE_CENTER_Z, PROFILE_BELTLINE_Z, PROFILE_ROOF_SIDE_Z,
    PROFILE_BELTLINE_X, PROFILE_LOWER_X, PROFILE_ROOF_X, PROFILE_SILL_Z,
    interp_curve, eval_wheel_arch_z, body_surface_point,
    get_or_create_collection, create_mesh_object, build_loft_grid,
    add_mirror, add_subsurf, add_solidify, add_bevel, set_smooth
)


def _eval_side_panel_pt(y, v, arch_axle=None, arch_r=None):
    x_raw, _, z_raw = body_surface_point(y, v)
    z_bot_std = interp_curve(PROFILE_SILL_Z, y)
    z_belt = interp_curve(PROFILE_BELTLINE_Z, y)

    if arch_axle is not None and arch_r is not None:
        arch_z = eval_wheel_arch_z(y, arch_axle, arch_r, ARCH_CENTER_Z)
        if arch_z is not None and arch_z > z_bot_std:
            z = arch_z + (z_belt - arch_z) * (v ** 0.90)
            v_eff = max(0.0, min(1.0, (z - z_bot_std) / max(0.01, z_belt - z_bot_std)))
            x, _, _ = body_surface_point(y, v_eff)
            if v < 0.14:
                x += 0.014 * (1.0 - v / 0.14)
            return (x, y, z)
    return (x_raw, y, z_raw)


def _build_side_panel_grid(name, y_vals, v_vals, col, mat, arch_axle=None, arch_r=None,
                           creased_v_indices=None, crease_val=0.80,
                           inward_flange_start=True, inward_flange_end=True):
    """Build sculpted body side panel with optional inward-turned panel gap return lips."""
    grid = []
    if inward_flange_start:
        y0 = y_vals[0]
        grid.append([(x - 0.016, y + 0.002, z) for (x, y, z) in (_eval_side_panel_pt(y0, v, arch_axle, arch_r) for v in v_vals)])

    for y in y_vals:
        grid.append([_eval_side_panel_pt(y, v, arch_axle, arch_r) for v in v_vals])

    if inward_flange_end:
        y1 = y_vals[-1]
        grid.append([(x - 0.016, y - 0.002, z) for (x, y, z) in (_eval_side_panel_pt(y1, v, arch_axle, arch_r) for v in v_vals)])

    full_grid = []
    for row in grid:
        x0, y0, z0 = row[0]
        lip_in = (x0 - 0.030, y0, z0 + 0.004)
        xt, yt, zt = row[-1]
        top_in = (xt - 0.020, yt, zt - 0.006)
        full_grid.append([lip_in] + row + [top_in])

    creased_cols = [1]
    if creased_v_indices:
        for ci in creased_v_indices:
            creased_cols.append(ci + 1)

    obj = build_loft_grid(name, full_grid, col, mat=mat, creased_cols=creased_cols, crease_val=crease_val)
    add_mirror(obj, 'X', use_clip=False)
    add_subsurf(obj, levels=2, render_levels=2)
    return obj


def build_hood(col, mats):
    """Sculpted Lamborghini Urus Clamshell Hood with sharp converging V-power dome & dual carbon hood vents."""
    y_vals = [1.085, 1.18, 1.32, 1.48, 1.66, 1.84, 2.02, 2.18, 2.31, 2.405, 2.455]
    u_vals = [0.0, 0.08, 0.17, 0.27, 0.38, 0.50, 0.62, 0.74, 0.86, 0.96, 1.0]

    grid = []
    for y in y_vals:
        t_y = (y - 1.085) / (2.455 - 1.085)
        z_center = interp_curve(PROFILE_CENTER_Z, y)
        x_side, _, z_side = body_surface_point(y, 1.0)
        # Taper outer hood cleanly inside the headlight inner edge near the front nose!
        x_edge = x_side - 0.012
        if y > 2.05:
            t_hl = (y - 2.05) / (2.455 - 2.05)
            x_edge = min(x_edge, 0.86 * (1.0 - t_hl) + 0.35 * t_hl)
        z_edge = z_side + 0.004

        u_crease = 0.60 - 0.32 * t_y
        u_outer = 0.84 - 0.14 * t_y

        row = []
        for u in u_vals:
            x = u * x_edge
            z = z_center * (1.0 - u**1.65) + z_edge * (u**1.65)
            dome_env = math.sin(math.pi * max(0.0, min(1.0, t_y))) ** 0.60
            if u < u_crease:
                spine = 0.010 * math.cos((u / max(0.05, u_crease)) * math.pi * 0.5)
                dome = 0.030 * dome_env * (1.0 - 0.18 * (u / max(0.05, u_crease))**2) + spine * dome_env
            else:
                du = (u - u_crease) / max(0.05, 1.0 - u_crease)
                dome = 0.030 * dome_env * math.exp(-du * du * 9.0) - 0.010 * dome_env * math.sin(du * math.pi)
            z += dome
            d_out = abs(u - u_outer)
            if d_out < 0.12:
                z += 0.008 * dome_env * (1.0 - d_out / 0.12)
            if y >= 2.44:
                z -= 0.012
            row.append((x, y, z))

        xe, ye, ze = row[-1]
        row.append((xe - 0.006, ye, ze - 0.018))
        grid.append(row)

    grid.append([(x, y - 0.006, z - 0.018) for (x, y, z) in grid[-1]])

    obj = build_loft_grid("Body_Hood", grid, col, mat=mats['paint'],
                          creased_cols=[3, 5, 10], creased_rows=[len(grid) - 2], crease_val=0.72)
    add_mirror(obj, 'X', use_clip=True)
    add_subsurf(obj, levels=2, render_levels=3)

    # Dual Recessed Carbon Hood Air Vents
    bm = bmesh.new()
    v_y0, v_y1 = 1.56, 1.90
    v_x0, v_x1 = 0.37, 0.55

    def hood_z_approx(x, y):
        zc = interp_curve(PROFILE_CENTER_Z, y)
        xs, _, zs = body_surface_point(y, 1.0)
        u = min(1.0, abs(x) / max(0.1, xs))
        return zc * (1.0 - u**1.65) + zs * (u**1.65) + 0.010

    corners_2d = [
        (v_x0 + 0.04, v_y0), (v_x1 + 0.03, v_y0 + 0.03),
        (v_x1 - 0.05, v_y1), (v_x0 - 0.02, v_y1 - 0.04),
    ]
    top_v = [bm.verts.new(Vector((px, py, hood_z_approx(px, py) + 0.003))) for (px, py) in corners_2d]
    bot_v = [bm.verts.new(Vector((px, py, hood_z_approx(px, py) - 0.012))) for (px, py) in corners_2d]
    for i in range(4):
        ni = (i + 1) % 4
        bm.faces.new((top_v[i], top_v[ni], bot_v[ni], bot_v[i]))
    bm.faces.new(tuple(reversed(bot_v)))

    for s in range(4):
        frac = (s + 0.6) / 4.4
        sy = v_y0 + (v_y1 - v_y0) * frac
        sx0 = v_x0 + 0.02 - 0.04 * frac
        sx1 = v_x1 + 0.01 - 0.07 * frac
        sz = hood_z_approx((sx0 + sx1) * 0.5, sy) + 0.002
        ret = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(sx1 - sx0, 0.020, 0.006), verts=ret['verts'])
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-18), 3, 'X'), verts=ret['verts'])
        bmesh.ops.translate(bm, vec=((sx0 + sx1) * 0.5, sy, sz), verts=ret['verts'])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    vents = create_mesh_object("Trim_HoodVents", bm, col, mat=mats['carbon'], smooth=True)
    add_mirror(vents, 'X', use_clip=False)
    add_bevel(vents, width=0.0015, segments=2)
    return obj


def build_body_sides(col, mats):
    """Build 4 sculpted side panels with crisp door seams and seamless front/rear bumper wraps."""
    v_vals = [0.0, 0.08, 0.18, 0.30, 0.42, 0.55, 0.68, 0.80, 0.90, 1.0]
    creased_v = [2, 7]

    # 1. Front Fender (no end flange at front bumper seam so it merges cleanly!)
    y_fender = [
        0.880, 0.960, 1.040,
        1.060, 1.100, 1.160, 1.240, 1.330, 1.420, 1.496,
        1.572, 1.662, 1.752, 1.832, 1.892, 1.932,
        1.955, 2.040, 2.130, 2.210
    ]
    fender = _build_side_panel_grid(
        "Body_Fender_Front", y_fender, v_vals, col, mats['paint'],
        arch_axle=Y_FRONT_AXLE, arch_r=ARCH_FRONT_R, creased_v_indices=creased_v,
        inward_flange_start=True, inward_flange_end=False
    )

    # 2. Front Door
    y_door_f = [-0.180, -0.060, 0.080, 0.240, 0.400, 0.560, 0.720, 0.820, 0.874]
    door_f = _build_side_panel_grid(
        "Body_Door_Front", y_door_f, v_vals, col, mats['paint'],
        creased_v_indices=creased_v
    )

    # 3. Rear Door
    y_door_r = [-1.068, -0.990, -0.860, -0.720, -0.580, -0.440, -0.300, -0.186]
    door_r = _build_side_panel_grid(
        "Body_Door_Rear", y_door_r, v_vals, col, mats['paint'],
        creased_v_indices=creased_v
    )

    # 4. Rear Quarter Panel (no start flange at rear bumper corner -> eliminates Pass 1 vertical fin!)
    y_quarter = [
        -2.360, -2.260, -2.120, -1.980,
        -1.946, -1.900, -1.835, -1.750, -1.655, -1.560, -1.507,
        -1.454, -1.360, -1.265, -1.180, -1.115, -1.074
    ]
    quarter = _build_side_panel_grid(
        "Body_Quarter_Rear", y_quarter, v_vals, col, mats['paint'],
        arch_axle=Y_REAR_AXLE, arch_r=ARCH_REAR_R, creased_v_indices=creased_v,
        inward_flange_start=False, inward_flange_end=True
    )

    return fender, door_f, door_r, quarter


def build_wheel_arches_and_wells(col, mats):
    """Signature Hexagonal Gloss-Black Wheel Arch Cladding + Complete Dark Matte Inner Wheel Well Tubs."""
    specs = [
        ("Front", Y_FRONT_AXLE, ARCH_FRONT_R, 1.004),
        ("Rear",  Y_REAR_AXLE,  ARCH_REAR_R,  1.012),
    ]
    objs = []
    for label, ay, ar, x_out_nom in specs:
        n_seg = 36
        outer_r = ar + 0.044
        inner_r = ar - 0.004
        grid = []
        for i in range(n_seg + 1):
            ang = math.radians(-10.0 + 200.0 * (i / n_seg))
            ca, sa = math.cos(ang), math.sin(ang)
            y_in = ay + inner_r * ca
            y_out = ay + outer_r * ca
            z_in_arch = eval_wheel_arch_z(max(ay - ar + 0.002, min(ay + ar - 0.002, y_in)), ay, ar, ARCH_CENTER_Z)
            if z_in_arch is None:
                z_in_arch = ARCH_CENTER_Z + inner_r * sa
            if sa < 0:
                z_in_arch = max(interp_curve(PROFILE_SILL_Z, y_in), ARCH_CENTER_Z + inner_r * sa)
            z_out_arch = z_in_arch + 0.042 * max(0.0, sa) + 0.008

            z_bot = interp_curve(PROFILE_SILL_Z, y_in)
            z_belt = interp_curve(PROFILE_BELTLINE_Z, y_in)
            v_eff = max(0.02, min(0.95, (z_in_arch - z_bot) / max(0.05, z_belt - z_bot)))
            x_body, _, _ = body_surface_point(y_in, v_eff)
            x_outer = max(x_body + 0.015, x_out_nom + 0.004)

            grid.append([
                (x_outer - 0.075, y_in, z_in_arch - 0.004),
                (x_outer - 0.004, y_in, z_in_arch),
                (x_outer + 0.008, y_in * 0.55 + y_out * 0.45, z_in_arch * 0.45 + z_out_arch * 0.55),
                (x_body - 0.004,  y_out, z_out_arch),
            ])
        arch_obj = build_loft_grid(f"Trim_WheelArch_{label}", grid, col, mat=mats['gloss_black'],
                                   creased_cols=[1, 2], crease_val=0.86)
        add_mirror(arch_obj, 'X', use_clip=False)
        add_subsurf(arch_obj, levels=1, render_levels=2)
        objs.append(arch_obj)

        bm = bmesh.new()
        tub_r = ar + 0.015
        n_t = 32
        x_in = 0.52
        x_out = x_out_nom - 0.055
        ring_out, ring_in = [], []
        for i in range(n_t + 1):
            ang = math.radians(-18.0 + 216.0 * (i / n_t))
            py = ay + tub_r * math.cos(ang)
            pz = max(0.18, ARCH_CENTER_Z + tub_r * math.sin(ang))
            ring_out.append(bm.verts.new(Vector((x_out, py, pz))))
            ring_in.append(bm.verts.new(Vector((x_in, py, pz))))
        for i in range(n_t):
            bm.faces.new((ring_out[i], ring_out[i + 1], ring_in[i + 1], ring_in[i]))
        center_v = bm.verts.new(Vector((x_in, ay, ARCH_CENTER_Z)))
        for i in range(n_t):
            bm.faces.new((ring_in[i], ring_in[i + 1], center_v))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        tub = create_mesh_object(f"Chassis_WheelWell_{label}", bm, col, mat=mats['underbody'], smooth=True)
        add_mirror(tub, 'X', use_clip=False)
        objs.append(tub)

    return objs


def build_greenhouse_and_roof(col, mats):
    """
    Sealed Greenhouse (ZERO window gaps!) + Dark Charcoal Alcantara Inner Cabin Liner:
      - Painted A-pillar / Cant Rail / Swept C-D Pillar Sail
      - Dark Alcantara inner pillar & roof liner (prevents yellow interior undersides!)
      - Panoramic Glass Roof, Curved Windshield, Flush Side Windows (overlapping inside pillar channels), Rear Fastback Glass
    """
    objs = []

    # 1. Painted Roof Cant Rail + A-Pillar + D-Pillar Outer Arch
    y_rail = [
        -2.42, -2.30, -2.14, -1.96, -1.78, -1.55, -1.25, -0.90, -0.50, -0.15,
        0.10, 0.26, 0.45, 0.68, 0.90, 1.090
    ]
    rail_grid = []
    liner_grid = []
    for y in y_rail:
        if -1.96 <= y <= 0.26:
            xr = interp_curve(PROFILE_ROOF_X, y)
            zr = interp_curve(PROFILE_ROOF_SIDE_Z, y)
            zc = interp_curve(PROFILE_CENTER_Z, y)
            row = [
                (xr - 0.120, y, zr + (zc - zr) * 0.48),
                (xr - 0.045, y, zr + 0.018),
                (xr + 0.014, y, zr - 0.004),
                (xr + 0.022, y, zr - 0.056),
            ]
        elif y > 0.26:
            t = (y - 0.26) / (1.090 - 0.26)
            xb, _, zb = body_surface_point(y, 1.0)
            xr_top = interp_curve(PROFILE_ROOF_X, 0.26)
            zr_top = interp_curve(PROFILE_ROOF_SIDE_Z, 0.26)
            xa = xr_top * (1.0 - t) + (xb - 0.010) * t
            za = zr_top * (1.0 - t) + (zb + 0.008) * t + 0.024 * math.sin(t * math.pi)
            row = [
                (xa - 0.075, y, za + 0.016),
                (xa - 0.028, y, za + 0.014),
                (xa + 0.010, y, za - 0.006),
                (xa + 0.018, y, za - 0.048),
            ]
        else:
            t = (-1.96 - y) / (-1.96 - (-2.42))
            xb, _, zb = body_surface_point(y, 1.0)
            xr_end = interp_curve(PROFILE_ROOF_X, -1.96)
            zr_end = interp_curve(PROFILE_ROOF_SIDE_Z, -1.96)
            xd = xr_end * (1.0 - t) + (xb - 0.004) * t
            zd = zr_end * (1.0 - t) + (zb + 0.008) * t
            w_dp = 0.105 + 0.075 * t
            row = [
                (xd - w_dp, y, zd + 0.020),
                (xd - w_dp * 0.40, y, zd + 0.016),
                (xd + 0.016, y, zd - 0.010),
                (xd + 0.032, y, zd - 0.065),
            ]
        rail_grid.append(row)
        # Inset dark Alcantara interior pillar liner cleanly behind painted outer pillar!
        liner_grid.append([(p[0] - 0.022, p[1], p[2] - 0.018) for p in row])

    rail_obj = build_loft_grid("Body_Roof_Pillars", rail_grid, col, mat=mats['paint'],
                               creased_cols=[1, 2], crease_val=0.75)
    add_mirror(rail_obj, 'X', use_clip=False)
    add_subsurf(rail_obj, levels=2, render_levels=2)
    objs.append(rail_obj)

    liner_obj = build_loft_grid("Interior_Pillar_AlcantaraLiner", liner_grid, col, mat=mats['alcantara'])
    add_mirror(liner_obj, 'X', use_clip=False)
    add_solidify(liner_obj, thickness=0.016, offset=-1.0)
    objs.append(liner_obj)

    # 2. Seamless Muscular Rear C/D-Pillar Sail Panel (starts at Countach window kick Y=-1.42 back to Y=-2.42!)
    y_cp = [-2.42, -2.26, -2.10, -1.94, -1.78, -1.62, -1.48]
    cp_grid = []
    cp_inner = []
    for y in y_cp:
        xb, _, zb = body_surface_point(y, 0.96)
        if y >= -1.96:
            xr = interp_curve(PROFILE_ROOF_X, y) + 0.010
            zr = interp_curve(PROFILE_ROOF_SIDE_Z, y) - 0.010
        else:
            t = (-1.96 - y) / (-1.96 - (-2.42))
            xr = interp_curve(PROFILE_ROOF_X, -1.96) * (1.0 - t) + (xb - 0.010) * t
            zr = interp_curve(PROFILE_ROOF_SIDE_Z, -1.96) * (1.0 - t) + (zb + 0.012) * t
        row = []
        for s in [0.0, 0.25, 0.55, 0.80, 1.0]:
            px = xb * (1.0 - s) + xr * s + 0.020 * math.sin(s * math.pi)
            pz = zb * (1.0 - s) + zr * s + 0.012 * math.sin(s * math.pi)
            row.append((px, y, pz))
        cp_grid.append(row)
        cp_inner.append([(p[0] - 0.025, p[1], p[2] - 0.012) for p in row])
    cp_obj = build_loft_grid("Body_C_Pillar_Sail", cp_grid, col, mat=mats['paint'], creased_cols=[0, 4], crease_val=0.68)
    add_mirror(cp_obj, 'X', use_clip=False)
    add_subsurf(cp_obj, levels=2, render_levels=2)
    objs.append(cp_obj)

    cp_lin = build_loft_grid("Interior_CPillar_Liner", cp_inner, col, mat=mats['alcantara'])
    add_mirror(cp_lin, 'X', use_clip=False)
    objs.append(cp_lin)

    # 3. Roof Center Section: Front Header, Panoramic Glass Roof, Rear Header + Dark Headliner Underside
    def _build_roof_strip(name, y_list, mat_use, z_lift=0.0):
        grid = []
        for y in y_list:
            xr = interp_curve(PROFILE_ROOF_X, y) - 0.080
            zr = interp_curve(PROFILE_ROOF_SIDE_Z, y)
            zc = interp_curve(PROFILE_CENTER_Z, y) + z_lift
            row = [(u * xr, y, zc * (1.0 - u**1.8) + (zr + 0.010 + z_lift) * (u**1.8)) for u in [0.0, 0.25, 0.50, 0.75, 1.0]]
            grid.append(row)
        obj = build_loft_grid(name, grid, col, mat=mat_use)
        add_mirror(obj, 'X', use_clip=True)
        add_subsurf(obj, levels=2, render_levels=2)
        return obj

    objs.append(_build_roof_strip("Body_Roof_Header_Front", [0.10, 0.19, 0.28], mats['paint'], z_lift=0.002))
    objs.append(_build_roof_strip("Interior_Roof_HeaderFront_Liner", [0.08, 0.19, 0.28], mats['alcantara'], z_lift=-0.020))
    objs.append(_build_roof_strip("Glass_Panoramic_Roof", [-1.64, -1.35, -1.00, -0.60, -0.20, 0.00, 0.13], mats['glass_roof'], z_lift=0.004))
    objs.append(_build_roof_strip("Body_Roof_Header_Rear", [-1.98, -1.80, -1.60], mats['paint'], z_lift=0.002))
    objs.append(_build_roof_strip("Interior_Roof_HeaderRear_Liner", [-1.98, -1.80, -1.60], mats['alcantara'], z_lift=-0.020))

    # Gloss-Black Roof Rails & Shark-Fin Antenna
    y_rr = [-1.75, -1.30, -0.80, -0.30, 0.15]
    rr_grid = []
    for y in y_rr:
        xr = interp_curve(PROFILE_ROOF_X, y) - 0.055
        zr = interp_curve(PROFILE_ROOF_SIDE_Z, y) + 0.012
        rr_grid.append([
            (xr - 0.018, y, zr), (xr - 0.010, y, zr + 0.022),
            (xr + 0.010, y, zr + 0.022), (xr + 0.018, y, zr),
        ])
    rrail = build_loft_grid("Trim_Roof_Rails", rr_grid, col, mat=mats['gloss_black'], creased_cols=[1, 2], crease_val=0.85)
    add_mirror(rrail, 'X', use_clip=False)
    add_subsurf(rrail, levels=1, render_levels=2)
    objs.append(rrail)

    bm = bmesh.new()
    fin_pts = [(0.0, -1.58, 1.580), (0.0, -1.78, 1.560), (0.0, -1.76, 1.622), (0.0, -1.66, 1.605)]
    v_l = [bm.verts.new(Vector((-0.018 if i < 2 else -0.004, py, pz))) for i, (_, py, pz) in enumerate(fin_pts)]
    v_r = [bm.verts.new(Vector((+0.018 if i < 2 else +0.004, py, pz))) for i, (_, py, pz) in enumerate(fin_pts)]
    for i in range(4):
        ni = (i + 1) % 4
        bm.faces.new((v_l[i], v_l[ni], v_r[ni], v_r[i]))
    bm.faces.new(tuple(v_l)); bm.faces.new(tuple(reversed(v_r)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ant = create_mesh_object("Trim_Roof_Antenna", bm, col, mat=mats['gloss_black'], smooth=True)
    add_subsurf(ant, levels=1, render_levels=2)
    objs.append(ant)

    # 4. Sealed Curved Windshield Glass (overlaps cleanly inside A-pillars & roof header!)
    y_ws = [0.23, 0.38, 0.54, 0.72, 0.90, 1.095]
    ws_grid = []
    for y in y_ws:
        t = max(0.0, min(1.0, (y - 0.23) / (1.095 - 0.23)))
        zc = interp_curve(PROFILE_CENTER_Z, max(0.26, min(1.08, y)))
        xb, _, zb = body_surface_point(y, 1.0)
        xr_top = interp_curve(PROFILE_ROOF_X, 0.26)
        zr_top = interp_curve(PROFILE_ROOF_SIDE_Z, 0.26)
        x_edge = (xr_top - 0.025) * (1.0 - t) + (xb - 0.022) * t
        z_edge = (zr_top + 0.008) * (1.0 - t) + (zb + 0.002) * t + 0.022 * math.sin(t * math.pi)
        row = []
        for u in [0.0, 0.25, 0.50, 0.75, 1.0]:
            px = u * x_edge
            py = y - 0.045 * (u ** 2.0) * (0.4 + 0.6 * t)
            pz = zc * (1.0 - u**1.7) + z_edge * (u**1.7) - 0.004
            row.append((px, py, pz))
        ws_grid.append(row)
    ws = build_loft_grid("Glass_Windshield", ws_grid, col, mat=mats['glass_windshield'])
    add_mirror(ws, 'X', use_clip=True)
    add_subsurf(ws, levels=2, render_levels=2)
    objs.append(ws)

    # Dark rubber windshield cowl plenum & twin aerodynamic wipers
    bm_c = bmesh.new()
    ret = bmesh.ops.create_cube(bm_c, size=1.0)
    bmesh.ops.scale(bm_c, vec=(1.60, 0.14, 0.045), verts=ret['verts'])
    bmesh.ops.translate(bm_c, vec=(0.0, 1.07, 1.068), verts=ret['verts'])
    for wx0, wx1, wy0, wy1 in [(-0.62, -0.04, 1.05, 1.08), (-0.02, 0.60, 1.07, 1.04)]:
        ret_w = bmesh.ops.create_cube(bm_c, size=1.0)
        bmesh.ops.scale(bm_c, vec=(abs(wx1 - wx0), 0.016, 0.014), verts=ret_w['verts'])
        ang = math.atan2(wy1 - wy0, wx1 - wx0)
        bmesh.ops.rotate(bm_c, cent=(0, 0, 0), matrix=Matrix.Rotation(ang, 3, 'Z'), verts=ret_w['verts'])
        bmesh.ops.translate(bm_c, vec=((wx0 + wx1) * 0.5, (wy0 + wy1) * 0.5, 1.100), verts=ret_w['verts'])
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    cowl = create_mesh_object("Trim_Windshield_Cowl_Wipers", bm_c, col, mat=mats['rubber_seal'], smooth=True)
    add_bevel(cowl, width=0.003, segments=2)
    objs.append(cowl)

    # 5. Sealed Side Greenhouse Windows (tucked cleanly into top roof rail & A/C-pillar seals -> ZERO gaps!)
    y_sw = [-1.58, -1.44, -1.28, -1.10, -0.82, -0.50, -0.18, 0.12, 0.42, 0.72, 0.99]
    sw_grid = []
    for y in y_sw:
        xb, _, zb = body_surface_point(y, 1.0)
        if y <= 0.26:
            xr = interp_curve(PROFILE_ROOF_X, y) + 0.002
            zr = interp_curve(PROFILE_ROOF_SIDE_Z, y) + 0.002  # extends slightly inside roof rail lip!
        else:
            t = (y - 0.26) / (1.090 - 0.26)
            xr_top = interp_curve(PROFILE_ROOF_X, 0.26)
            zr_top = interp_curve(PROFILE_ROOF_SIDE_Z, 0.26)
            xr = xr_top * (1.0 - t) + (xb - 0.016) * t
            zr = zr_top * (1.0 - t) + (zb + 0.010) * t + 0.024 * math.sin(t * math.pi)

        z_win_bot = zb - 0.022  # extends cleanly inside door weatherstrip!
        if y < -1.16:
            t_kick = (-1.16 - y) / (-1.16 - (-1.58))
            z_win_bot = z_win_bot + (zr - z_win_bot) * (0.68 * (t_kick ** 1.15))

        row = []
        for s in [0.0, 0.30, 0.65, 1.0]:
            px = (xb - 0.018) * (1.0 - s) + xr * s + 0.018 * math.sin(s * math.pi)
            pz = z_win_bot * (1.0 - s) + zr * s
            row.append((px, y, pz))
        sw_grid.append(row)

    sw_obj = build_loft_grid("Glass_Side_Windows", sw_grid, col, mat=mats['glass_side'])
    add_mirror(sw_obj, 'X', use_clip=False)
    add_subsurf(sw_obj, levels=2, render_levels=2)
    objs.append(sw_obj)

    # Flush Gloss-Black B-Pillar & C-Pillar Window Dividers (extend cleanly into roof rail!)
    def _build_pillar_strip(name, y0, y1, mat_use, x_off=0.004):
        g = []
        for y in [y0, (y0 + y1) * 0.5, y1]:
            xb, _, zb = body_surface_point(y, 1.0)
            xr = interp_curve(PROFILE_ROOF_X, y) + 0.004
            zr = interp_curve(PROFILE_ROOF_SIDE_Z, y) + 0.000
            row = []
            for s in [0.0, 0.35, 0.70, 1.0]:
                px = (xb - 0.016) * (1.0 - s) + xr * s + 0.018 * math.sin(s * math.pi) + x_off
                pz = (zb - 0.010) * (1.0 - s) + zr * s
                row.append((px, y, pz))
            g.append(row)
        p = build_loft_grid(name, g, col, mat=mat_use)
        add_mirror(p, 'X', use_clip=False)
        add_solidify(p, thickness=0.014, offset=-1.0)
        return p

    objs.append(_build_pillar_strip("Trim_B_Pillar_Gloss", -0.235, -0.125, mats['gloss_black']))
    objs.append(_build_pillar_strip("Trim_C_Pillar_Divider", -1.160, -1.085, mats['gloss_black']))

    # Window Beltline Weatherstrip Seal (crisp black rubber seal along bottom of side glass)
    seal_grid = []
    for y in y_sw:
        xb, _, zb = body_surface_point(y, 1.0)
        z_bot_w = zb - 0.002
        if y < -1.16:
            xr = interp_curve(PROFILE_ROOF_X, y)
            zr = interp_curve(PROFILE_ROOF_SIDE_Z, y) - 0.010
            t_kick = (-1.16 - y) / (-1.16 - (-1.58))
            z_bot_w = z_bot_w + (zr - z_bot_w) * (0.68 * (t_kick ** 1.15))
            xb = (xb - 0.010) * (1.0 - 0.68 * (t_kick ** 1.15)) + (xr + 0.008) * (0.68 * (t_kick ** 1.15))
        seal_grid.append([
            (xb - 0.024, y, z_bot_w - 0.010),
            (xb - 0.002, y, z_bot_w - 0.004),
            (xb - 0.004, y, z_bot_w + 0.016),
            (xb - 0.024, y, z_bot_w + 0.014),
        ])
    seal = build_loft_grid("Trim_Window_BeltSeal", seal_grid, col, mat=mats['rubber_seal'], creased_cols=[1, 2], crease_val=0.8)
    add_mirror(seal, 'X', use_clip=False)
    objs.append(seal)

    # 6. Sealed Fastback Rear Hatch Glass + Painted Tailgate Upper Deck
    y_rg = [-2.39, -2.26, -2.11, -1.94]
    rg_grid = []
    for y in y_rg:
        t = (y - (-1.94)) / (-2.39 - (-1.94))
        zc = interp_curve(PROFILE_CENTER_Z, max(-2.38, min(-1.95, y)))
        x_w = 0.62 * (1.0 - t) + 0.75 * t  # overlaps cleanly inside D-pillars!
        row = []
        for u in [0.0, 0.30, 0.65, 1.0]:
            px = u * x_w
            py = y + 0.048 * (u ** 1.8)
            pz = zc - 0.032 * (u ** 1.7)
            row.append((px, py, pz))
        rg_grid.append(row)
    rg = build_loft_grid("Glass_Rear_Hatch", rg_grid, col, mat=mats['glass_rear'])
    add_mirror(rg, 'X', use_clip=True)
    add_subsurf(rg, levels=2, render_levels=2)
    objs.append(rg)

    # Painted Rear Tailgate Upper Deck (closes seamlessly into D-pillars & taillight bar!)
    y_tg = [-2.53, -2.47, -2.42, -2.36]
    tg_grid = []
    for y in y_tg:
        zc = interp_curve(PROFILE_CENTER_Z, max(-2.55, min(-2.38, y)))
        xb, _, zb = body_surface_point(y, 0.92)
        row = []
        for u in [0.0, 0.25, 0.55, 0.82, 1.0]:
            px = u * (xb + 0.010)
            py = y + 0.068 * (u ** 1.9)
            pz = zc * (1.0 - u**1.6) + (zb + 0.014) * (u**1.6)
            row.append((px, py, pz))
        tg_grid.append(row)
    tg = build_loft_grid("Body_Tailgate_Upper", tg_grid, col, mat=mats['paint'], creased_rows=[0, 3], crease_val=0.80)
    add_mirror(tg, 'X', use_clip=True)
    add_subsurf(tg, levels=2, render_levels=2)
    objs.append(tg)

    return objs


def build_mirrors_and_handles(col, mats):
    """Sharper, 22% larger two-tone angular Lamborghini side mirrors + sleek flush door handles."""
    objs = []

    # Swept aerodynamic gloss-black stalk
    bm_st = bmesh.new()
    stalk_sections = [
        (0.895, 0.74, 1.040, 0.060, 0.020),
        (0.958, 0.72, 1.080, 0.050, 0.016),
        (1.010, 0.70, 1.116, 0.044, 0.015),
    ]
    rings = []
    for cx, cy, cz, ry, rz in stalk_sections:
        rings.append([bm_st.verts.new(Vector((cx, cy + ry * math.cos(2 * math.pi * k / 8), cz + rz * math.sin(2 * math.pi * k / 8)))) for k in range(8)])
    for r in range(len(rings) - 1):
        for k in range(8):
            nk = (k + 1) % 8
            bm_st.faces.new((rings[r][k], rings[r][nk], rings[r + 1][nk], rings[r + 1][k]))
    bmesh.ops.recalc_face_normals(bm_st, faces=bm_st.faces)
    stalk = create_mesh_object("Mirror_Stalk", bm_st, col, mat=mats['gloss_black'], smooth=True)
    add_mirror(stalk, 'X', use_clip=False)
    add_subsurf(stalk, levels=1, render_levels=2)
    objs.append(stalk)

    # Sharp Angular Lamborghini Two-Tone Mirror Housing (Upper Painted Cap + Lower Gloss-Black Base)
    bm_cap = bmesh.new()
    m_secs = [
        (0.950, 0.768, 0.648, 1.098, 1.196),
        (1.020, 0.785, 0.630, 1.088, 1.218),
        (1.086, 0.762, 0.632, 1.104, 1.206),
        (1.120, 0.715, 0.646, 1.132, 1.178),
    ]
    m_rings = []
    for x, yf, yb, zb, zt in m_secs:
        zm = 0.5 * (zb + zt)
        ym = 0.5 * (yf + yb)
        pts = [
            (x, yb, zb + 0.010),
            (x, ym + 0.018, zb),
            (x, yf, zm - 0.008),
            (x, yf - 0.014, zm + 0.022),
            (x, ym, zt),
            (x, yb, zt - 0.008),
        ]
        m_rings.append([bm_cap.verts.new(Vector(p)) for p in pts])
    for r in range(len(m_rings) - 1):
        for k in range(6):
            nk = (k + 1) % 6
            bm_cap.faces.new((m_rings[r][k], m_rings[r][nk], m_rings[r + 1][nk], m_rings[r + 1][k]))
    bm_cap.faces.new(tuple(m_rings[0])); bm_cap.faces.new(tuple(reversed(m_rings[-1])))
    bmesh.ops.recalc_face_normals(bm_cap, faces=bm_cap.faces)
    m_cap = create_mesh_object("Mirror_Housing", bm_cap, col, mat=mats['paint'], smooth=True)
    add_mirror(m_cap, 'X', use_clip=False)
    add_subsurf(m_cap, levels=2, render_levels=2)
    objs.append(m_cap)

    bm_mg = bmesh.new()
    mg_pts = [
        (0.964, 0.640, 1.108), (1.098, 0.632, 1.116),
        (1.104, 0.634, 1.192), (0.968, 0.642, 1.188),
    ]
    bm_mg.faces.new(tuple(bm_mg.verts.new(Vector(p)) for p in mg_pts))
    bmesh.ops.recalc_face_normals(bm_mg, faces=bm_mg.faces)
    m_glass = create_mesh_object("Mirror_Glass", bm_mg, col, mat=mats['mirror_glass'], smooth=True)
    add_mirror(m_glass, 'X', use_clip=False)
    add_solidify(m_glass, thickness=0.004, offset=1.0)
    objs.append(m_glass)

    bm_led = bmesh.new()
    ret = bmesh.ops.create_cube(bm_led, size=1.0)
    bmesh.ops.scale(bm_led, vec=(0.135, 0.010, 0.008), verts=ret['verts'])
    bmesh.ops.rotate(bm_led, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-12), 3, 'Z'), verts=ret['verts'])
    bmesh.ops.translate(bm_led, vec=(1.042, 0.776, 1.148), verts=ret['verts'])
    bmesh.ops.recalc_face_normals(bm_led, faces=bm_led.faces)
    m_led = create_mesh_object("Mirror_LED_Indicator", bm_led, col, mat=mats['led_amber'], smooth=True)
    add_mirror(m_led, 'X', use_clip=False)
    objs.append(m_led)

    # Sleek Flush Door Handles
    bm_h = bmesh.new()
    for hy in [0.02, -0.88]:
        x_d, _, z_d = body_surface_point(hy, 0.74)
        ret = bmesh.ops.create_cube(bm_h, size=1.0)
        bmesh.ops.scale(bm_h, vec=(0.020, 0.168, 0.028), verts=ret['verts'])
        bmesh.ops.translate(bm_h, vec=(x_d + 0.006, hy, z_d), verts=ret['verts'])
    bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces)
    handles = create_mesh_object("Trim_DoorHandles", bm_h, col, mat=mats['paint'], smooth=True)
    add_mirror(handles, 'X', use_clip=False)
    add_bevel(handles, width=0.006, segments=3)
    objs.append(handles)

    return objs


def build_underbody_and_skirts(col, mats):
    """Dark Matte Underbody Pan, Inner Door-Jamb Seam Backing, & Carbon Side Skirts."""
    objs = []

    y_core = [-2.40, -2.00, -1.50, -1.00, -0.40, 0.20, 0.80, 1.40, 2.00, 2.38]
    bm = bmesh.new()
    rings = []
    for y in y_core:
        x_low = interp_curve(PROFILE_LOWER_X, y) - 0.16
        z_bot = interp_curve(PROFILE_SILL_Z, y) + 0.015
        if abs(y - Y_FRONT_AXLE) < 0.48 or abs(y - Y_REAR_AXLE) < 0.48:
            x_low = min(x_low, 0.56)
        pts = [(0.0, y, z_bot), (x_low, y, z_bot + 0.010), (x_low + 0.02, y, z_bot + 0.22), (0.0, y, z_bot + 0.24)]
        rings.append([bm.verts.new(Vector(p)) for p in pts])
    for r in range(len(rings) - 1):
        for k in range(3):
            bm.faces.new((rings[r][k], rings[r][k + 1], rings[r + 1][k + 1], rings[r + 1][k]))
    bm.faces.new(tuple(rings[0])); bm.faces.new(tuple(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    pan = create_mesh_object("Chassis_Underbody_Floorpan", bm, col, mat=mats['underbody'], smooth=False)
    add_mirror(pan, 'X', use_clip=True)
    objs.append(pan)

    y_jamb = [-1.10, -0.60, -0.18, 0.35, 0.89]
    j_grid = [[(body_surface_point(y, v)[0] - 0.016, y, body_surface_point(y, v)[2]) for v in [0.05, 0.35, 0.65, 0.96]] for y in y_jamb]
    jamb = build_loft_grid("Chassis_DoorJamb_Backing", j_grid, col, mat=mats['underbody'])
    add_mirror(jamb, 'X', use_clip=False)
    objs.append(jamb)

    y_sk = [-1.05, -0.96, -0.70, -0.30, 0.15, 0.60, 0.96, 1.04]
    sk_grid = []
    for y in y_sk:
        x_s, _, z_s = body_surface_point(y, 0.06)
        wing_z = 0.055 if y < -0.94 else 0.0
        wing_x = 0.026 if y < -0.94 else 0.016
        sk_grid.append([
            (x_s - 0.08, y, z_s - 0.012),
            (x_s + wing_x, y, z_s - 0.010),
            (x_s + wing_x + 0.008, y, z_s + 0.030 + wing_z),
            (x_s - 0.015, y, z_s + 0.050 + wing_z),
        ])
    skirt = build_loft_grid("Trim_SideSkirt_Carbon", sk_grid, col, mat=mats['carbon'],
                            creased_cols=[1, 2], crease_val=0.88)
    add_mirror(skirt, 'X', use_clip=False)
    add_subsurf(skirt, levels=1, render_levels=2)
    objs.append(skirt)

    return objs


def build_exterior_body(mats):
    col = get_or_create_collection("01_Exterior_Body")
    build_hood(col, mats)
    build_body_sides(col, mats)
    build_wheel_arches_and_wells(col, mats)
    build_greenhouse_and_roof(col, mats)
    build_mirrors_and_handles(col, mats)
    build_underbody_and_skirts(col, mats)
    return col
