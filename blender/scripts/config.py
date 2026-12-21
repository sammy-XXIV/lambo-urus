"""
Lamborghini Urus - Exact Real-World Dimensions, Coordinate System & Geometry Utilities
Coordinate System:
  +Y = Forward (Nose at +2.556 m, Rear bumper at -2.556 m)
  +X = Right / Passenger side (LHD), -X = Left / Driver side
  +Z = Up (Ground plane at Z = 0.0 m)
Scale: 1 Blender Unit = 1.0 Meter
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

# ==============================================================================
# REAL-WORLD LAMBORGHINI URUS DIMENSIONS (meters)
# ==============================================================================
LENGTH = 5.112
HALF_LENGTH = LENGTH / 2.0        # 2.556 m
WIDTH = 2.016                     # Excl. mirrors
HALF_WIDTH = WIDTH / 2.0          # 1.008 m
WIDTH_MIRRORS = 2.181
HEIGHT = 1.625                    # Sport/Corsa commercial stance (std 1.638 m)
WHEELBASE = 3.003

FRONT_OVERHANG = 1.060
REAR_OVERHANG = 1.049
Y_FRONT_AXLE = HALF_LENGTH - FRONT_OVERHANG   # +1.496 m
Y_REAR_AXLE = Y_FRONT_AXLE - WHEELBASE        # -1.507 m

# Track & staggered 23" Taigete Wheel Specs
# Front: 285/35 ZR23 on 10.0J x 23 ET28 -> outer tire dia ~784 mm (R = 0.392 m)
# Rear:  325/30 ZR23 on 11.5J x 23 ET22 -> outer tire dia ~780 mm (R = 0.390 m)
FRONT_TIRE_RADIUS = 0.392
FRONT_TIRE_WIDTH = 0.285
FRONT_RIM_RADIUS = 0.2921         # 23 inches / 2 = 11.5 in = 0.2921 m
FRONT_WHEEL_X = 0.855             # Outer tire face at 0.855 + 0.1425 = 0.9975 m

REAR_TIRE_RADIUS = 0.392          # Matched visual diameter for level stance
REAR_TIRE_WIDTH = 0.325
REAR_RIM_RADIUS = 0.2921
REAR_WHEEL_X = 0.842              # Outer tire face at 0.842 + 0.1625 = 1.0045 m

# Brake dimensions
FRONT_ROTOR_RADIUS = 0.220        # 440 mm carbon-ceramic
FRONT_ROTOR_THICK = 0.040
REAR_ROTOR_RADIUS = 0.185         # 370 mm carbon-ceramic
REAR_ROTOR_THICK = 0.030

# Ground clearance (Corsa/Sport studio stance)
GROUND_CLEARANCE = 0.175

# Key longitudinal stations (Y)
Y_NOSE = 2.556
Y_HOOD_FRONT = 2.415
Y_HOOD_REAR = 1.080               # Base of windshield cowl
Y_A_PILLAR_TOP = 0.260            # Top of windshield
Y_ROOF_PEAK = -0.120              # Highest roof point
Y_B_PILLAR = -0.180
Y_C_PILLAR_BASE = -1.350
Y_ROOF_END = -1.960               # End of roofline before rear spoiler
Y_REAR_GLASS_BOT = -2.380         # Base of fastback rear glass
Y_REAR_TAIL = -2.556

# Wheel arch geometry parameters
ARCH_FRONT_R = 0.442              # Clearance around 0.392 m tire (~50 mm arch gap)
ARCH_REAR_R = 0.445
ARCH_CENTER_Z = 0.405             # Slightly above axle for planted sport stance

# Directory paths
BASE_DIR = "/home/antigravity/lamborghini_urus"
TEX_DIR = f"{BASE_DIR}/textures"
PREV_DIR = f"{BASE_DIR}/previews"
RENDER_DIR = f"{BASE_DIR}/renders"


# ==============================================================================
# COLLECTION & OBJECT HELPERS
# ==============================================================================
def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
    else:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def set_smooth(obj, auto_angle_deg=None):
    if obj.type != 'MESH':
        return
    mesh = obj.data
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    if auto_angle_deg is not None and hasattr(mesh, "use_auto_smooth"):
        mesh.use_auto_smooth = True
        mesh.auto_smooth_angle = math.radians(auto_angle_deg)
    mesh.update()


def add_mirror(obj, axis='X', use_clip=True, bisect=False, merge_limit=0.0005):
    mod = obj.modifiers.new("Mirror", 'MIRROR')
    mod.use_axis = (axis == 'X', axis == 'Y', axis == 'Z')
    mod.use_clip = use_clip
    mod.use_bisect_axis = (bisect and axis == 'X', bisect and axis == 'Y', bisect and axis == 'Z')
    mod.merge_threshold = merge_limit
    return mod


def add_subsurf(obj, levels=2, render_levels=3):
    mod = obj.modifiers.new("Subsurf", 'SUBSURF')
    mod.levels = levels
    mod.render_levels = render_levels
    mod.subdivision_type = 'CATMULL_CLARK'
    return mod


def add_solidify(obj, thickness=0.008, offset=-1.0, rim=True):
    mod = obj.modifiers.new("Solidify", 'SOLIDIFY')
    mod.thickness = thickness
    mod.offset = offset
    mod.use_rim = rim
    return mod


def add_bevel(obj, width=0.004, segments=2, angle_limit_deg=30.0):
    mod = obj.modifiers.new("Bevel", 'BEVEL')
    mod.width = width
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    mod.angle_limit = math.radians(angle_limit_deg)
    mod.harden_normals = False
    return mod


def add_weighted_normal(obj):
    if obj.type == 'MESH':
        if hasattr(obj.data, "use_auto_smooth"):
            obj.data.use_auto_smooth = True
        mod = obj.modifiers.new("WeightedNormal", 'WEIGHTED_NORMAL')
        mod.keep_sharp = True
        return mod
    return None


def assign_mat(obj, mat):
    if mat is None:
        return
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat


def create_mesh_object(name, bm, col, mat=None, smooth=True, auto_angle=None):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    if mat is not None:
        assign_mat(obj, mat)
    if smooth:
        set_smooth(obj, auto_angle)
    return obj


def build_loft_grid(name, grid, col, mat=None, close_u=False, close_v=False,
                    creased_rows=None, creased_cols=None, crease_val=0.85):
    """
    Build a clean quad surface mesh from a 2D list of (x, y, z) tuples:
    grid[row][col] -> vertex.
    """
    bm = bmesh.new()
    nrows = len(grid)
    ncols = len(grid[0])
    verts = [[bm.verts.new(Vector(pt)) for pt in row] for row in grid]

    for r in range(nrows - (0 if close_u else 1)):
        r_next = (r + 1) % nrows
        for c in range(ncols - (0 if close_v else 1)):
            c_next = (c + 1) % ncols
            v00 = verts[r][c]
            v01 = verts[r][c_next]
            v11 = verts[r_next][c_next]
            v10 = verts[r_next][c]
            try:
                bm.faces.new((v00, v01, v11, v10))
            except ValueError:
                pass

    bm.edges.ensure_lookup_table()
    crease_layer = bm.edges.layers.float.new("crease_edge")

    if creased_rows:
        for r in creased_rows:
            if 0 <= r < nrows:
                for c in range(ncols - 1):
                    e = bm.edges.get((verts[r][c], verts[r][c + 1]))
                    if e:
                        e[crease_layer] = crease_val

    if creased_cols:
        for c in creased_cols:
            if 0 <= c < ncols:
                for r in range(nrows - 1):
                    e = bm.edges.get((verts[r][c], verts[r + 1][c]))
                    if e:
                        e[crease_layer] = crease_val

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_object(name, bm, col, mat=mat, smooth=True)


def interp_curve(pts, t_val):
    """Piecewise-smooth Catmull-Rom / cubic Hermite interpolation along sorted (y, val) pairs."""
    if t_val <= pts[0][0]:
        return pts[0][1]
    if t_val >= pts[-1][0]:
        return pts[-1][1]
    for i in range(len(pts) - 1):
        y0, v0 = pts[i]
        y1, v1 = pts[i + 1]
        if y0 <= t_val <= y1:
            u = (t_val - y0) / (y1 - y0)
            # Smoothstep-blended Catmull-Rom tangent estimate
            m0 = (pts[i + 1][1] - pts[max(0, i - 1)][1]) / max(1e-6, pts[i + 1][0] - pts[max(0, i - 1)][0])
            m1 = (pts[min(len(pts) - 1, i + 2)][1] - pts[i][1]) / max(1e-6, pts[min(len(pts) - 1, i + 2)][0] - pts[i][0])
            # Clamp overshoot (Monotone Hermite)
            sec = (v1 - v0) / max(1e-6, y1 - y0)
            if sec == 0:
                m0 = m1 = 0.0
            else:
                if m0 * sec < 0:
                    m0 = 0.0
                if m1 * sec < 0:
                    m1 = 0.0
                a = m0 / sec
                b = m1 / sec
                if a * a + b * b > 9.0:
                    tau = 3.0 / math.sqrt(a * a + b * b)
                    m0 = tau * a * sec
                    m1 = tau * b * sec
            h = y1 - y0
            h00 = 2 * u**3 - 3 * u**2 + 1
            h10 = u**3 - 2 * u**2 + u
            h01 = -2 * u**3 + 3 * u**2
            h11 = u**3 - u**2
            return h00 * v0 + h10 * h * m0 + h01 * v1 + h11 * h * m1
    return pts[-1][1]


# ==============================================================================
# MASTER LAMBORGHINI URUS PROFILE SPLINES (calibrated from official dimensions)
# Points sorted ascending in Y (from rear -2.556 to front +2.556)
# ==============================================================================

# Centerline upper silhouette Z(y): Rear diffuser/bumper -> Rear glass -> Roof -> Windshield -> Hood -> Nose
PROFILE_CENTER_Z = [
    (-2.556, 0.860),   # Rear bumper upper lip
    (-2.480, 1.070),   # Taillight deck
    (-2.380, 1.195),   # Base of fastback rear glass / ducktail lip
    (-2.150, 1.385),   # Mid rear glass
    (-1.950, 1.530),   # Rear roof spoiler trailing edge
    (-1.550, 1.585),   # Rear roof slope
    (-0.900, 1.618),   # Mid-rear roof
    (-0.150, 1.628),   # Roof peak (above B-pillar)
    ( 0.260, 1.590),   # Top of windshield header
    ( 0.680, 1.345),   # Mid windshield
    ( 1.080, 1.095),   # Base of windshield (cowl)
    ( 1.450, 1.055),   # Rear hood power dome
    ( 1.950, 0.965),   # Mid hood slope
    ( 2.320, 0.855),   # Front hood nose slope
    ( 2.450, 0.775),   # Hood leading edge / crest
    ( 2.556, 0.620),   # Front bumper pointed nose peak
]

# Side beltline (window sill / shoulder crease) Z(y) - classic rising Urus wedge
PROFILE_BELTLINE_Z = [
    (-2.520, 1.070),   # Rear taillight corner
    (-2.250, 1.165),   # Rear quarter shoulder peak
    (-1.700, 1.185),   # Rear haunch crest above rear wheel
    (-1.100, 1.150),   # Rear door shoulder
    (-0.200, 1.115),   # B-pillar beltline
    ( 0.600, 1.080),   # Front door beltline
    ( 1.120, 1.055),   # A-pillar mirror shoulder
    ( 1.600, 1.015),   # Front fender crest
    ( 2.080, 0.915),   # Above headlight outer corner
    ( 2.380, 0.790),   # Headlight nose wrap
    ( 2.520, 0.660),   # Front corner nose
]

# Roof edge rail height Z(y) at roof-side cant rail
PROFILE_ROOF_SIDE_Z = [
    (-1.950, 1.495),
    (-1.550, 1.550),
    (-0.900, 1.580),
    (-0.150, 1.588),
    ( 0.260, 1.555),
]

# Half-width at beltline/shoulder X(y) - aggressive Urus wide hips & tapered nose/tail
PROFILE_BELTLINE_X = [
    (-2.556, 0.620),   # Tapered rear corner
    (-2.420, 0.865),   # Rear bumper corner wrap
    (-2.100, 0.960),   # Rear quarter taper
    (-1.507, 1.006),   # Peak width over rear wheel haunch!
    (-1.000, 0.975),   # Rear door wide hip
    (-0.200, 0.950),   # Mid cabin waist (slight coke-bottle taper)
    ( 0.650, 0.955),   # Front door
    ( 1.496, 0.998),   # Peak width over front wheel fender!
    ( 2.050, 0.935),   # Front fender taper
    ( 2.380, 0.815),   # Front bumper cheek
    ( 2.510, 0.560),   # Tapered nose sides
    ( 2.556, 0.220),   # Pointed hexagonal nose tip
]

# Half-width at lower rocker/body skirt X(y)
PROFILE_LOWER_X = [
    (-2.556, 0.580),
    (-2.350, 0.850),
    (-1.950, 0.955),
    (-1.507, 1.008),   # Rear arch outer flare
    (-1.000, 0.945),   # Sculpted door lower tuck-in
    (-0.150, 0.930),   # Narrowed waist under door scallop
    ( 0.750, 0.940),   # Front door lower
    ( 1.496, 1.004),   # Front arch outer flare
    ( 2.100, 0.930),
    ( 2.400, 0.790),
    ( 2.540, 0.450),
    ( 2.556, 0.180),
]

# Half-width at greenhouse roof rail X(y) - aggressive tumblehome (supercar 2/3-1/3 look)
PROFILE_ROOF_X = [
    (-2.380, 0.680),   # Base of rear window width
    (-1.950, 0.610),   # Rear roof spoiler width
    (-1.350, 0.675),   # C-pillar cant rail
    (-0.200, 0.705),   # Peak cabin roof width
    ( 0.260, 0.690),   # Top of windshield width
    ( 1.080, 0.835),   # Base of windshield cowl width
]

# Lower sill / rocker bottom Z(y)
PROFILE_SILL_Z = [
    (-2.556, 0.265),   # Rear diffuser bottom (departure angle 26.8 deg!)
    (-2.250, 0.235),
    (-1.950, 0.195),
    (-1.050, 0.180),   # Rocker under rear door
    ( 0.000, 0.175),   # Center rocker lowest clearance
    ( 1.050, 0.178),   # Rocker under front door
    ( 2.000, 0.192),   # Behind front splitter
    ( 2.450, 0.210),   # Front splitter leading edge (approach angle 20.3 deg)
    ( 2.556, 0.228),
]


def eval_wheel_arch_z(y, axle_y, arch_r, center_z=ARCH_CENTER_Z):
    """
    Signature Lamborghini Urus FACETED HEXAGONAL wheel arch cutout height.
    Returns None if y is outside the wheel arch opening span.
    """
    dy = y - axle_y
    if abs(dy) >= arch_r:
        return None
    # Smoothly blended hexagonal-faceted arch profile (flat-ish top, angled 45 deg shoulders!)
    u = abs(dy) / arch_r  # 0 at top center, 1 at front/rear lip
    circ_z = center_z + math.sqrt(max(0.0, arch_r * arch_r - dy * dy))
    # Hexagonal envelope: flat top for u < 0.42, diagonal chamfer down to 1.0
    if u < 0.40:
        hex_z = center_z + arch_r * 0.965
    else:
        t = (u - 0.40) / 0.60
        hex_z = center_z + arch_r * (0.965 * (1.0 - t**1.35))
    # Blend 62% hexagonal, 38% circular for authentic Urus faceted-yet-organic arch
    return 0.62 * hex_z + 0.38 * circ_z


def body_surface_point(y, v):
    """
    Evaluate outer body side surface point (x, y, z) for right side (+X),
    v in [0.0 .. 1.0]:
      v = 0.00 -> lower sill bottom
      v = 0.18 -> lower rocker edge
      v = 0.36 -> lower door sculpted diagonal scallop trough
      v = 0.56 -> mid door muscular bulge
      v = 0.80 -> sharp rising Urus shoulder / beltline crease
      v = 0.92 -> upper shoulder shelf (haunch horizontal bevel)
      v = 1.00 -> window sill / hood side seam
    """
    z_bot = interp_curve(PROFILE_SILL_Z, y)
    z_belt = interp_curve(PROFILE_BELTLINE_Z, y)
    x_low = interp_curve(PROFILE_LOWER_X, y)
    x_belt = interp_curve(PROFILE_BELTLINE_X, y)

    # Side diagonal scallop depth between front & rear wheels
    # Runs diagonally upward from (y=+0.95, v=0.22) to (y=-0.95, v=0.45)
    scallop = 0.0
    if -1.08 < y < 1.05:
        y_norm = (y - (-1.08)) / (1.05 - (-1.08))  # 0 at rear, 1 at front
        # Smooth window along Y
        y_env = math.sin(math.pi * y_norm) ** 0.75
        v_center = 0.44 - 0.19 * y_norm            # rises toward rear!
        dv = (v - v_center) / 0.17
        if abs(dv) < 1.6:
            scallop = -0.055 * y_env * math.exp(-dv * dv * 1.4)

    # Rear & front haunch flare (muscular Lamborghini shoulder bulge over wheels)
    flare = 0.0
    for ay, amp in [(Y_FRONT_AXLE, 0.048), (Y_REAR_AXLE, 0.062)]:
        dy = (y - ay) / 0.52
        if abs(dy) < 1.8:
            # Stronger flare near upper arch & shoulder
            v_w = math.exp(-((v - 0.68) / 0.34) ** 2)
            flare += amp * math.exp(-dy * dy * 1.3) * v_w

    # Vertical cross-section profile
    z = z_bot + (z_belt - z_bot) * (v ** 0.92)

    # Horizontal cross-section contour (tumblehome, sharp beltline crease, lower rocker undercut)
    if v < 0.16:
        # Undercut rocker tuck
        t = v / 0.16
        x = x_low * (0.91 + 0.09 * math.sin(t * math.pi * 0.5))
    elif v < 0.80:
        t = (v - 0.16) / (0.80 - 0.16)
        base_x = x_low + (x_belt - x_low) * (t ** 0.85)
        # Subtle muscular outward barrel curvature
        bulge = 0.022 * math.sin(t * math.pi)
        x = base_x + bulge + scallop + flare
    else:
        # Upper shoulder shelf bevel (tucks inward from sharp beltline crease to window sill!)
        t = (v - 0.80) / 0.20
        shelf_tuck = 0.052 * (t ** 1.15)
        # Extra wide rear haunch shelf above rear wheel
        if -2.30 < y < -0.50:
            rear_env = math.sin(math.pi * (y - (-2.30)) / 1.80)
            shelf_tuck += 0.038 * rear_env * (t ** 1.1)
        x = x_belt + flare * (1.0 - 0.5 * t) - shelf_tuck

    return (x, y, z)
