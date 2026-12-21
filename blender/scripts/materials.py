"""
Physically-Based Automotive Materials Library (Blender 4.2 Cycles + AgX) - Pass 2 Commercial Studio Calibration
Tuned for dark cinematic automotive photography studio:
  - Deep vivid metallic pearl Giallo Auge yellow-gold (zero pale washout!)
  - Jet-black matte Pirelli tire rubber with subtle wear & raised sidewall lettering
  - Rich glossy 2x2 twill carbon fiber, piano gloss black trim, dark satin honeycomb
  - Realistic dark tinted automotive privacy glass (sleek exterior reflections + clear interior visibility)
  - Supple deep Nero Ade black calfskin leather, Giallo Taurus yellow bolsters, Q-Citura hex stitching
  - Bright blazing automotive LED DRLs & crimson Y-taillights
"""

import os
import bpy
from config import TEX_DIR


def _set_input(node, name, val):
    if name in node.inputs:
        node.inputs[name].default_value = val


def _load_image(filename, colorspace='sRGB'):
    path = os.path.join(TEX_DIR, filename)
    if not os.path.exists(path):
        return None
    img = bpy.data.images.load(path, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    try:
        img.pack()
    except Exception:
        pass
    return img


def _new_mat(name):
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
        mat.node_tree.nodes.clear()
    else:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        mat.node_tree.nodes.clear()
    nt = mat.node_tree
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (600, 0)
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (220, 0)
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat, nt, bsdf, out


def create_all_materials():
    mats = {}

    # ------------------------------------------------------------------
    # 1. GIALLO AUGE - Deep Multi-Layer Metallic Pearl Lamborghini Paint
    # ------------------------------------------------------------------
    mat, nt, bsdf, out = _new_mat("Paint_Giallo_Auge")
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.42
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.94, 0.56, 0.003, 1.0)    # Iconic vivid Lamborghini Giallo Auge yellow
    e1 = ramp.color_ramp.elements.new(0.48)
    e1.color = (1.00, 0.68, 0.008, 1.0)                             # Bright electric golden-yellow pearl mid-tone
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.48, 0.20, 0.0005, 1.0)   # Rich deep amber-gold grazing flop!
    nt.links.new(lw.outputs['Facing'], ramp.inputs['Fac'])

    # Fine metallic flake modulation
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 4800.0
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])

    mix_flake = nt.nodes.new('ShaderNodeMix')
    mix_flake.data_type = 'RGBA'
    mix_flake.inputs['Factor'].default_value = 0.07
    nt.links.new(ramp.outputs['Color'], mix_flake.inputs[6])
    nt.links.new(vor.outputs['Distance'], mix_flake.inputs[7])
    nt.links.new(mix_flake.outputs[2], bsdf.inputs['Base Color'])

    # Micro orange-peel on Clearcoat Normal
    noise_op = nt.nodes.new('ShaderNodeTexNoise')
    noise_op.inputs['Scale'].default_value = 280.0
    noise_op.inputs['Detail'].default_value = 3.0
    noise_op.inputs['Roughness'].default_value = 0.45
    nt.links.new(tc.outputs['Object'], noise_op.inputs['Vector'])
    bump_op = nt.nodes.new('ShaderNodeBump')
    bump_op.inputs['Strength'].default_value = 0.012
    bump_op.inputs['Distance'].default_value = 0.0004
    nt.links.new(noise_op.outputs['Fac'], bump_op.inputs['Height'])
    if 'Coat Normal' in bsdf.inputs:
        nt.links.new(bump_op.outputs['Normal'], bsdf.inputs['Coat Normal'])

    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.0
    mr.inputs['From Max'].default_value = 1.0
    mr.inputs['To Min'].default_value = 0.11
    mr.inputs['To Max'].default_value = 0.20
    nt.links.new(vor.outputs['Distance'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])

    _set_input(bsdf, 'Metallic', 0.56)
    _set_input(bsdf, 'Specular IOR Level', 0.65)
    _set_input(bsdf, 'Coat Weight', 1.0)
    _set_input(bsdf, 'Coat Roughness', 0.022)
    _set_input(bsdf, 'Coat IOR', 1.58)
    mats['paint'] = mat

    # ------------------------------------------------------------------
    # 2. 2x2 TWILL GLOSS CARBON FIBER
    # ------------------------------------------------------------------
    mat, nt, bsdf, out = _new_mat("Carbon_Fiber_Gloss")
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (13.0, 13.0, 13.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])

    img_ca = _load_image("carbon_albedo.png", 'sRGB')
    img_cr = _load_image("carbon_roughness.png", 'Non-Color')
    img_cb = _load_image("carbon_bump.png", 'Non-Color')
    if img_ca and img_cr and img_cb:
        ta = nt.nodes.new('ShaderNodeTexImage'); ta.image = img_ca; ta.projection = 'BOX'; ta.projection_blend = 0.15
        tr = nt.nodes.new('ShaderNodeTexImage'); tr.image = img_cr; tr.projection = 'BOX'; tr.projection_blend = 0.15
        tb = nt.nodes.new('ShaderNodeTexImage'); tb.image = img_cb; tb.projection = 'BOX'; tb.projection_blend = 0.15
        for tnode in (ta, tr, tb):
            nt.links.new(mp.outputs['Vector'], tnode.inputs['Vector'])
        nt.links.new(ta.outputs['Color'], bsdf.inputs['Base Color'])
        nt.links.new(tr.outputs['Color'], bsdf.inputs['Roughness'])
        bmp = nt.nodes.new('ShaderNodeBump')
        bmp.inputs['Strength'].default_value = 0.12
        bmp.inputs['Distance'].default_value = 0.001
        nt.links.new(tb.outputs['Color'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    else:
        _set_input(bsdf, 'Base Color', (0.016, 0.017, 0.019, 1.0))
        _set_input(bsdf, 'Roughness', 0.22)
    _set_input(bsdf, 'Metallic', 0.18)
    _set_input(bsdf, 'Coat Weight', 1.0)
    _set_input(bsdf, 'Coat Roughness', 0.030)
    mats['carbon'] = mat

    # ------------------------------------------------------------------
    # 3. GLOSS BLACK, SATIN BLACK HONEYCOMB & RUBBER SEALS
    # ------------------------------------------------------------------
    mat, nt, bsdf, out = _new_mat("Trim_Gloss_Black")
    _set_input(bsdf, 'Base Color', (0.006, 0.007, 0.008, 1.0))
    _set_input(bsdf, 'Metallic', 0.08)
    _set_input(bsdf, 'Roughness', 0.055)
    _set_input(bsdf, 'Coat Weight', 1.0)
    _set_input(bsdf, 'Coat Roughness', 0.020)
    mats['gloss_black'] = mat

    mat, nt, bsdf, out = _new_mat("Trim_Satin_Black")
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 480.0; n.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.035; b.inputs['Distance'].default_value = 0.001
    nt.links.new(n.outputs['Fac'], b.inputs['Height'])
    nt.links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
    _set_input(bsdf, 'Base Color', (0.011, 0.012, 0.014, 1.0))
    _set_input(bsdf, 'Roughness', 0.34)
    _set_input(bsdf, 'Specular IOR Level', 0.38)
    mats['satin_black'] = mat

    mat, nt, bsdf, out = _new_mat("Trim_Matte_Underbody")
    _set_input(bsdf, 'Base Color', (0.006, 0.006, 0.007, 1.0))
    _set_input(bsdf, 'Roughness', 0.80)
    _set_input(bsdf, 'Specular IOR Level', 0.15)
    mats['underbody'] = mat

    mat, nt, bsdf, out = _new_mat("Rubber_Seal")
    _set_input(bsdf, 'Base Color', (0.009, 0.010, 0.011, 1.0))
    _set_input(bsdf, 'Roughness', 0.54)
    _set_input(bsdf, 'Specular IOR Level', 0.25)
    mats['rubber_seal'] = mat

    # ------------------------------------------------------------------
    # 4. METALS
    # ------------------------------------------------------------------
    mat, nt, bsdf, out = _new_mat("Metal_Brushed_Aluminum")
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (40.0, 260.0, 40.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 8.0; n.inputs['Detail'].default_value = 8.0
    nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.03; b.inputs['Distance'].default_value = 0.0005
    nt.links.new(n.outputs['Fac'], b.inputs['Height'])
    nt.links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
    _set_input(bsdf, 'Base Color', (0.72, 0.74, 0.78, 1.0))
    _set_input(bsdf, 'Metallic', 0.96)
    _set_input(bsdf, 'Roughness', 0.22)
    mats['brushed_alu'] = mat

    mat, nt, bsdf, out = _new_mat("Wheel_Alloy_Machined")
    _set_input(bsdf, 'Base Color', (0.82, 0.84, 0.88, 1.0))
    _set_input(bsdf, 'Metallic', 0.98)
    _set_input(bsdf, 'Roughness', 0.13)
    _set_input(bsdf, 'Coat Weight', 0.6)
    _set_input(bsdf, 'Coat Roughness', 0.03)
    mats['wheel_machined'] = mat

    mat, nt, bsdf, out = _new_mat("Wheel_Alloy_GlossBlack")
    _set_input(bsdf, 'Base Color', (0.010, 0.011, 0.014, 1.0))
    _set_input(bsdf, 'Metallic', 0.55)
    _set_input(bsdf, 'Roughness', 0.10)
    _set_input(bsdf, 'Coat Weight', 1.0)
    _set_input(bsdf, 'Coat Roughness', 0.025)
    mats['wheel_black'] = mat

    mat, nt, bsdf, out = _new_mat("Metal_Chrome")
    _set_input(bsdf, 'Base Color', (0.94, 0.95, 0.97, 1.0))
    _set_input(bsdf, 'Metallic', 1.0)
    _set_input(bsdf, 'Roughness', 0.04)
    mats['chrome'] = mat

    mat, nt, bsdf, out = _new_mat("Metal_Gold_Badge")
    _set_input(bsdf, 'Base Color', (0.86, 0.65, 0.18, 1.0))
    _set_input(bsdf, 'Metallic', 0.98)
    _set_input(bsdf, 'Roughness', 0.14)
    mats['gold'] = mat

    mat, nt, bsdf, out = _new_mat("Metal_Exhaust_Outer")
    _set_input(bsdf, 'Base Color', (0.64, 0.65, 0.68, 1.0))
    _set_input(bsdf, 'Metallic', 0.96)
    _set_input(bsdf, 'Roughness', 0.16)
    mats['exhaust_outer'] = mat

    mat, nt, bsdf, out = _new_mat("Metal_Exhaust_Inner")
    _set_input(bsdf, 'Base Color', (0.015, 0.013, 0.012, 1.0))
    _set_input(bsdf, 'Metallic', 0.45)
    _set_input(bsdf, 'Roughness', 0.70)
    mats['exhaust_inner'] = mat

    # ------------------------------------------------------------------
    # 5. AUTOMOTIVE TINTED GLASS & OPTICAL LENSES
    # ------------------------------------------------------------------
    def _make_auto_glass(name, tint=(0.03, 0.04, 0.05), alpha=0.55, rough=0.012, ior=1.50):
        mat, nt, bsdf, out = _new_mat(name)
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (760, 0)
        transp = nt.nodes.new('ShaderNodeBsdfTransparent'); transp.location = (100, 140)
        transp.inputs['Color'].default_value = (1.0 - alpha * (1.0 - tint[0]),
                                                1.0 - alpha * (1.0 - tint[1]),
                                                1.0 - alpha * (1.0 - tint[2]), 1.0)
        gloss = nt.nodes.new('ShaderNodeBsdfGlossy'); gloss.location = (100, -60)
        gloss.inputs['Color'].default_value = (0.92, 0.96, 1.0, 1.0)
        gloss.inputs['Roughness'].default_value = rough
        fres = nt.nodes.new('ShaderNodeFresnel'); fres.location = (-120, 200)
        fres.inputs['IOR'].default_value = ior
        mix = nt.nodes.new('ShaderNodeMixShader'); mix.location = (360, 40)
        nt.links.new(fres.outputs['Fac'], mix.inputs['Fac'])
        nt.links.new(transp.outputs['BSDF'], mix.inputs[1])
        nt.links.new(gloss.outputs['BSDF'], mix.inputs[2])

        # Backfacing (looking out from inside cabin) stays cleanly dark transparent without bright overhead glare!
        geom = nt.nodes.new('ShaderNodeNewGeometry'); geom.location = (100, 320)
        mix_bf = nt.nodes.new('ShaderNodeMixShader'); mix_bf.location = (560, 40)
        nt.links.new(geom.outputs['Backfacing'], mix_bf.inputs['Fac'])
        nt.links.new(mix.outputs['Shader'], mix_bf.inputs[1])
        nt.links.new(transp.outputs['BSDF'], mix_bf.inputs[2])
        nt.links.new(mix_bf.outputs['Shader'], out.inputs['Surface'])
        return mat

    mats['glass_windshield'] = _make_auto_glass("Glass_Windshield", tint=(0.03, 0.05, 0.06), alpha=0.46, rough=0.010, ior=1.48)
    mats['glass_side'] = _make_auto_glass("Glass_Side_Tinted", tint=(0.02, 0.03, 0.04), alpha=0.68, rough=0.010, ior=1.50)
    mats['glass_rear'] = _make_auto_glass("Glass_Rear_Privacy", tint=(0.02, 0.025, 0.035), alpha=0.78, rough=0.012, ior=1.50)
    mats['glass_roof'] = _make_auto_glass("Glass_Panoramic_Roof", tint=(0.015, 0.02, 0.025), alpha=0.90, rough=0.012, ior=1.52)
    mats['glass_headlight'] = _make_auto_glass("Glass_Headlight_Lens", tint=(0.94, 0.97, 1.0), alpha=0.10, rough=0.008, ior=1.49)
    mats['glass_taillight'] = _make_auto_glass("Glass_Taillight_Smoked", tint=(0.55, 0.02, 0.02), alpha=0.22, rough=0.012, ior=1.49)

    mat, nt, bsdf, out = _new_mat("Mirror_Glass")
    _set_input(bsdf, 'Base Color', (0.90, 0.93, 0.95, 1.0))
    _set_input(bsdf, 'Metallic', 1.0)
    _set_input(bsdf, 'Roughness', 0.01)
    mats['mirror_glass'] = mat

    # ------------------------------------------------------------------
    # 6. AUTOMOTIVE LED LIGHTING
    # ------------------------------------------------------------------
    def _make_emissive(name, color, strength, base=(0.9, 0.9, 0.9, 1.0)):
        mat, nt, bsdf, out = _new_mat(name)
        _set_input(bsdf, 'Base Color', base)
        _set_input(bsdf, 'Roughness', 0.08)
        _set_input(bsdf, 'Emission Color', (*color, 1.0))
        _set_input(bsdf, 'Emission Strength', strength)
        return mat

    mats['led_drl'] = _make_emissive("LED_Headlight_DRL_Y", (0.90, 0.96, 1.0), 26.0)
    mats['led_projector'] = _make_emissive("LED_Headlight_Projector", (0.82, 0.92, 1.0), 16.0)
    mats['led_tail'] = _make_emissive("LED_Taillight_Red_Y", (1.0, 0.022, 0.006), 24.0, base=(0.5, 0.01, 0.01, 1.0))
    mats['led_amber'] = _make_emissive("LED_Mirror_Indicator", (1.0, 0.42, 0.02), 10.0)
    mats['led_ambient'] = _make_emissive("LED_Interior_Ambient", (1.0, 0.62, 0.05), 6.5)
    mats['led_start_glow'] = _make_emissive("LED_Start_Button", (1.0, 0.08, 0.04), 8.0)

    # ------------------------------------------------------------------
    # 7. JET-BLACK PIRELLI TIRES & CARBON-CERAMIC BRAKES
    # ------------------------------------------------------------------
    def _make_tire(name, sidewall_tex):
        mat, nt, bsdf, out = _new_mat(name)
        tc = nt.nodes.new('ShaderNodeTexCoord')
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = 340.0
        n.inputs['Detail'].default_value = 8.0
        nt.links.new(tc.outputs['Object'], n.inputs['Vector'])

        mr_r = nt.nodes.new('ShaderNodeMapRange')
        mr_r.inputs['To Min'].default_value = 0.48
        mr_r.inputs['To Max'].default_value = 0.66
        nt.links.new(n.outputs['Fac'], mr_r.inputs['Value'])
        nt.links.new(mr_r.outputs['Result'], bsdf.inputs['Roughness'])

        img_sw = _load_image(sidewall_tex, 'Non-Color')
        if img_sw:
            tex = nt.nodes.new('ShaderNodeTexImage')
            tex.image = img_sw
            nt.links.new(tc.outputs['UV'], tex.inputs['Vector'])
            bmp = nt.nodes.new('ShaderNodeBump')
            bmp.inputs['Strength'].default_value = 0.42
            bmp.inputs['Distance'].default_value = 0.0028
            nt.links.new(tex.outputs['Color'], bmp.inputs['Height'])
            nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])

        _set_input(bsdf, 'Base Color', (0.009, 0.0095, 0.0105, 1.0))
        _set_input(bsdf, 'Specular IOR Level', 0.22)
        return mat

    mats['tire_front'] = _make_tire("Tire_Pirelli_Front", "tire_sidewall_front.png")
    mats['tire_rear'] = _make_tire("Tire_Pirelli_Rear", "tire_sidewall_rear.png")

    mat, nt, bsdf, out = _new_mat("Tire_Tread_Rubber")
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 240.0; n.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.58; mr.inputs['To Max'].default_value = 0.80
    nt.links.new(n.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])
    _set_input(bsdf, 'Base Color', (0.011, 0.0115, 0.0125, 1.0))
    _set_input(bsdf, 'Specular IOR Level', 0.18)
    mats['tire_tread'] = mat

    # Carbon-Ceramic Rotor
    mat, nt, bsdf, out = _new_mat("Brake_CarbonCeramic_Rotor")
    tc = nt.nodes.new('ShaderNodeTexCoord')
    img_ra = _load_image("rotor_ceramic_albedo.png", 'sRGB')
    img_rb = _load_image("rotor_ceramic_bump.png", 'Non-Color')
    if img_ra and img_rb:
        ta = nt.nodes.new('ShaderNodeTexImage'); ta.image = img_ra
        tb = nt.nodes.new('ShaderNodeTexImage'); tb.image = img_rb
        nt.links.new(tc.outputs['UV'], ta.inputs['Vector'])
        nt.links.new(tc.outputs['UV'], tb.inputs['Vector'])
        nt.links.new(ta.outputs['Color'], bsdf.inputs['Base Color'])
        bmp = nt.nodes.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.50; bmp.inputs['Distance'].default_value = 0.004
        nt.links.new(tb.outputs['Color'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    else:
        _set_input(bsdf, 'Base Color', (0.22, 0.22, 0.23, 1.0))
    _set_input(bsdf, 'Metallic', 0.82)
    _set_input(bsdf, 'Roughness', 0.26)
    mats['brake_rotor'] = mat

    # Yellow Lamborghini Brake Caliper (rich Giallo Auge)
    mat, nt, bsdf, out = _new_mat("Brake_Caliper_Yellow")
    _set_input(bsdf, 'Base Color', (0.86, 0.42, 0.003, 1.0))
    _set_input(bsdf, 'Metallic', 0.28)
    _set_input(bsdf, 'Roughness', 0.16)
    _set_input(bsdf, 'Coat Weight', 1.0)
    _set_input(bsdf, 'Coat Roughness', 0.03)
    mats['caliper_yellow'] = mat

    mat, nt, bsdf, out = _new_mat("Brake_Caliper_Logo")
    img_cl = _load_image("caliper_logo.png", 'sRGB')
    if img_cl:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img_cl
        nt.links.new(tc.outputs['UV'], tex.inputs['Vector'])
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
        mix.inputs[6].default_value = (0.86, 0.42, 0.003, 1.0)
        mix.inputs[7].default_value = (0.006, 0.006, 0.008, 1.0)
        nt.links.new(tex.outputs['Alpha'], mix.inputs['Factor'])
        nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    else:
        _set_input(bsdf, 'Base Color', (0.86, 0.42, 0.003, 1.0))
    _set_input(bsdf, 'Metallic', 0.25)
    _set_input(bsdf, 'Roughness', 0.16)
    _set_input(bsdf, 'Coat Weight', 1.0)
    _set_input(bsdf, 'Coat Roughness', 0.03)
    mats['caliper_logo'] = mat

    # ------------------------------------------------------------------
    # 8. BADGES, CREST, LICENSE PLATE, DISPLAYS
    # ------------------------------------------------------------------
    def _make_image_mat(name, filename, metallic=0.25, roughness=0.18, coat=0.9, emission=0.0):
        mat, nt, bsdf, out = _new_mat(name)
        img = _load_image(filename, 'sRGB')
        if img:
            tc = nt.nodes.new('ShaderNodeTexCoord')
            tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
            nt.links.new(tc.outputs['UV'], tex.inputs['Vector'])
            nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
            if emission > 0.0:
                nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
                _set_input(bsdf, 'Emission Strength', emission)
        _set_input(bsdf, 'Metallic', metallic)
        _set_input(bsdf, 'Roughness', roughness)
        _set_input(bsdf, 'Coat Weight', coat)
        _set_input(bsdf, 'Coat Roughness', 0.03)
        return mat

    mats['lambo_crest'] = _make_image_mat("Badge_Lamborghini_Crest", "lambo_crest.png", metallic=0.65, roughness=0.14, coat=1.0)
    mats['license_plate'] = _make_image_mat("Plate_URUS_Show", "license_plate.png", metallic=0.05, roughness=0.58, coat=0.0)
    mats['side_vent_badge'] = _make_image_mat("Badge_Side_Vent_URUS", "side_vent_badge.png", metallic=0.40, roughness=0.20, coat=0.7)
    mats['screen_cluster'] = _make_image_mat("Display_Instrument_Cluster", "cluster_ui.png", metallic=0.0, roughness=0.06, coat=1.0, emission=2.6)
    mats['screen_upper'] = _make_image_mat("Display_Infotainment_Upper", "infotainment_upper.png", metallic=0.0, roughness=0.06, coat=1.0, emission=2.2)
    mats['screen_lower'] = _make_image_mat("Display_Infotainment_Lower", "infotainment_lower.png", metallic=0.0, roughness=0.06, coat=1.0, emission=2.0)

    # ------------------------------------------------------------------
    # 9. LUXURY INTERIOR MATERIALS
    # ------------------------------------------------------------------
    def _make_leather(name, base_col, rough=0.38, scale=420.0):
        mat, nt, bsdf, out = _new_mat(name)
        tc = nt.nodes.new('ShaderNodeTexCoord')
        vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = scale
        nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
        bmp = nt.nodes.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.09; bmp.inputs['Distance'].default_value = 0.0008
        nt.links.new(vor.outputs['Distance'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
        _set_input(bsdf, 'Base Color', (*base_col, 1.0))
        _set_input(bsdf, 'Roughness', rough)
        _set_input(bsdf, 'Specular IOR Level', 0.42)
        return mat

    mats['leather_black'] = _make_leather("Leather_Nero_Ade", (0.011, 0.0115, 0.013), rough=0.36)
    mats['leather_yellow'] = _make_leather("Leather_Giallo_Taurus", (0.80, 0.39, 0.004), rough=0.34)
    mats['alcantara'] = _make_leather("Alcantara_Charcoal", (0.008, 0.0085, 0.010), rough=0.84, scale=950.0)

    mat, nt, bsdf, out = _new_mat("Leather_QCitura_Quilted")
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (4.8, 4.8, 4.8)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    img_qb = _load_image("qcitura_bump.png", 'Non-Color')
    img_qs = _load_image("qcitura_stitch.png", 'Non-Color')
    if img_qb and img_qs:
        tb = nt.nodes.new('ShaderNodeTexImage'); tb.image = img_qb; tb.projection = 'BOX'; tb.projection_blend = 0.1
        ts = nt.nodes.new('ShaderNodeTexImage'); ts.image = img_qs; ts.projection = 'BOX'; ts.projection_blend = 0.1
        nt.links.new(mp.outputs['Vector'], tb.inputs['Vector'])
        nt.links.new(mp.outputs['Vector'], ts.inputs['Vector'])

        mix_c = nt.nodes.new('ShaderNodeMix'); mix_c.data_type = 'RGBA'
        mix_c.inputs[6].default_value = (0.011, 0.0115, 0.013, 1.0)
        mix_c.inputs[7].default_value = (0.94, 0.56, 0.008, 1.0)
        nt.links.new(ts.outputs['Color'], mix_c.inputs['Factor'])
        nt.links.new(mix_c.outputs[2], bsdf.inputs['Base Color'])

        bmp = nt.nodes.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.38; bmp.inputs['Distance'].default_value = 0.004
        nt.links.new(tb.outputs['Color'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    else:
        _set_input(bsdf, 'Base Color', (0.012, 0.012, 0.014, 1.0))
    _set_input(bsdf, 'Roughness', 0.38)
    mats['leather_qcitura'] = mat

    mat, nt, bsdf, out = _new_mat("Interior_Carpet")
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 720.0; n.inputs['Detail'].default_value = 8.0
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.25; b.inputs['Distance'].default_value = 0.002
    nt.links.new(n.outputs['Fac'], b.inputs['Height'])
    nt.links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
    _set_input(bsdf, 'Base Color', (0.008, 0.0085, 0.010, 1.0))
    _set_input(bsdf, 'Roughness', 0.92)
    mats['carpet'] = mat

    mat, nt, bsdf, out = _new_mat("Anodized_Red_StartFlap")
    _set_input(bsdf, 'Base Color', (0.76, 0.018, 0.012, 1.0))
    _set_input(bsdf, 'Metallic', 0.85)
    _set_input(bsdf, 'Roughness', 0.20)
    _set_input(bsdf, 'Coat Weight', 0.7)
    mats['red_anodized'] = mat

    # ------------------------------------------------------------------
    # 10. CINEMATIC DARK STUDIO REFLECTIVE FLOOR & CYCLORAMA
    # ------------------------------------------------------------------
    mat, nt, bsdf, out = _new_mat("Studio_Floor_Dark")
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 3.2; n1.inputs['Detail'].default_value = 6.0; n1.inputs['Roughness'].default_value = 0.55
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.25
    mr.inputs['From Max'].default_value = 0.75
    mr.inputs['To Min'].default_value = 0.065
    mr.inputs['To Max'].default_value = 0.145
    nt.links.new(n1.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])

    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.012; b.inputs['Distance'].default_value = 0.002
    nt.links.new(n1.outputs['Fac'], b.inputs['Height'])
    nt.links.new(b.outputs['Normal'], bsdf.inputs['Normal'])

    _set_input(bsdf, 'Base Color', (0.009, 0.010, 0.013, 1.0))
    _set_input(bsdf, 'Metallic', 0.05)
    _set_input(bsdf, 'Specular IOR Level', 0.65)
    _set_input(bsdf, 'Coat Weight', 0.55)
    _set_input(bsdf, 'Coat Roughness', 0.08)
    mats['studio_floor'] = mat

    mat, nt, bsdf, out = _new_mat("Studio_Cyclorama_Dark")
    _set_input(bsdf, 'Base Color', (0.006, 0.007, 0.009, 1.0))
    _set_input(bsdf, 'Roughness', 0.88)
    _set_input(bsdf, 'Specular IOR Level', 0.08)
    mats['studio_backdrop'] = mat

    return mats
