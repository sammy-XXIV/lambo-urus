"""
Stage 4: Ultra-Detailed 23" Staggered Lamborghini Taigete Wheels, Pirelli P Zero Tires & Carbon-Ceramic Brakes
Built to Close-Up Hero Shot (#6) Quality Standard:
  - Front: 10.0J x 23 ET28 Taigete forged split-Y alloy rim + 285/35 ZR23 Pirelli P Zero tire
  - Rear:  11.5J x 23 ET22 Taigete deep-concave forged split-Y rim + 325/30 ZR23 Pirelli P Zero tire
  - Authentic 5 split-Y (10-spoke) sculpted concave diamond-cut spokes (machined faces + gloss-black inner pockets)
  - 5x130 recessed lug pockets with 5 hex titanium lug bolts + metallic TPMS valve stem
  - Raised beveled Lamborghini Golden Bull Crest Center Cap
  - Sculpted Tire Carcass with radial-UV sidewall bump markings (PIRELLI P ZERO 285/35 ZR23 / 325/30 ZR23)
    + Genuine 3D Asymmetric Tread Blocks & 4 Deep Circumferential Drainage Channels!
  - 440 mm Front (40 mm thick) & 370 mm Rear (30 mm thick) Cross-Drilled Carbon-Ceramic Brake Discs
    with radial cooling vanes & 10-bobbin slotted aluminum center hats
  - Massive 10-Piston Front & 6-Piston Rear Giallo Auge Yellow Lamborghini Monoblock Brake Calipers
    with crisp curved "LAMBORGHINI" branding!
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix
from config import (
    Y_FRONT_AXLE, Y_REAR_AXLE,
    FRONT_TIRE_RADIUS, FRONT_TIRE_WIDTH, FRONT_RIM_RADIUS, FRONT_WHEEL_X,
    REAR_TIRE_RADIUS, REAR_TIRE_WIDTH, REAR_RIM_RADIUS, REAR_WHEEL_X,
    FRONT_ROTOR_RADIUS, FRONT_ROTOR_THICK, REAR_ROTOR_RADIUS, REAR_ROTOR_THICK,
    get_or_create_collection, create_mesh_object, add_subsurf, add_bevel, set_smooth
)


def _revolve_profile_x(bm, profile_xr, segments=72, uv_sidewall=False, max_r=0.392):
    """
    Revolve a list of (x_local, radius) points around the X-axis (wheel spin axis!).
    Wheel center at (0, 0, 0), +X points outward from the car on the right side!
    """
    rings = []
    for k in range(segments):
        ang = 2.0 * math.pi * k / segments
        ca, sa = math.cos(ang), math.sin(ang)
        ring = []
        for (px, pr) in profile_xr:
            ring.append(bm.verts.new(Vector((px, pr * ca, pr * sa))))
        rings.append(ring)

    n_p = len(profile_xr)
    uv_layer = bm.loops.layers.uv.new("UVMap") if uv_sidewall else None

    for k in range(segments):
        nk = (k + 1) % segments
        for i in range(n_p - 1):
            f = bm.faces.new((rings[k][i], rings[nk][i], rings[nk][i + 1], rings[k][i + 1]))
            if uv_sidewall and uv_layer:
                for loop in f.loops:
                    co = loop.vert.co
                    # Map YZ planar circle to UV [0..1] for crisp radial PIRELLI sidewall text!
                    u = 0.5 + (co.y / (2.0 * max_r))
                    v = 0.5 + (co.z / (2.0 * max_r))
                    loop[uv_layer].uv = (u, v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def _build_tire(name, tire_r, rim_r, width, mat_sidewall, mat_tread, col):
    """
    Build realistic Pirelli P Zero tire carcass + genuine 3D circumferential tread blocks!
    Local coords: X = wheel axis (+X outward), Y/Z = wheel plane.
    """
    hw = width * 0.5
    # Smooth sculpted tire cross-section profile (inner bead -> inner sidewall -> shoulder -> tread crown -> outer sidewall -> rim protector -> outer bead)
    # Tread base sits 7 mm below outer tire_r so 3D tread blocks reach exact tire_r!
    r_base = tire_r - 0.0065
    profile = [
        (-hw + 0.015, rim_r - 0.004),
        (-hw + 0.002, rim_r + 0.010),
        (-hw - 0.006, rim_r + 0.036),   # inner sidewall bulge
        (-hw - 0.002, rim_r + 0.072),
        (-hw + 0.016, r_base - 0.008),  # inner rounded shoulder
        (-hw + 0.036, r_base),          # tread bed start
        ( 0.000,      r_base + 0.002),  # slight tread crown
        ( hw - 0.036, r_base),          # tread bed end
        ( hw - 0.016, r_base - 0.008),  # outer rounded shoulder
        ( hw + 0.003, rim_r + 0.072),   # outer sidewall upper
        ( hw + 0.008, rim_r + 0.038),   # outer sidewall bulge
        ( hw + 0.010, rim_r + 0.014),   # Pirelli rim-protector lip!
        ( hw - 0.006, rim_r + 0.002),
        ( hw - 0.015, rim_r - 0.004),
    ]
    bm = bmesh.new()
    _revolve_profile_x(bm, profile, segments=80, uv_sidewall=True, max_r=tire_r)
    tire_carcass = create_mesh_object(f"{name}_Carcass", bm, col, mat=mat_sidewall, smooth=True)

    # Genuine 3D Pirelli P Zero Asymmetric Tread Blocks (5 ribs separated by 4 deep circumferential grooves!)
    bm_tr = bmesh.new()
    tread_w = width - 0.056
    # 5 rib x-bounds (outer shoulder wider for dry cornering grip, 4 longitudinal rain grooves)
    rib_specs = [
        (-0.50, -0.33, 18.0),   # inner shoulder blocks
        (-0.29, -0.14, -14.0),  # inner mid rib
        (-0.10,  0.08,  10.0),  # center rib
        ( 0.12,  0.28, -12.0),  # outer mid rib
        ( 0.32,  0.50,  16.0),  # wide outer P Zero performance shoulder!
    ]
    n_blocks = 68
    d_ang = (2.0 * math.pi) / n_blocks
    block_h = 0.0072
    r_lo = r_base - 0.0015
    r_hi = r_base + block_h

    for (u0, u1, skew_deg) in rib_specs:
        x0 = u0 * tread_w
        x1 = u1 * tread_w
        skew_rad = math.radians(skew_deg) * (x1 - x0) / tire_r
        for b in range(n_blocks):
            a0 = b * d_ang + 0.06 * d_ang
            a1 = (b + 0.84) * d_ang
            # Slight angled sipes across block
            a0_r = a0 + skew_rad
            a1_r = a1 + skew_rad

            pts = [
                (x0, r_lo * math.cos(a0),   r_lo * math.sin(a0)),
                (x1, r_lo * math.cos(a0_r), r_lo * math.sin(a0_r)),
                (x1, r_lo * math.cos(a1_r), r_lo * math.sin(a1_r)),
                (x0, r_lo * math.cos(a1),   r_lo * math.sin(a1)),
                (x0, r_hi * math.cos(a0 + 0.04 * d_ang),   r_hi * math.sin(a0 + 0.04 * d_ang)),
                (x1, r_hi * math.cos(a0_r + 0.04 * d_ang), r_hi * math.sin(a0_r + 0.04 * d_ang)),
                (x1, r_hi * math.cos(a1_r - 0.04 * d_ang), r_hi * math.sin(a1_r - 0.04 * d_ang)),
                (x0, r_hi * math.cos(a1 - 0.04 * d_ang),   r_hi * math.sin(a1 - 0.04 * d_ang)),
            ]
            vs = [bm_tr.verts.new(Vector(p)) for p in pts]
            bm_tr.faces.new((vs[4], vs[5], vs[6], vs[7]))  # outer tread surface
            bm_tr.faces.new((vs[0], vs[1], vs[5], vs[4]))  # leading edge
            bm_tr.faces.new((vs[2], vs[3], vs[7], vs[6]))  # trailing edge
            bm_tr.faces.new((vs[1], vs[2], vs[6], vs[5]))  # right wall
            bm_tr.faces.new((vs[3], vs[0], vs[4], vs[7]))  # left wall

    bmesh.ops.recalc_face_normals(bm_tr, faces=bm_tr.faces)
    tread_obj = create_mesh_object(f"{name}_Tread3D", bm_tr, col, mat=mat_tread, smooth=False)
    tread_obj.parent = tire_carcass
    return tire_carcass


def _build_taigete_rim(name, rim_r, width, concave_depth, mats, col):
    """
    23-inch Lamborghini Taigete Forged Split-Y Alloy Rim:
      - Gloss-black inner barrel + diamond-cut machined outer flange lip
      - 5 concave Split-Y sculpted spokes (gloss-black structural body + diamond-cut machined front ribs!)
      - Recessed 5x130 lug hub with 5 hex titanium lug bolts
      - Raised Lamborghini Golden Bull Crest Center Cap
      - Metallic TPMS valve stem
    """
    hw = width * 0.5
    rim_outer_x = hw - 0.012

    # 1. Inner Forged Barrel (Gloss Black)
    barrel_prof = [
        (-hw + 0.018, rim_r + 0.002),
        (-hw + 0.014, rim_r - 0.014),
        (-hw + 0.055, rim_r - 0.024),
        ( rim_outer_x - 0.055, rim_r - 0.022),
        ( rim_outer_x - 0.015, rim_r - 0.014),
        ( rim_outer_x + 0.002, rim_r - 0.002),
        ( rim_outer_x + 0.005, rim_r + 0.006),
        ( rim_outer_x - 0.006, rim_r + 0.007),
        ( rim_outer_x - 0.020, rim_r - 0.006),
        (-hw + 0.026, rim_r - 0.008),
    ]
    bm_b = bmesh.new()
    _revolve_profile_x(bm_b, barrel_prof, segments=72)
    rim_barrel = create_mesh_object(f"{name}_Barrel", bm_b, col, mat=mats['wheel_black'], smooth=True)

    # Diamond-Cut Outer Machined Rim Lip Ring (catches dramatic studio rim highlight!)
    lip_prof = [
        (rim_outer_x - 0.002, rim_r - 0.011),
        (rim_outer_x + 0.006, rim_r - 0.008),
        (rim_outer_x + 0.007, rim_r + 0.005),
        (rim_outer_x + 0.001, rim_r + 0.007),
    ]
    bm_lip = bmesh.new()
    _revolve_profile_x(bm_lip, lip_prof, segments=72)
    lip_obj = create_mesh_object(f"{name}_MachinedLip", bm_lip, col, mat=mats['wheel_machined'], smooth=True)
    lip_obj.parent = rim_barrel

    # 2. 5 Split-Y Taigete Concave Sculpted Spokes (Gloss-Black Structural Spokes + Machined Diamond-Cut Front Face!)
    hub_x = rim_outer_x - concave_depth
    bm_sp_blk = bmesh.new()
    bm_sp_mac = bmesh.new()

    def _add_spoke_arm(bm, p0, p1, p2, w0, w1, w2, thick, front_only=False):
        """Build a sharply tapered beveled Lamborghini spoke beam along 3 points (p0 -> p1 -> p2)."""
        pts_c = [Vector(p0), Vector(p1), Vector(p2)]
        ws = [w0, w1, w2]
        rings = []
        for idx, (pc, w) in enumerate(zip(pts_c, ws)):
            tang = (pts_c[min(2, idx + 1)] - pts_c[max(0, idx - 1)]).normalized()
            # In-plane perpendicular vector (in YZ plane)
            lat = Vector((1, 0, 0)).cross(tang).normalized()
            ax = Vector((1, 0, 0))
            if front_only:
                # Thin crisp diamond-cut machined front face standing 2.5 mm proud!
                sec = [
                    pc + ax * 0.0030 - lat * (w * 0.72),
                    pc + ax * 0.0030 + lat * (w * 0.72),
                    pc - ax * 0.0025 + lat * (w * 0.85),
                    pc - ax * 0.0025 - lat * (w * 0.85),
                ]
            else:
                # Deep angular I-beam sculpted spoke body
                sec = [
                    pc + ax * 0.001 - lat * w,
                    pc + ax * 0.001 + lat * w,
                    pc - ax * (thick * 0.55) + lat * (w * 1.18),
                    pc - ax * thick + lat * (w * 0.65),
                    pc - ax * thick - lat * (w * 0.65),
                    pc - ax * (thick * 0.55) - lat * (w * 1.18),
                ]
            rings.append([bm.verts.new(v) for v in sec])
        n_s = len(rings[0])
        for i in range(len(rings) - 1):
            for k in range(n_s):
                nk = (k + 1) % n_s
                bm.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
        bm.faces.new(tuple(reversed(rings[0])))
        bm.faces.new(tuple(rings[-1]))

    r_hub = 0.072
    r_fork = 0.145
    r_rim_in = rim_r - 0.012
    for i in range(5):
        # Phase offset 36 deg opens a wide clean window at 0 deg (9 o'clock) & 180 deg (3 o'clock) for caliper branding!
        base_ang = math.radians(i * 72.0 + 36.0)
        p_hub = (hub_x, r_hub * math.cos(base_ang), r_hub * math.sin(base_ang))
        p_mid = (hub_x + concave_depth * 0.34, r_fork * math.cos(base_ang), r_fork * math.sin(base_ang))

        for sgn in [-1.0, 1.0]:
            ang_mid = base_ang + math.radians(sgn * 7.5)
            ang_tip = base_ang + math.radians(sgn * 16.5)
            p_b0 = (hub_x + concave_depth * 0.10, (r_hub + 0.008) * math.cos(base_ang + math.radians(sgn * 3.5)),
                    (r_hub + 0.008) * math.sin(base_ang + math.radians(sgn * 3.5)))
            p_b1 = (hub_x + concave_depth * 0.45, (r_fork + 0.018) * math.cos(ang_mid),
                    (r_fork + 0.018) * math.sin(ang_mid))
            p_b2 = (rim_outer_x - 0.004, r_rim_in * math.cos(ang_tip), r_rim_in * math.sin(ang_tip))

            _add_spoke_arm(bm_sp_blk, p_b0, p_b1, p_b2, 0.014, 0.013, 0.011, thick=0.028, front_only=False)
            _add_spoke_arm(bm_sp_mac, p_b0, p_b1, p_b2, 0.011, 0.010, 0.009, thick=0.005, front_only=True)

        p_w1 = (hub_x + concave_depth * 0.28, (r_hub + 0.055) * math.cos(base_ang - math.radians(5.5)),
                (r_hub + 0.055) * math.sin(base_ang - math.radians(5.5)))
        p_w2 = (hub_x + concave_depth * 0.28, (r_hub + 0.055) * math.cos(base_ang + math.radians(5.5)),
                (r_hub + 0.055) * math.sin(base_ang + math.radians(5.5)))
        _add_spoke_arm(bm_sp_blk, p_w1, p_mid, p_w2, 0.009, 0.010, 0.009, thick=0.018, front_only=False)

    bmesh.ops.recalc_face_normals(bm_sp_blk, faces=bm_sp_blk.faces)
    spokes_blk = create_mesh_object(f"{name}_Spokes_Black", bm_sp_blk, col, mat=mats['wheel_black'], smooth=True)
    add_bevel(spokes_blk, width=0.0018, segments=2)
    spokes_blk.parent = rim_barrel

    bmesh.ops.recalc_face_normals(bm_sp_mac, faces=bm_sp_mac.faces)
    spokes_mac = create_mesh_object(f"{name}_Spokes_Machined", bm_sp_mac, col, mat=mats['wheel_machined'], smooth=True)
    add_bevel(spokes_mac, width=0.0012, segments=2)
    spokes_mac.parent = rim_barrel

    # 3. Sculpted Center Hub Bowl, 5x130 Titanium Lug Bolts & Valve Stem
    hub_prof = [
        (hub_x - 0.032, 0.088),
        (hub_x + 0.004, 0.084),
        (hub_x + 0.008, 0.074),
        (hub_x - 0.010, 0.056),
        (hub_x - 0.010, 0.034),
        (hub_x + 0.006, 0.032),
        (hub_x + 0.008, 0.000),
    ]
    bm_h = bmesh.new()
    _revolve_profile_x(bm_h, hub_prof, segments=48)
    hub_obj = create_mesh_object(f"{name}_CenterHub", bm_h, col, mat=mats['wheel_black'], smooth=True)
    hub_obj.parent = rim_barrel

    bm_lug = bmesh.new()
    for i in range(5):
        ang = math.radians(i * 72.0 + 72.0)
        ly = 0.064 * math.cos(ang)
        lz = 0.064 * math.sin(ang)
        ret = bmesh.ops.create_cone(bm_lug, cap_ends=True, cap_tris=False, segments=6,
                                    radius1=0.0095, radius2=0.0085, depth=0.018)
        bmesh.ops.rotate(bm_lug, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'), verts=ret['verts'])
        bmesh.ops.translate(bm_lug, vec=(hub_x - 0.002, ly, lz), verts=ret['verts'])
    ret_v = bmesh.ops.create_cone(bm_lug, cap_ends=True, cap_tris=False, segments=12,
                                  radius1=0.0045, radius2=0.0038, depth=0.024)
    bmesh.ops.translate(bm_lug, vec=(rim_outer_x - 0.022, 0.0, -(rim_r - 0.032)), verts=ret_v['verts'])
    bmesh.ops.recalc_face_normals(bm_lug, faces=bm_lug.faces)
    lugs = create_mesh_object(f"{name}_LugBolts", bm_lug, col, mat=mats['brushed_alu'], smooth=True)
    lugs.parent = rim_barrel

    # 4. Raised Lamborghini Golden Bull Crest Center Cap
    bm_cc = bmesh.new()
    cap_r = 0.032
    cap_x = hub_x + 0.0095
    n_c = 36
    v_ctr = bm_cc.verts.new(Vector((cap_x + 0.003, 0.0, 0.0)))
    ring = [bm_cc.verts.new(Vector((cap_x, cap_r * math.cos(2 * math.pi * k / n_c), cap_r * math.sin(2 * math.pi * k / n_c)))) for k in range(n_c)]
    uv_l = bm_cc.loops.layers.uv.new("UVMap")
    for k in range(n_c):
        nk = (k + 1) % n_c
        f = bm_cc.faces.new((v_ctr, ring[k], ring[nk]))
        for lp in f.loops:
            u = 0.5 - (lp.vert.co.y / (2.0 * cap_r))
            v = 0.5 + (lp.vert.co.z / (2.0 * cap_r))
            lp[uv_l].uv = (u, v)
    bmesh.ops.recalc_face_normals(bm_cc, faces=bm_cc.faces)
    cap_obj = create_mesh_object(f"{name}_CenterCap_Crest", bm_cc, col, mat=mats['lambo_crest'], smooth=True)
    cap_obj.parent = rim_barrel

    return rim_barrel


def _build_brake_assembly(name, rotor_r, rotor_thick, hub_x, is_front, is_left, mats, col):
    """
    440 mm Front / 370 mm Rear Cross-Drilled Carbon-Ceramic Brake Disc +
    Massive 10-Piston (Front) / 6-Piston (Rear) Yellow Lamborghini Caliper with correctly oriented LAMBORGHINI Branding!
    """
    rotor_x = hub_x - 0.048
    ht = rotor_thick * 0.5

    # 1. Cross-Drilled Carbon-Ceramic Rotor Disc
    bm_r = bmesh.new()
    n_seg = 64
    r_hat = rotor_r * 0.53
    f_out, f_in, b_out, b_in = [], [], [], []
    for k in range(n_seg):
        ang = 2 * math.pi * k / n_seg
        ca, sa = math.cos(ang), math.sin(ang)
        f_out.append(bm_r.verts.new(Vector((rotor_x + ht, rotor_r * ca, rotor_r * sa))))
        f_in.append(bm_r.verts.new(Vector((rotor_x + ht, r_hat * ca, r_hat * sa))))
        b_out.append(bm_r.verts.new(Vector((rotor_x - ht, rotor_r * ca, rotor_r * sa))))
        b_in.append(bm_r.verts.new(Vector((rotor_x - ht, r_hat * ca, r_hat * sa))))
    uv_l = bm_r.loops.layers.uv.new("UVMap")
    for k in range(n_seg):
        nk = (k + 1) % n_seg
        for verts in [(f_in[k], f_out[k], f_out[nk], f_in[nk]),
                      (b_out[k], b_in[k], b_in[nk], b_out[nk]),
                      (f_out[k], b_out[k], b_out[nk], f_out[nk])]:
            f = bm_r.faces.new(verts)
            for lp in f.loops:
                lp[uv_l].uv = (0.5 + lp.vert.co.y / (2.0 * rotor_r), 0.5 + lp.vert.co.z / (2.0 * rotor_r))
    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
    rotor = create_mesh_object(f"{name}_CeramicRotor", bm_r, col, mat=mats['brake_rotor'], smooth=True)

    bm_hat = bmesh.new()
    ret = bmesh.ops.create_cone(bm_hat, cap_ends=True, cap_tris=False, segments=36,
                                radius1=r_hat, radius2=r_hat * 0.88, depth=0.048)
    bmesh.ops.rotate(bm_hat, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'), verts=ret['verts'])
    bmesh.ops.translate(bm_hat, vec=(rotor_x + 0.012, 0.0, 0.0), verts=ret['verts'])
    for b in range(10):
        ang = 2 * math.pi * b / 10
        ret_b = bmesh.ops.create_cone(bm_hat, cap_ends=True, cap_tris=False, segments=8,
                                      radius1=0.006, radius2=0.006, depth=0.012)
        bmesh.ops.rotate(bm_hat, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'), verts=ret_b['verts'])
        bmesh.ops.translate(bm_hat, vec=(rotor_x + ht + 0.004, (r_hat + 0.006) * math.cos(ang), (r_hat + 0.006) * math.sin(ang)), verts=ret_b['verts'])
    bmesh.ops.recalc_face_normals(bm_hat, faces=bm_hat.faces)
    hat = create_mesh_object(f"{name}_RotorHat", bm_hat, col, mat=mats['satin_black'], smooth=True)
    hat.parent = rotor

    # 2. Massive Sculpted Yellow Lamborghini Brake Caliper
    # On Right wheels (+X): trailing/rear is local -Y (180 deg), leading/front is local +Y (0 deg).
    # On Left wheels (-X, rotated 180 Z): trailing/rear is local +Y (0 deg), leading/front is local -Y (180 deg)!
    on_local_pos_y = (is_front and is_left) or ((not is_front) and (not is_left))
    ang_center = math.radians(0.0 if on_local_pos_y else 180.0)
    arc_span = math.radians(92.0 if is_front else 68.0)
    cal_r_in = rotor_r * 0.62
    cal_r_out = rotor_r + (0.036 if is_front else 0.028)
    cal_x_out = rotor_x + ht + (0.036 if is_front else 0.028)
    cal_x_in = rotor_x - ht - 0.028

    bm_cal = bmesh.new()
    n_arc = 14
    rings = []
    for i in range(n_arc + 1):
        t = i / n_arc
        ang = ang_center - arc_span * 0.5 + arc_span * t
        end_env = math.sin(math.pi * t) ** 0.35
        r_lo = cal_r_in + 0.015 * (1.0 - end_env)
        r_hi = cal_r_out - 0.012 * (1.0 - end_env)
        xo = cal_x_out - 0.010 * (1.0 - end_env)
        ca, sa = math.cos(ang), math.sin(ang)
        sec = [
            (cal_x_in, r_lo * ca, r_lo * sa),
            (cal_x_in, r_hi * ca, r_hi * sa),
            (xo - 0.008, (r_hi + 0.004) * ca, (r_hi + 0.004) * sa),
            (xo, (r_hi - 0.014) * ca, (r_hi - 0.014) * sa),
            (xo, (r_lo + 0.010) * ca, (r_lo + 0.010) * sa),
            (xo - 0.010, r_lo * ca, r_lo * sa),
        ]
        rings.append([bm_cal.verts.new(Vector(p)) for p in sec])
    for i in range(n_arc):
        for k in range(6):
            nk = (k + 1) % 6
            bm_cal.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
    bm_cal.faces.new(tuple(reversed(rings[0]))); bm_cal.faces.new(tuple(rings[-1]))
    bmesh.ops.recalc_face_normals(bm_cal, faces=bm_cal.faces)
    caliper = create_mesh_object(f"{name}_Caliper_Yellow", bm_cal, col, mat=mats['caliper_yellow'], smooth=True)
    add_subsurf(caliper, levels=1, render_levels=2)
    caliper.parent = rotor

    # Curved LAMBORGHINI Logo Decal Plate cleanly framed inside the open Taigete spoke window!
    bm_lg = bmesh.new()
    n_lg = 12
    lg_span = arc_span * 0.48
    r_mid = 0.5 * (cal_r_in + cal_r_out)
    hr_lg = 0.019 if is_front else 0.015
    v_lo, v_hi = [], []
    for i in range(n_lg + 1):
        t = i / n_lg
        ang = ang_center - lg_span * 0.5 + lg_span * t
        ca, sa = math.cos(ang), math.sin(ang)
        v_lo.append(bm_lg.verts.new(Vector((cal_x_out + 0.0025, (r_mid - hr_lg) * ca, (r_mid - hr_lg) * sa))))
        v_hi.append(bm_lg.verts.new(Vector((cal_x_out + 0.0025, (r_mid + hr_lg) * ca, (r_mid + hr_lg) * sa))))
    uv_l = bm_lg.loops.layers.uv.new("UVMap")
    for i in range(n_lg):
        f = bm_lg.faces.new((v_lo[i], v_lo[i + 1], v_hi[i + 1], v_hi[i]))
        u0 = i / n_lg
        u1 = (i + 1) / n_lg
        # Rotate upright wordmark 90 deg CCW on 3 o'clock (ang=0): u: 0->1 bottom->top, v=1 inward (v_lo), v=0 outward (v_hi)!
        # On 9 o'clock (ang=180): u: 0->1 top->bottom, v=1 inward (v_lo), v=0 outward (v_hi)!
        uvs = [(u0, 1.0), (u1, 1.0), (u1, 0.0), (u0, 0.0)]
        for lp, uv in zip(f.loops, uvs):
            lp[uv_l].uv = uv
    bmesh.ops.recalc_face_normals(bm_lg, faces=bm_lg.faces)
    logo = create_mesh_object(f"{name}_Caliper_Logo", bm_lg, col, mat=mats['caliper_logo'], smooth=True)
    logo.parent = rotor

    return rotor


def _build_complete_wheel(label, pos_xyz, tire_r, rim_r, width, concave,
                          rotor_r, rotor_t, is_front, is_left, mats, col):
    root = bpy.data.objects.new(f"Wheel_Assembly_{label}", None)
    root.empty_display_size = 0.15
    col.objects.link(root)
    root.location = pos_xyz

    if is_left:
        root.rotation_euler = (0.0, 0.0, math.pi)
    camber = math.radians(-0.6)
    root.rotation_euler.y = camber if not is_left else -camber

    mat_sw = mats['tire_front'] if is_front else mats['tire_rear']
    tire = _build_tire(f"Tire_{label}", tire_r, rim_r, width, mat_sw, mats['tire_tread'], col)
    tire.parent = root

    rim = _build_taigete_rim(f"Rim_{label}", rim_r, width, concave, mats, col)
    rim.parent = root

    hub_x = width * 0.5 - 0.012 - concave
    brake = _build_brake_assembly(f"Brake_{label}", rotor_r, rotor_t, hub_x, is_front, is_left, mats, col)
    brake.parent = root

    return root


def build_all_wheels(mats):
    col = get_or_create_collection("03_Wheels_Tires_Brakes")

    # Right Front (+X, +Y)
    _build_complete_wheel(
        "FR", ( FRONT_WHEEL_X, Y_FRONT_AXLE, FRONT_TIRE_RADIUS),
        FRONT_TIRE_RADIUS, FRONT_RIM_RADIUS, FRONT_TIRE_WIDTH, 0.042,
        FRONT_ROTOR_RADIUS, FRONT_ROTOR_THICK, is_front=True, is_left=False, mats=mats, col=col
    )
    # Left Front (-X, +Y)
    _build_complete_wheel(
        "FL", (-FRONT_WHEEL_X, Y_FRONT_AXLE, FRONT_TIRE_RADIUS),
        FRONT_TIRE_RADIUS, FRONT_RIM_RADIUS, FRONT_TIRE_WIDTH, 0.042,
        FRONT_ROTOR_RADIUS, FRONT_ROTOR_THICK, is_front=True, is_left=True, mats=mats, col=col
    )
    # Right Rear (+X, -Y) - wider 325 tire & deeper concave dish!
    _build_complete_wheel(
        "RR", ( REAR_WHEEL_X, Y_REAR_AXLE, REAR_TIRE_RADIUS),
        REAR_TIRE_RADIUS, REAR_RIM_RADIUS, REAR_TIRE_WIDTH, 0.062,
        REAR_ROTOR_RADIUS, REAR_ROTOR_THICK, is_front=False, is_left=False, mats=mats, col=col
    )
    # Left Rear (-X, -Y)
    _build_complete_wheel(
        "RL", (-REAR_WHEEL_X, Y_REAR_AXLE, REAR_TIRE_RADIUS),
        REAR_TIRE_RADIUS, REAR_RIM_RADIUS, REAR_TIRE_WIDTH, 0.062,
        REAR_ROTOR_RADIUS, REAR_ROTOR_THICK, is_front=False, is_left=True, mats=mats, col=col
    )
    return col
