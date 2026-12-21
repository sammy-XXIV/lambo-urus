"""
High-Resolution Procedural Texture Generator for Lamborghini Urus
Generates crisp 2K-4K PNG maps using PIL + numpy:
  1. lambo_crest.png           - Lamborghini golden/black shield crest with charging bull
  2. caliper_logo.png          - Crisp LAMBORGHINI wordmark for brake calipers
  3. tire_sidewall_front.png   - Pirelli P ZERO 285/35 ZR23 radial bump map
  4. tire_sidewall_rear.png    - Pirelli P ZERO 325/30 ZR23 radial bump map
  5. carbon_albedo.png         - 2x2 Twill carbon fiber weave albedo
  6. carbon_roughness.png      - 2x2 Twill carbon fiber specular/anisotropy map
  7. carbon_bump.png           - 2x2 Twill carbon fiber height/bump map
  8. qcitura_bump.png          - Lamborghini hexagonal Q-Citura seat leather quilting bump
  9. qcitura_stitch.png        - Yellow contrast hexagonal Q-Citura stitching mask
 10. cluster_ui.png            - 12.3" Lamborghini Corsa Digital Instrument Cluster
 11. infotainment_upper.png    - 10.1" Lamborghini LIS Navigation & Telemetry Display
 12. infotainment_lower.png    - 8.6" Climate & Vehicle Controls Display
 13. license_plate.png         - Sleek dark studio "URUS" show plate
 14. side_vent_badge.png       - Italian tricolor + URUS fender vent plaque
 15. rotor_ceramic.png         - Cross-drilled carbon-ceramic brake disc surface texture
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

TEX_DIR = "/home/antigravity/lamborghini_urus/textures"
os.makedirs(TEX_DIR, exist_ok=True)


def get_font(size, bold=True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def gen_lambo_crest():
    """Generate crisp 1024x1024 Lamborghini crest shield with golden charging bull."""
    W, H = 1024, 1024
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer gold shield polygon
    shield_outer = [
        (170, 80), (854, 80),
        (884, 145), (850, 560),
        (740, 770), (512, 955),
        (284, 770), (174, 560),
        (140, 145),
    ]
    # Inner black shield polygon
    def inset_poly(pts, scale=0.89):
        cx, cy = 512, 470
        return [(cx + (x - cx) * scale, cy + (y - cy) * scale) for x, y in pts]

    shield_mid = inset_poly(shield_outer, 0.93)
    shield_inner = inset_poly(shield_outer, 0.89)

    draw.polygon(shield_outer, fill=(214, 175, 68, 255))
    draw.polygon(shield_mid, fill=(140, 108, 30, 255))
    draw.polygon(shield_inner, fill=(14, 14, 16, 255))

    # Top gold banner divider
    draw.line([(186, 255), (838, 255)], fill=(214, 175, 68, 255), width=10)

    # LAMBORGHINI text
    font = get_font(62, bold=True)
    text = "LAMBORGHINI"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    draw.text(((W - tw) / 2, 152), text, fill=(230, 192, 82, 255), font=font)

    # Stylized sculpted golden charging bull silhouette
    bull_body = [
        # Tail whip
        (255, 430), (225, 395), (242, 385), (275, 420),
        # Rear haunch & back
        (315, 455), (415, 425), (535, 385), (625, 375),
        # Muscular neck & lowered head
        (690, 410), (748, 468),
        # Horns!
        (792, 422), (805, 432), (765, 488),
        # Snout & jaw
        (780, 520), (745, 545), (695, 525),
        # Chest & front charging legs
        (660, 560), (725, 665), (710, 755), (676, 750), (675, 665), (605, 595),
        # Second front leg
        (560, 660), (578, 765), (542, 765), (518, 650),
        # Belly
        (450, 610), (390, 625),
        # Hind legs
        (355, 715), (392, 785), (355, 795), (310, 705),
        (325, 625), (275, 685), (250, 765), (218, 755), (245, 650), (295, 535),
    ]
    draw.polygon(bull_body, fill=(224, 185, 74, 255))

    # Muscular inner highlight strokes on bull
    highlight_poly = [
        (350, 470), (470, 435), (595, 405), (655, 435), (610, 495), (465, 525), (345, 520)
    ]
    draw.polygon(highlight_poly, fill=(246, 215, 118, 255))
    # Subtle dark muscle contour
    draw.line([(465, 440), (540, 495), (520, 555)], fill=(120, 90, 22, 255), width=8)
    draw.line([(595, 415), (645, 475), (610, 540)], fill=(120, 90, 22, 255), width=7)

    img = img.filter(ImageFilter.SMOOTH_MORE)
    img.save(os.path.join(TEX_DIR, "lambo_crest.png"))


def gen_caliper_logo():
    """Crisp black LAMBORGHINI text on transparent background for yellow calipers."""
    W, H = 1024, 256
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = get_font(96, bold=True)
    text = "L A M B O R G H I N I"
    # Fit nicely
    font = get_font(78, bold=True)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((W - tw) / 2, (H - th) / 2 - 8), text, fill=(12, 12, 14, 255), font=font)
    img.save(os.path.join(TEX_DIR, "caliper_logo.png"))


def gen_carbon_fiber():
    """Seamless 512x512 2x2 twill carbon fiber weave (albedo, roughness, bump)."""
    S = 512
    cells = 32  # 32x32 weave tiles
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    u = (x / S) * cells
    v = (y / S) * cells
    iu = np.floor(u).astype(np.int32)
    iv = np.floor(v).astype(np.int32)
    fu = u - iu
    fv = v - iv

    # 2x2 twill pattern: ((iu + iv) % 4) < 2 -> warp on top, else weft on top
    warp = ((iu + iv) % 4) < 2

    # Rounded fiber strand cross-section profile
    prof_u = np.sin(np.clip(fu, 0, 1) * math.pi)
    prof_v = np.sin(np.clip(fv, 0, 1) * math.pi)
    # Fine filament micro-striations along strand
    fil_u = 0.5 + 0.5 * np.sin(fu * math.pi * 10.0)
    fil_v = 0.5 + 0.5 * np.sin(fv * math.pi * 10.0)

    height = np.where(warp, 0.35 + 0.65 * (prof_u**0.55) * (0.85 + 0.15 * prof_v),
                            0.35 + 0.65 * (prof_v**0.55) * (0.85 + 0.15 * prof_u))
    # Subtle sheen contrast between perpendicular tows
    albedo_val = np.where(warp, 0.042 + 0.032 * prof_u * (0.9 + 0.1 * fil_u),
                                0.018 + 0.018 * prof_v * (0.9 + 0.1 * fil_v))
    rough_val = np.where(warp, 0.18 + 0.12 * (1.0 - prof_u),
                               0.26 + 0.14 * (1.0 - prof_v))

    alb = np.stack([albedo_val * 255, albedo_val * 255, albedo_val * 265], axis=-1).clip(0, 255).astype(np.uint8)
    rgh = (rough_val * 255).clip(0, 255).astype(np.uint8)
    bmp = (height * 255).clip(0, 255).astype(np.uint8)

    Image.fromarray(alb, "RGB").save(os.path.join(TEX_DIR, "carbon_albedo.png"))
    Image.fromarray(rgh, "L").save(os.path.join(TEX_DIR, "carbon_roughness.png"))
    Image.fromarray(bmp, "L").save(os.path.join(TEX_DIR, "carbon_bump.png"))


def gen_qcitura_leather():
    """Seamless 1024x1024 Lamborghini Q-Citura hexagonal quilted leather bump + yellow stitching mask."""
    S = 1024
    bmp = Image.new("L", (S, S), 195)
    stitch = Image.new("L", (S, S), 0)
    db = ImageDraw.Draw(bmp)
    ds = ImageDraw.Draw(stitch)

    # Seamless hexagonal tiling
    rx = 128.0  # hex radius horizontal
    dx = rx * 1.5
    dy = rx * math.sqrt(3)
    # Adjust exact periodic grid to tile cleanly at 1024
    cols = 6
    rows = 4
    dx = S / cols
    dy = S / rows

    def hex_pts(cx, cy, r_x, r_y):
        pts = []
        for k in range(6):
            ang = math.radians(60 * k)
            pts.append((cx + r_x * math.cos(ang), cy + r_y * math.sin(ang)))
        return pts

    rx_d = dx * 0.64
    ry_d = dy * 0.56

    for r in range(-1, rows + 2):
        for c in range(-1, cols + 2):
            cx = c * dx
            cy = r * dy + (0.5 * dy if (c % 2 == 1) else 0.0)
            pts = hex_pts(cx, cy, rx_d, ry_d)
            # Dark crease groove along hex seam
            db.polygon(pts, outline=30, width=10)
            # Dashed yellow stitch lines along each hex edge
            for i in range(6):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % 6]
                dist = math.hypot(x1 - x0, y1 - y0)
                n_dash = max(4, int(dist / 14))
                for d in range(n_dash):
                    t0 = d / n_dash
                    t1 = min(1.0, (d + 0.55) / n_dash)
                    sx0, sy0 = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0
                    sx1, sy1 = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1
                    ds.line([(sx0, sy0), (sx1, sy1)], fill=255, width=3)

    # Soft pillowy puffiness on the leather cells
    bmp = bmp.filter(ImageFilter.GaussianBlur(radius=9))
    # Subtle leather grain noise
    arr = np.array(bmp, dtype=np.float32)
    rng = np.random.default_rng(42)
    grain = rng.normal(0, 6.0, arr.shape)
    arr = np.clip(arr + grain, 0, 255).astype(np.uint8)
    Image.fromarray(arr, "L").save(os.path.join(TEX_DIR, "qcitura_bump.png"))
    stitch.filter(ImageFilter.GaussianBlur(radius=0.5)).save(os.path.join(TEX_DIR, "qcitura_stitch.png"))


def gen_tire_sidewall(filename, size_text):
    """Generate 2048x2048 radial tire sidewall bump map with PIRELLI P ZERO lettering & ribs."""
    S = 2048
    img = Image.new("L", (S, S), 120)
    draw = ImageDraw.Draw(img)
    cx, cy = S // 2, S // 2

    # Concentric sidewall rings & rim protector ridge
    for r, col, w in [
        (990, 155, 16),
        (945, 95, 8),
        (920, 138, 6),
        (785, 102, 6),
        (760, 148, 12),
    ]:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=w)

    # Radial fine serrated micro-ribs on outer shoulder ring
    for deg in range(0, 360, 2):
        rad = math.radians(deg)
        x0, y0 = cx + 926 * math.cos(rad), cy + 926 * math.sin(rad)
        x1, y1 = cx + 972 * math.cos(rad), cy + 972 * math.sin(rad)
        draw.line([(x0, y0), (x1, y1)], fill=145, width=3)

    # Curved text helper along circle radius
    def draw_arc_text(text, radius, start_deg, char_step_deg, font_size, fill=225):
        fnt = get_font(font_size, bold=True)
        for idx, ch in enumerate(text):
            ang_deg = start_deg + idx * char_step_deg
            rad = math.radians(ang_deg)
            tx = cx + radius * math.cos(rad)
            ty = cy + radius * math.sin(rad)
            ch_img = Image.new("L", (140, 140), 0)
            cd = ImageDraw.Draw(ch_img)
            cd.text((35, 25), ch, fill=fill, font=fnt)
            rot = ch_img.rotate(-(ang_deg + 90), resample=Image.BICUBIC, expand=False)
            # Composite bright letters onto bump map
            box = (int(tx - 70), int(ty - 70))
            patch = img.crop((box[0], box[1], box[0] + 140, box[1] + 140))
            pa = np.maximum(np.array(patch), np.array(rot))
            img.paste(Image.fromarray(pa, "L"), box)

    draw_arc_text("PIRELLI", 855, -110, 5.2, 68, fill=235)
    draw_arc_text("P ZERO", 855, 70, 5.5, 68, fill=235)
    draw_arc_text(size_text, 855, -20, 3.0, 44, fill=215)
    draw_arc_text("RADIAL TUBELESS  L  EXTRA LOAD", 855, 145, 2.3, 34, fill=195)

    img = img.filter(ImageFilter.GaussianBlur(radius=1.2))
    img.save(os.path.join(TEX_DIR, filename))


def gen_rotor_ceramic():
    """Generate 1024x1024 carbon-ceramic brake disc surface albedo/roughness with cross-drilled holes."""
    S = 1024
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    cx, cy = S / 2.0, S / 2.0
    dx, dy = x - cx, y - cy
    r = np.sqrt(dx * dx + dy * dy) / (S / 2.0)
    theta = np.arctan2(dy, dx)

    # Carbon-ceramic marbled crystalline fiber texture + concentric brake wear grooves
    grooves = 0.5 + 0.5 * np.sin(r * 420.0)
    rng = np.random.default_rng(7)
    speckle = rng.uniform(0.0, 1.0, (S // 4, S // 4))
    speckle_img = Image.fromarray((speckle * 255).astype(np.uint8), "L").resize((S, S), Image.BICUBIC)
    speck = np.array(speckle_img, dtype=np.float32) / 255.0

    # Carbon ceramic has signature dark gunmetal/charcoal glossy crystalline sheen
    base = 0.24 + 0.08 * grooves + 0.14 * speck
    # Inner aluminum hat dark band
    base = np.where(r < 0.54, 0.07, base)

    # Cross-drilled hole arcs (5 holes per swept curved row, 20 rows around rotor!)
    holes = np.zeros((S, S), dtype=np.float32)
    n_rows = 20
    for row in range(n_rows):
        base_ang = (2.0 * math.pi * row) / n_rows
        for h in range(5):
            hr = 0.61 + h * 0.082
            ha = base_ang + h * 0.068
            hx = cx + hr * (S / 2.0) * math.cos(ha)
            hy = cy + hr * (S / 2.0) * math.sin(ha)
            dist2 = (x - hx) ** 2 + (y - hy) ** 2
            holes = np.maximum(holes, (dist2 < 7.5**2).astype(np.float32))

    # Darken holes deeply
    alb = base * (1.0 - 0.92 * holes)
    rgb = np.stack([alb * 245, alb * 242, alb * 238], axis=-1).clip(0, 255).astype(np.uint8)
    bmp = ((0.65 + 0.12 * grooves + 0.15 * speck) * (1.0 - 0.95 * holes) * 255).clip(0, 255).astype(np.uint8)

    Image.fromarray(rgb, "RGB").save(os.path.join(TEX_DIR, "rotor_ceramic_albedo.png"))
    Image.fromarray(bmp, "L").save(os.path.join(TEX_DIR, "rotor_ceramic_bump.png"))


def gen_cluster_ui():
    """12.3-inch Lamborghini Urus CORSA Digital Instrument Cluster (1920x720)."""
    W, H = 1920, 720
    img = Image.new("RGB", (W, H), (6, 7, 10))
    draw = ImageDraw.Draw(img)

    # Subtle carbon/hex tech grid background
    for gx in range(0, W, 48):
        draw.line([(gx, 0), (gx, H)], fill=(14, 16, 20), width=1)
    for gy in range(0, H, 48):
        draw.line([(0, gy), (W, gy)], fill=(14, 16, 20), width=1)

    # Signature Lamborghini central hexagonal tachometer frame
    cx, cy = W // 2, H // 2 + 15
    hex_r = 285
    pts = [(cx + hex_r * math.cos(math.radians(60 * i + 30)),
            cy + hex_r * 0.88 * math.sin(math.radians(60 * i + 30))) for i in range(6)]
    draw.polygon(pts, fill=(10, 12, 16), outline=(235, 195, 25), width=6)

    # Glowing RPM arc segments around center
    for i in range(42):
        ang = math.radians(215 - i * 6.0)
        r0, r1 = 200, 238
        x0, y0 = cx + r0 * math.cos(ang), cy - r0 * math.sin(ang)
        x1, y1 = cx + r1 * math.cos(ang), cy - r1 * math.sin(ang)
        if i < 24:
            col = (245, 205, 30) if i < 18 else (245, 130, 20)
        elif i < 31:
            col = (235, 35, 25)
        else:
            col = (40, 44, 52)
        draw.line([(x0, y0), (x1, y1)], fill=col, width=10)

    # Speed & Gear readout
    f_big = get_font(128, bold=True)
    f_med = get_font(44, bold=True)
    f_sm = get_font(28, bold=True)
    draw.text((cx - 88, cy - 82), "142", fill=(250, 250, 255), font=f_big)
    draw.text((cx - 42, cy + 52), "km/h", fill=(160, 168, 180), font=f_sm)
    draw.text((cx - 22, cy - 155), "M3", fill=(245, 195, 25), font=f_med)

    # CORSA badge banner top center
    draw.polygon([(cx - 120, 26), (cx + 120, 26), (cx + 100, 74), (cx - 100, 74)], fill=(235, 190, 20))
    draw.text((cx - 64, 34), "CORSA", fill=(10, 10, 12), font=get_font(34, bold=True))

    # Left wing: Oil / Boost / Torque telemetry bars
    draw.polygon([(60, 160), (540, 160), (580, 220), (540, 560), (60, 560)], outline=(65, 72, 85), width=3)
    draw.text((100, 195), "TURBO BOOST", fill=(235, 195, 30), font=f_sm)
    draw.rectangle([100, 240, 480, 268], fill=(30, 34, 42))
    draw.rectangle([100, 240, 385, 268], fill=(245, 195, 25))
    draw.text((100, 305), "OIL TEMP  94°C", fill=(215, 220, 230), font=f_sm)
    draw.text((100, 360), "TORQUE  720 Nm", fill=(215, 220, 230), font=f_sm)
    draw.text((100, 420), "AWD SPLIT  40/60", fill=(155, 205, 245), font=f_sm)
    draw.text((100, 485), "TIRE PSI  38 | 38 | 41 | 41", fill=(130, 210, 145), font=get_font(24, bold=True))

    # Right wing: Navigation map / G-force meter
    draw.polygon([(1380, 160), (1860, 160), (1860, 560), (1380, 560), (1340, 220)], outline=(65, 72, 85), width=3)
    draw.text((1420, 195), "G-METER", fill=(235, 195, 30), font=f_sm)
    gcx, gcy = 1620, 385
    for gr in [110, 75, 40]:
        draw.ellipse([gcx - gr, gcy - gr, gcx + gr, gcy + gr], outline=(55, 62, 74), width=2)
    draw.line([(gcx - 120, gcy), (gcx + 120, gcy)], fill=(55, 62, 74), width=2)
    draw.line([(gcx, gcy - 120), (gcx, gcy + 120)], fill=(55, 62, 74), width=2)
    draw.ellipse([gcx - 12, gcy - 12, gcx + 12, gcy + 12], fill=(245, 195, 25))

    img.save(os.path.join(TEX_DIR, "cluster_ui.png"))


def gen_infotainment_screens():
    """Generate Upper 10.1" LIS screen and Lower 8.6" Climate screen."""
    # Upper screen (1280x720)
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), (10, 11, 14))
    d = ImageDraw.Draw(img)
    # Dark map grid on left
    d.rectangle([28, 86, 760, 680], fill=(16, 20, 26), outline=(55, 62, 72), width=3)
    for i in range(10):
        d.line([(28 + i * 80, 86), (120 + i * 70, 680)], fill=(28, 36, 46), width=3)
        d.line([(28, 120 + i * 58), (760, 90 + i * 62)], fill=(28, 36, 46), width=2)
    # Glowing yellow nav route
    d.line([(210, 660), (260, 480), (420, 380), (490, 210), (640, 140)], fill=(245, 198, 28), width=10)
    d.polygon([(390, 395), (445, 360), (425, 420)], fill=(255, 255, 255))

    # Top status bar
    d.rectangle([0, 0, W, 64], fill=(18, 20, 25))
    d.text((34, 16), "LAMBORGHINI INFOTAINMENT SYSTEM", fill=(235, 195, 30), font=get_font(28, bold=True))
    d.text((1110, 16), "09:15", fill=(235, 240, 245), font=get_font(30, bold=True))

    # Right hexagonal tile cards
    tiles = [
        ("VEHICLE", "CORSA  |  LOW", (245, 195, 25)),
        ("MEDIA", "BANG & OLUFSEN 3D", (90, 180, 245)),
        ("TELEMETRY", "666 CV  |  V8 BITURBO", (245, 120, 40)),
    ]
    for idx, (title, sub, col) in enumerate(tiles):
        y0 = 96 + idx * 196
        d.rectangle([792, y0, 1246, y0 + 172], fill=(20, 23, 29), outline=col, width=3)
        d.text((826, y0 + 28), title, fill=col, font=get_font(34, bold=True))
        d.text((826, y0 + 92), sub, fill=(225, 230, 238), font=get_font(26, bold=True))

    img.save(os.path.join(TEX_DIR, "infotainment_upper.png"))

    # Lower climate screen (1024x512)
    W2, H2 = 1024, 512
    img2 = Image.new("RGB", (W2, H2), (9, 10, 13))
    d2 = ImageDraw.Draw(img2)
    d2.rectangle([20, 20, W2 - 20, H2 - 20], outline=(55, 60, 68), width=3)
    d2.text((70, 145), "21.0°", fill=(250, 250, 255), font=get_font(104, bold=True))
    d2.text((685, 145), "21.5°", fill=(250, 250, 255), font=get_font(104, bold=True))
    d2.text((405, 65), "AUTO  CLIMATE", fill=(235, 195, 28), font=get_font(30, bold=True))
    # Fan speed bars
    for i in range(7):
        col = (245, 195, 25) if i < 4 else (45, 50, 58)
        d2.rectangle([380 + i * 38, 220, 408 + i * 38, 280], fill=col)
    # Bottom touch icons
    for idx, lbl in enumerate(["SEAT L", "SYNC", "A/C MAX", "DRIVE", "SEAT R"]):
        bx = 60 + idx * 186
        d2.rectangle([bx, 375, bx + 160, 452], fill=(22, 25, 31), outline=(95, 102, 114), width=2)
        d2.text((bx + 22, 398), lbl, fill=(225, 230, 238), font=get_font(24, bold=True))
    img2.save(os.path.join(TEX_DIR, "infotainment_lower.png"))


def gen_license_plate():
    """Sleek dark commercial studio URUS show plate (1024x256)."""
    W, H = 1024, 256
    img = Image.new("RGB", (W, H), (14, 15, 18))
    d = ImageDraw.Draw(img)
    # Subtle gold/silver pinstripe border
    d.rectangle([10, 10, W - 10, H - 10], outline=(195, 165, 65), width=5)
    # Left Italian tricolor accent strip
    d.rectangle([28, 30, 44, H - 30], fill=(0, 146, 70))
    d.rectangle([44, 30, 60, H - 30], fill=(242, 242, 242))
    d.rectangle([60, 30, 76, H - 30], fill=(206, 43, 55))
    # Bold spaced URUS lettering
    f = get_font(128, bold=True)
    text = "U R U S"
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text(((W - tw) / 2 + 25, (H - th) / 2 - 14), text, fill=(238, 240, 244), font=f)
    img.save(os.path.join(TEX_DIR, "license_plate.png"))


def gen_side_vent_badge():
    """Front fender vent Italian tricolor + URUS plaque (512x128)."""
    W, H = 512, 128
    img = Image.new("RGB", (W, H), (18, 19, 22))
    d = ImageDraw.Draw(img)
    # Tricolor flag on left
    d.rectangle([18, 24, 52, 104], fill=(0, 146, 70))
    d.rectangle([52, 24, 86, 104], fill=(245, 245, 245))
    d.rectangle([86, 24, 120, 104], fill=(206, 43, 55))
    d.text((152, 30), "U R U S", fill=(228, 232, 238), font=get_font(62, bold=True))
    img.save(os.path.join(TEX_DIR, "side_vent_badge.png"))


if __name__ == "__main__":
    print("Generating Lamborghini Urus high-res textures...")
    gen_lambo_crest()
    gen_caliper_logo()
    gen_carbon_fiber()
    gen_qcitura_leather()
    gen_tire_sidewall("tire_sidewall_front.png", "285/35 ZR23 (107Y)")
    gen_tire_sidewall("tire_sidewall_rear.png", "325/30 ZR23 (109Y)")
    gen_rotor_ceramic()
    gen_cluster_ui()
    gen_infotainment_screens()
    gen_license_plate()
    gen_side_vent_badge()
    print("All textures generated in", TEX_DIR)
