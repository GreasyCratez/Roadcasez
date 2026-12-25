"""Roadcasez's panel, rendered in Blender 5.x (Cycles).

    python tools/panel_paint.py
    blender -b -P tools/render_plates.py -- --all [--draft]
    blender -b -P tools/render_plates.py -- --page PLAY [--page REEDS ...] [--state rest ...] [--draft]
    python tools/render_plates.py            cuts the renders into tools/chassis/ (plates, film strips, tablets)

Blender writes 2 x pictures to build/plates/<page>_<state>.png; plain Python shrinks and cuts them. A page with tablets
or rockers is rendered at rest and with all of them on; PLAY also with every hammer up, the dampers at four heights, the
crystals lit and the coils lit. chassis/pointer.json says where a knob's top sits relative to its place on the panel.
The normal MPC build never runs Blender; what the cut writes is checked in.

The front of an electric stage grand: black pebbled covering with smooth black panels let into it, one broad aluminium band
right across the case, 88 keys under it; black knobs with spun tops; a small dark glass beside every knob; on PLAY the inside of
the instrument, looked at from above. Positions come from panel_geom.py in screen pixels; the camera is orthographic,
tilted G.TILT degrees, so the skin needs no anchors. All geometry is original. The pictures in the spare columns are
tools/render_pictures.py's, which borrows the helpers here.
"""
import json
import math
import random
import sys
from pathlib import Path

try:
    import bmesh
    import bpy
    from mathutils import Vector
except ImportError:                              # plain Python: only the cutting at the end
    bpy = None

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import panel  # noqa: E402
import panel_geom as G  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "--draft" in ARGS
ZOOM = 1 if DRAFT else 2
PLATES = TOOLS.parent / "build/plates"
OUT = TOOLS / "chassis"
T = math.radians(G.TILT)
ST, CT = math.sin(T), math.cos(T)
Z = G.PANEL_Z
EXPOSURE = 0.80
LIFTS = 5                                        # pictures of the dampers, down to up


def states(page):
    if page == "PLAY":
        return ["rest", "lit", "crystal", "magnet", "keys0", "keys1", "keys2"] + ["lift%d" % k for k in range(1, LIFTS)]
    has = G.tablets(page) or any(panel.params[i][0] in G.ROCKERS for i, *_ in G.cells(page))
    return ["rest", "lit"] if has else ["rest"]


def wx(px):
    return (px - G.W / 2.0) / G.PPU


def wy(py, z):
    return ((G.H / 2.0 - py) / G.PPU - z * ST) / CT


def srgb(c):
    return tuple(((v / 255.0) / 12.92) if v / 255.0 <= 0.04045 else (((v / 255.0) + 0.055) / 1.055) ** 2.4 for v in c)


def setup_scene(w=G.W, h=G.H, zoom=ZOOM, samples=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples or (24 if DRAFT else 144)
    scene.cycles.use_denoising = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA", "HIP", "METAL"):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            if any(dev.type == backend for dev in prefs.devices):
                for dev in prefs.devices:
                    dev.use = dev.type == backend
                scene.cycles.device = "GPU"
                break
        except (TypeError, RuntimeError):
            continue
    scene.render.resolution_x, scene.render.resolution_y = w * zoom, h * zoom
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 40
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.17, 0.18, 0.20, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = EXPOSURE
    return scene


def material(name, color, metal=0.0, rough=0.4, coat=0.0, spec=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if coat:
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Coat Roughness"].default_value = 0.10
    if spec is not None:
        p.inputs["Specular IOR Level"].default_value = spec
    return m


def grain(m, scale, strength):
    nt = m.node_tree
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = 0.01
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    return m


def projected(m, picture, x0, y0, w, h, z, top_only=None, emit=0.0):
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (G.PPU / w, G.PPU * CT / h, 1)
    mp.inputs["Location"].default_value = ((G.W / 2.0 - x0) / w, 1.0 - (G.H / 2.0 - y0) / h + z * ST * G.PPU / h, 0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(OUT / picture))
    tex.extension = "EXTEND"
    tex.interpolation = "Cubic"
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    out = tex.outputs["Color"]
    if top_only is not None:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        top = nt.nodes.new("ShaderNodeMapRange")
        top.inputs["From Min"].default_value, top.inputs["From Max"].default_value = 0.55, 0.90
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (*top_only, 1)
        nt.links.new(geo.outputs["Normal"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], top.inputs["Value"])
        nt.links.new(top.outputs["Result"], mix.inputs["Factor"])
        nt.links.new(out, mix.inputs["B"])
        out = mix.outputs["Result"]
    nt.links.new(out, bsdf.inputs["Base Color"])
    if emit:
        nt.links.new(out, bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def walnut(name="Walnut", tones=((38, 24, 17), (76, 50, 32), (118, 78, 50)), rough=0.72, coat=0.0, spec=0.07, scale=(5.2, 0.30, 5.0), shift=0.0, bands=1.7, wild=5.5):
    """Wood with a grain; the tones say which."""
    m = material(name, (0.10, 0.06, 0.035), 0.0, rough, coat, spec)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    mp.inputs["Location"].default_value = (shift, shift * 0.37, 0)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = bands
    wave.inputs["Distortion"].default_value = wild
    wave.inputs["Detail"].default_value = 4.5
    wave.inputs["Detail Scale"].default_value = 1.4
    fine = nt.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 28.0
    fine.inputs["Detail"].default_value = 6.0
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = 0.35
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.16, (*srgb(tones[0]), 1)
    e[1].position, e[1].color = 0.94, (*srgb(tones[2]), 1)
    mid = ramp.color_ramp.elements.new(0.54)
    mid.color = (*srgb(tones[1]), 1)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.01
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], fine.inputs["Vector"])
    nt.links.new(fine.outputs["Fac"], add.inputs[0])
    nt.links.new(wave.outputs["Fac"], add.inputs[2])
    nt.links.new(add.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def finish(o, name, mat, bevel=0.0, segments=4):
    o.name = name
    o.data.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("Rolled edge", "BEVEL")
        mod.width, mod.segments = bevel, segments
        normal = o.modifiers.new("Machined normals", "WEIGHTED_NORMAL")
        normal.keep_sharp = True
    return o


def box(name, loc, dims, mat, bevel=0.03, segments=4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, name, mat, bevel, segments)


def slab(name, x0, y0, x1, y1, z1, h, mat, bevel=0.03, segments=4):
    ya, yb = wy(y0, z1), wy(y1, z1)
    return box(name, (wx((x0 + x1) / 2.0), (ya + yb) / 2.0, z1 - h / 2.0),
               ((x1 - x0) / G.PPU, ya - yb, h), mat, bevel, segments)


def lathe(scene, name, x, y, z0, profile, mat, flutes=0, depth=0.0, seg=200):
    bm = bmesh.new()
    loops = []
    for zf, rf, kw in profile:
        loop = []
        for i in range(seg):
            a = i * math.tau / seg
            g = (0.5 - 0.5 * math.cos(flutes * a)) ** 1.6 if flutes else 0.0
            r = rf * (1.0 - depth * kw * g)
            loop.append(bm.verts.new((r * math.cos(a), r * math.sin(a), zf)))
        loops.append(loop)
    for la, lb in zip(loops, loops[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((la[i], la[j], lb[j], lb[i]))
    bm.faces.new(loops[-1])
    bm.faces.new(list(reversed(loops[0])))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for f in me.polygons:
        f.use_smooth = len(f.vertices) == 4
    o = bpy.data.objects.new(name, me)
    o.location = (x, y, z0)
    scene.collection.objects.link(o)
    me.materials.append(mat)
    return o


def glow(m, color, strength):
    q = m.node_tree.nodes["Principled BSDF"]
    q.inputs["Emission Color"].default_value = (*srgb(color), 1)
    q.inputs["Emission Strength"].default_value = strength
    return m


def pebbles(m, scale=17.0, strength=0.9, dist=0.035):
    """the case's covering: pebbles about 5 px across, the same size everywhere"""
    nt = m.node_tree
    geo, cell, bump = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeBump")
    cell.feature = "SMOOTH_F1"
    cell.inputs["Scale"].default_value = scale
    bump.invert = True
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = strength, dist
    nt.links.new(geo.outputs["Position"], cell.inputs["Vector"])
    nt.links.new(cell.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    return m


def hammertone(name="Gold hammertone", color=(0.66, 0.42, 0.14), scale=15.0, strength=0.30):
    """hammered lacquer: soft dimples in gold paint"""
    m = material(name, color, 0.80, 0.42, 0.15)
    return pebbles(m, scale, strength, 0.02)


def spun(m):
    """turned on a lathe: the highlight stretches into two fans round the object's own middle"""
    nt = m.node_tree
    q = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTangent")
    t.direction_type, t.axis = "RADIAL", "Z"
    q.inputs["Anisotropic"].default_value = 0.75
    nt.links.new(t.outputs["Tangent"], q.inputs["Tangent"])
    return m


def rod(name, a, b, r, mat, seg=16, r2=None):
    """a round rod between two points of the scene"""
    a, b = Vector(a), Vector(b)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=(b - a).length)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for f in me.polygons:
        f.use_smooth = len(f.vertices) == 4
    o = bpy.data.objects.new(name, me)
    o.location, o.rotation_mode = (a + b) / 2, "QUATERNION"
    o.rotation_quaternion = (b - a).to_track_quat("Z", "Y")
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    return o


def brick(name, loc, dims, mat, bevel=0.0, segments=3, turn=None):
    """a box without bpy.ops: hundreds of them build fast"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * dims[0], v.co.y * dims[1], v.co.z * dims[2]))
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(dims) * .49), segments=segments, profile=.5, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if bevel:
        for f in me.polygons:
            f.use_smooth = True
        if hasattr(me, "set_sharp_from_angle"):
            me.set_sharp_from_angle(angle=math.radians(50))
    o = bpy.data.objects.new(name, me)
    o.location = loc
    if turn:
        o.rotation_euler = turn
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    return o


def plank(name, x0, y0, x1, y1, z1, h, mat, bevel=0.0, segments=3):
    """slab() without bpy.ops"""
    ya, yb = wy(y0, z1), wy(y1, z1)
    return brick(name, (wx((x0 + x1) / 2.0), (ya + yb) / 2.0, z1 - h / 2.0), ((x1 - x0) / G.PPU, ya - yb, h), mat, bevel, segments)


def ribbon(name, upper, lower, z1, h, mat, bevel=0.0):
    """a flat piece between two lines of screen points, its top at z1"""
    ring = list(upper) + list(reversed(lower))
    bm = bmesh.new()
    top = [bm.verts.new((wx(a), wy(b, z1), z1)) for a, b in ring]
    bot = [bm.verts.new((v.co.x, v.co.y, z1 - h)) for v in top]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    for k in range(len(ring)):
        q = (k + 1) % len(ring)
        bm.faces.new((top[k], bot[k], bot[q], top[q]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return finish(o, name, mat, bevel, 3)


def tube(name, pts, r, mat, closed=False, res=4):
    """a round wire through points of the scene"""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", r, res
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (*q, 1)
    sp.use_cyclic_u = closed
    sp.use_smooth = True
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    cu.materials.append(mat)
    return o


def area(name, loc, power, color, size, height, aim=(0, 0, 0.3)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    o = bpy.context.object
    o.name = name
    o.rotation_euler = (Vector(aim) - o.location).to_track_quat("-Z", "Y").to_euler()
    o.data.energy, o.data.color = power, color
    o.data.shape = "RECTANGLE"
    o.data.size, o.data.size_y = size, height
    return o


def on_screen(m, picture):
    """a picture stuck to the screen, not to the surface: lettering lands where it was drawn, however the face is tilted"""
    nt = m.node_tree
    co, tex = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(OUT / picture))
    tex.interpolation = "Cubic"
    nt.links.new(co.outputs["Window"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def build(page):
    """The whole page. Returns {state name: function that puts the scene in that state}."""
    scene = setup_scene()
    rnd = random.Random(7)
    FACE, COVER = srgb(G.FACE), srgb(G.COVER)
    black = material("Knob black", srgb((20, 20, 22)), 0.0, 0.34, 0.15, 0.40)
    top = spun(material("Spun aluminium", (0.44, 0.44, 0.44), 1.0, 0.46))
    chrome = material("Chrome", (0.56, 0.57, 0.59), 1.0, 0.20)
    dull = grain(material("Zinc", (0.25, 0.26, 0.28), 1.0, 0.46), 200.0, 0.03)
    alu = grain(material("Aluminium", (0.60, 0.61, 0.62), 1.0, 0.36), 220.0, 0.03)
    rim = material("Window rim", (0.20, 0.205, 0.215), 1.0, 0.36)
    slot = material("Slot", (0.002, 0.002, 0.003), 0.0, 0.8)
    glass = material("Readout glass", (0.006, 0.0065, 0.008), 0.0, 0.45, 0.0, 0.10)
    steel = material("Screw", (0.60, 0.60, 0.60), 1.0, 0.30)
    base = material("Chassis", (0.010, 0.010, 0.012), 0.0, 0.6)
    tolex = pebbles(material("Pebbled covering", srgb((30, 30, 32)), 0.0, 0.46, 0.0, 0.40))
    gold = hammertone()
    knobless = material("Black plastic", srgb((17, 17, 19)), 0.0, 0.30, 0.30, 0.40)
    brushed = material("Brushed aluminium", (0.86, 0.87, 0.88), 1.0, 0.38)          # brushed along the band
    nt = brushed.node_tree
    geo, mp, hair, bump = (nt.nodes.new("ShaderNode" + q) for q in ("NewGeometry", "Mapping", "TexNoise", "Bump"))
    mp.inputs["Scale"].default_value = (0.6, 90.0, 1.0)
    hair.inputs["Scale"].default_value, hair.inputs["Detail"].default_value = 3.0, 4.0
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.10, 0.01
    for q, w in ((geo.outputs["Position"], mp.inputs["Vector"]), (mp.outputs["Vector"], hair.inputs["Vector"]), (hair.outputs["Fac"], bump.inputs["Height"]),
                 (bump.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])):
        nt.links.new(q, w)
    R, KH = G.KNOB

    def knob(px, py):
        x, y, h = wx(px), wy(py, Z), KH
        lathe(scene, "Knob skirt", x, y, Z, [(0, .965 * R, 0), (.03 * h, R, 0), (.10 * h, R, 0), (.15 * h, .97 * R, 0), (.26 * h, .86 * R, 0), (.28 * h, .82 * R, 0)], black)
        lathe(scene, "Knob grip", x, y, Z, [(.22 * h, .84 * R, 0), (.27 * h, .84 * R, 1), (.90 * h, .775 * R, 1), (.955 * h, .765 * R, 0), (.99 * h, .745 * R, 0),
                                              (1.0 * h, .715 * R, 0), (1.0 * h, .48 * R, 0)], black, flutes=36, depth=0.05, seg=360)
        lathe(scene, "Knob ring", x, y, Z, [(.98 * h, .500 * R, 0), (1.010 * h, .497 * R, 0), (1.014 * h, .485 * R, 0), (1.004 * h, .470 * R, 0)], dull)
        lathe(scene, "Knob top", x, y, Z, [(.98 * h, .475 * R, 0), (1.003 * h, .475 * R, 0), (1.007 * h, .25 * R, 0), (1.010 * h, .01 * R, 0)], top)

    def window(q):
        x0, y0, x1, y1 = q
        plank("Well", x0 - 2, y0 - 2, x1 + 2, y1 + 2, Z + 0.004, 0.02, slot)
        plank("Glass", x0, y0, x1, y1, Z + 0.012, 0.02, glass)
        w = 4
        for a in ((x0 - w, y0 - w, x1 + w, y0), (x0 - w, y1, x1 + w, y1 + w), (x0 - w, y0 - w, x0, y1 + w), (x1, y0 - w, x1 + w, y1 + w)):
            plank("Rim", *a, Z + 0.045, 0.06, rim, 0.014)

    def screw(px, py, r=0.05, z=Z, turn=None, m=steel):
        x, y = wx(px), wy(py, z)
        lathe(scene, "Screw", x, y, z, [(0, r, 0), (.35 * r, r, 0), (.6 * r, .8 * r, 0), (.68 * r, .4 * r, 0), (.68 * r, .01, 0)], m, seg=32)
        if turn is not False:
            brick("Screw slot", (x, y, z + .60 * r), (1.7 * r, .26 * r, .25 * r), slot, turn=(0, 0, rnd.uniform(0, 3.1) if turn is None else turn))

    # ---- the case: covering, the smooth panels let into it, the band ----------------------------------------------------
    plank("Chassis", -120, -120, G.W + 120, G.H + 160, -0.30, 0.4, base)
    cover = pebbles(projected(material("Covering, printed", COVER, 0.0, 0.46, 0.0, 0.40), G.plate(page, "print"), 0, 0, G.W, G.H, Z, top_only=COVER), 19.0, 0.55, 0.030)
    slab("Case front", -80, -90, G.W + 80, G.KEYBED[0], Z, 0.70, cover, 0.02, 3)
    zf = Z + 0.004
    face = grain(projected(material("Panel black", FACE, 0.0, 0.44, 0.0, 0.30), G.plate(page, "print"), 0, 0, G.W, G.H, zf, top_only=FACE), 420.0, 0.02)
    panels = list(G.HEADS) + [q for _, q, _ in G.columns(page)]
    if page == "PLAY":
        panels.append(G.LIVE_FRAME)
    if G.note(page):
        panels.append(G.note(page)["frame"])
    for x0, y0, x1, y1 in panels:
        plank("Panel", x0, y0, x1, y1, zf, .02, face)
        w = 2.6
        for q in ((x0 - w, y0 - w, x1 + w, y0), (x0 - w, y1, x1 + w, y1 + w), (x0 - w, y0 - w, x0, y1 + w), (x1, y0 - w, x1 + w, y1 + w)):
            plank("Panel edge", *q, Z + .030, .05, dull, .010)
    C = G.CHEEK
    y0, y1 = G.BAND
    slab("Band", -80, y0, G.W + 80, y1, Z + .10, .16, brushed, .035, 5)
    for x in (C + 22, G.W / 2.0, G.W - C - 22):
        screw(x, (y0 + y1) / 2.0, .034, Z + .10)
    for side in (0, 1):
        m = lambda a, b: (a, b) if not side else (G.W - b, G.W - a)
        a, b = m(-80, C - 2)
        slab("Side", a, -90, b, y0 - 1, Z + .10, .5, tolex, .05, 6)
        # a carrying handle: a black dish let into the side
        a, b = m(-30, C - 12)
        slab("Handle plate", a, 214, b, 356, Z + .125, .05, knobless, .03, 5)
        a, b = m(-30, C - 19)
        plank("Handle dish", a, 226, b, 344, Z + .128, .03, slot)
        a, b = m(-30, C - 24)
        slab("Handle", a, 240, b, 330, Z + .19, .08, knobless, .035, 6)
        for yy in (221, 349):
            screw(m(C - 17, C - 17)[0], yy, .028, Z + .125, False)
        # the draw latch that holds the two halves together, right over the band
        a, b = m(5, C - 9)
        slab("Latch plate", a, y0 - 42, b, y1 - 3, Z + .15, .06, dull, .02, 4)
        a, b = m(9, C - 13)
        slab("Latch lever", a, y0 - 35, b, y0 - 6, Z + .23, .07, chrome, .03, 5)
        a, b = m(11, C - 15)
        slab("Latch hook", a, y0 - 10, b, y1 - 7, Z + .20, .05, chrome, .02, 4)
    clear_keys = keyboard(screw, knobless)
    # ---- header: four lamps ----------------------------------------------------------------------------------------------
    zp = zf
    lit = G.LIT.get(page, "1111")
    for n, kind in enumerate(G.LAMPS):
        x, y = wx(G.W - 72 - G.LAMP_PITCH * (len(G.LAMPS) - 1 - n)), wy(G.HEADER_Y, zp)
        r, on = G.LAMP_R / G.PPU, lit[n] == "1"
        color = {"crystal": (70, 176, 255), "magnet": (255, 98, 24), "reed": (255, 158, 20), "ivory": (255, 240, 205)}[kind]
        lathe(scene, "Lamp ring", x, y, zp, [(0, r * 1.36, 0), (.03, r * 1.36, 0), (.045, r * 1.22, 0), (.03, r, 0)], chrome, seg=48)
        gem = glow(material("Lamp " + kind, srgb(color if on else tuple(int(v * .26) for v in color)), 0.0, 0.18, 0.8), color, .42 if on else 0.0)
        lathe(scene, "Lamp", x, y, zp, [(0, r, 0), (.030, r * .97, 0), (.055, r * .74, 0), (.068, r * .40, 0), (.071, r * .03, 0)], gem, seg=40)

    # ---- the cells ---------------------------------------------------------------------------------------------------------
    rest, struck = [], []                                    # objects that only one of the two states shows
    switch = []                                              # functions of 0 / 1
    red = glow(material("Tab lamp", srgb((96, 14, 10)), 0.0, 0.25, 0.5), (255, 26, 10), 0.0)

    def tablet(q, state, face, big):
        """a two-way tablet on its axle: off, its lower edge stands up; on, it is pushed in. A small red lamp over it."""
        x0, y0, x1, y1 = q
        top_gap = {0: 0, 1: 10, 2: 15}[big]
        ya, yb = wy(y0 + top_gap, Z + .10), wy(y1, Z + .10)
        h = {0: .13, 1: .15, 2: .17}[big]
        o = brick("Tablet", (wx((x0 + x1) / 2.0), (ya + yb) / 2.0, Z + .12), ((x1 - x0) / G.PPU, (ya - yb) * .985, h), face, {0: .035, 1: .035, 2: .055}[big], 5,
                  turn=(math.radians(-9.0 if not state else 9.0), 0, 0))
        (struck if state else rest).append(o)

    def lamp_bar(x0, x1, y0, y1):
        plank("Lamp seat", x0 - 2, y0 - 2, x1 + 2, y1 + 2, Z + .03, .04, chrome, .012)
        plank("Lamp bar", x0, y0, x1, y1, Z + .045, .05, red, .018, 4)

    faces = []
    boxes = G.tablets(page)
    small = [G.rocker(q) for i, q, _, _ in G.cells(page) if panel.params[i][0] in G.ROCKERS]
    if boxes or small:
        for s in ("off", "on"):
            faces.append(on_screen(material("Tablet " + s, srgb(G.IVORY), 0.0, 0.50, 0.0, 0.18), "tabs_%s_%s.png" % (page.lower(), s)))
    seat = material("Tablet seat", (0.006, 0.006, 0.007), 0.0, 0.5, 0.0, 0.25)
    if page == "PLAY":
        a, b, c, d = boxes[0][1][0] - 3, G.TABLETS_Y[0] - 3, boxes[-1][1][2] + 3, G.TABLETS_Y[1] + 2
        plank("Tablet rail", a, b, c, d, Z + .010, .02, seat)
    for _, (a, b, c, d) in boxes:
        big = 1 if page == "PLAY" else 2
        if big == 2:
            plank("Tablet seat", a - 3, b + 11, c + 3, d + 3, Z + .010, .02, seat, 0)
            for q in ((a - 6, b + 8, c + 6, b + 11), (a - 6, d + 3, c + 6, d + 6), (a - 6, b + 8, a - 3, d + 6), (c + 3, b + 8, c + 6, d + 6)):
                plank("Seat rim", *q, Z + .06, .08, chrome, .014)
        for s in (0, 1):
            tablet((a, b, c, d) if big == 1 else (a, b, c, d), s, faces[s], big)
        cx = (a + c) / 2.0
        lamp_bar(*((cx - 14, cx + 14, b + .5, b + 5) if big == 1 else (cx - 26, cx + 26, b - 3, b + 3)))
    for a, b, c, d in small:
        plank("Rocker seat", a - 3, b - 3, c + 3, d + 3, Z + .010, .02, seat, 0)
        for q in ((a - 6, b - 6, c + 6, b - 3), (a - 6, d + 3, c + 6, d + 6), (a - 6, b - 6, a - 3, d + 6), (c + 3, b - 6, c + 6, d + 6)):
            plank("Rocker rim", *q, Z + .06, .08, chrome, .014)
        for s in (0, 1):
            tablet((a, b, c, d), s, faces[s], 0)
            z = Z + .12 + .07
            o = plank("Rocker lamp", (a + c) / 2 - 9, b + 12, (a + c) / 2 + 9, b + 17, z + (.035 if s else -.012), .05, red, .012)
            (struck if s else rest).append(o)
    for i, cell, _, _ in G.cells(page):
        p = G.parts(cell)
        if panel.params[i][0] not in G.ROCKERS:
            knob(*p["knob"])
        window(p["window"])
    n = G.note(page)
    if n:                                                    # the bezel of the picture: the picture itself is laid in by the cut
        x0, y0, x1, y1 = n["picture"]
        plank("Picture well", x0, y0, x1, y1, Z + .004, .02, slot)
        for q in ((x0 - 6, y0 - 6, x1 + 6, y0), (x0 - 6, y1, x1 + 6, y1 + 6), (x0 - 6, y0 - 6, x0, y1 + 6), (x1, y0 - 6, x1 + 6, y1 + 6)):
            slab("Picture bezel", *q, Z + .075, .10, alu, .022, 4)

    lifts, glows = [], {}
    if page == "PLAY":
        lifts, glows = open_case(scene, rest, struck, screw, dict(chrome=chrome, alu=alu, gold=gold, slot=slot, steel=steel, tolex=tolex))

    # Studio lighting: warm key from the upper left, soft front, cooler right edge, weak back strip
    area("Key softbox", (-8, 6, 15), 760, (1.0, 0.98, 0.94), 9, 6)
    area("Front fill", (2, -12, 9), 290, (1.0, 0.99, 0.98), 14, 4)
    area("Right edge", (12, 2, 7), 230, (0.90, 0.95, 1.0), 4, 8)
    area("Back strip", (0, 10, 7), 220, (1.0, 0.96, 0.90), 13, 1.2)
    bpy.ops.object.camera_add(location=(0, -ST * 40, CT * 40), rotation=(T, 0, 0))
    cam = bpy.context.object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = G.W / G.PPU
    cam.data.clip_end = 500
    scene.camera = cam
    (OUT / "pointer.json").write_text(json.dumps(dict(
        dy=round(-KH * 1.008 * ST * G.PPU, 2), rx=round(R * G.CAP * G.PPU, 2), ry=round(R * G.CAP * CT * G.PPU, 2)), indent=1) + "\n")

    def put(state):
        on = state == "lit"
        clear_keys(int(state[4:]) if state.startswith("keys") else -1)
        for o in rest:
            o.hide_render = on
        for o in struck:
            o.hide_render = not on
        q = red.node_tree.nodes["Principled BSDF"]
        q.inputs["Emission Strength"].default_value = .75 if on else 0.0
        q.inputs["Base Color"].default_value = (*srgb((214, 20, 12) if on else (74, 14, 11)), 1)
        lift = int(state[4:]) / (LIFTS - 1.0) if state.startswith("lift") else 0.0
        for o, z in lifts:
            o.location.z = z + .20 * lift
        for kind, (m, color, strength) in glows.items():
            glow(m, color, strength if state == kind else 0.0)
        x0, y0, x1, y1 = 0, 0, G.W, G.H                       # the partial states only need their own part of the page
        if state.startswith("lift"):
            x0, y0, x1, y1 = G.WELL[0], G.DAMPER_CUT[0] - 4, G.WELL[2], G.DAMPER_CUT[1] + 4
        elif state.startswith("keys"):
            x0, y0, x1, y1 = 0, G.KEYBED[0] - 4, G.W, G.H
        elif state in ("crystal", "magnet"):
            x0, y0, x1, y1 = G.WELL
        r = scene.render
        r.use_border, r.use_crop_to_border = True, False
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / G.W, x1 / G.W, 1 - y1 / G.H, 1 - y0 / G.H
    return scene, put


def keyboard(screw, black_plastic):
    """The 88 keys under the band. Returns the function that presses them: every other white key (0, 1), the black ones (2), or none (-1).
    A pressed key turns about its far end, as a real one does, a little further than real so it shows from above."""
    white = glow(material("White key", srgb((250, 248, 240)), 0.0, 0.26, 0.35, 0.45), (255, 250, 240), 0.10)
    white_lit = glow(material("White key, down", srgb((246, 226, 178)), 0.0, 0.26, 0.35, 0.45), (255, 190, 96), 0.10)
    black = material("Black key", srgb((15, 15, 17)), 0.0, 0.24, 0.45, 0.45)
    black_lit = glow(material("Black key, down", srgb((92, 60, 26)), 0.0, 0.24, 0.45, 0.45), (255, 170, 70), 0.10)
    felt = grain(material("Key felt", srgb((150, 20, 26)), 0.0, 0.95, 0.0, 0.05), 140.0, 0.25)
    bed = material("Keybed", (0.004, 0.004, 0.005), 0.0, 0.7)
    zk = Z - .10
    plank("Keybed", -80, G.KEYBED[0] - 4, G.W + 80, G.H + 60, zk - .34, .1, bed)
    slab("Felt strip", G.CHEEK, G.FELT_Y[0] - 6, G.W - G.CHEEK, G.FELT_Y[1], zk - .03, .2, felt, .01, 2)
    slab("Key slip", -80, G.H - 3.5, G.W + 80, G.H + 70, zk - .08, .4, black_plastic, .02, 4)
    for a, b in ((-80, G.WHITE_X0 - 3), (G.WHITE_X0 + 52 * G.WHITE_W + 3, G.W + 80)):
        slab("Cheek block", a, G.KEYBED[0], b, G.H + 60, zk + .10, .5, black_plastic, .05, 6)
    keys = []
    for order, (note, sharp, a, b) in enumerate(G.piano()):
        y0, y1 = G.BLACK_Y if sharp else G.WHITE_Y
        z, h = (zk + .11, .22) if sharp else (zk, .26)
        up = plank("Key", a + (.3 if sharp else .55), y0 - 6, b - (.3 if sharp else .55), y1, z, h, black if sharp else white, .030 if sharp else .022, 4)
        down = plank("Key down", a + (.3 if sharp else .55), y0 - 6, b - (.3 if sharp else .55), y1, z, h, black_lit if sharp else white_lit, .030 if sharp else .022, 4)
        down.location.z -= .075
        down.rotation_euler = (math.radians(7.0 if sharp else 8.0), 0, 0)
        keys.append((2 if sharp else order % 2, up, down))

    def press(which):
        for group, up, down in keys:
            up.hide_render, down.hide_render = group == which, group != which
    return press


def open_case(scene, rest, struck, screw, M):
    """PLAY's instrument. Returns (the dampers with their height at rest, what glows in which state)."""
    x0, y0, x1, y1 = G.WELL
    n = panel.NKEY
    chrome, alu, gold, slot = M["chrome"], M["alu"], M["gold"], M["slot"]
    iron = grain(material("Graphite casting", srgb((66, 69, 75)), 0.55, 0.44, 0.10), 130.0, 0.10)
    dark = material("Case floor", srgb((15, 15, 18)), 0.0, 0.8, 0.0, 0.10)
    wire = material("Steel wire", (0.80, 0.80, 0.80), 1.0, 0.24)
    copper = grain(material("Copper wound", (0.80, 0.34, 0.15), 1.0, 0.32), 300.0, 0.12)
    coilwire = material("Coil wire", (0.76, 0.28, 0.10), 1.0, 0.30)
    crystal = material("Crystal", srgb((120, 172, 206)), 0.0, 0.16, 0.5, 0.5)
    red = grain(material("Red felt", srgb((176, 26, 30)), 0.0, 0.95, 0.0, 0.05), 140.0, 0.25)
    leather = glow(grain(material("Leather", srgb((236, 196, 142)), 0.0, 0.80, 0.0, 0.12), 90.0, 0.14), (255, 206, 146), 0.16)
    leather_lit = glow(grain(material("Leather, struck", srgb((236, 192, 136)), 0.0, 0.80, 0.0, 0.12), 90.0, 0.14), (255, 190, 104), 0.45)
    maple = material("Maple", srgb((206, 164, 112)), 0.0, 0.5, 0.15)
    head = material("Damper head", srgb((24, 24, 27)), 0.0, 0.30, 0.4, 0.4)
    board = walnut("Reed board", ((66, 36, 20), (112, 66, 36), (152, 98, 56)), 0.42, 0.30, 0.3, (0.30, 1.9, 5.0), 3.1, 1.1, 7.5)
    board.node_tree.nodes["Wave Texture"].bands_direction = "Y"
    reedsteel = material("Reed steel", (0.74, 0.75, 0.77), 1.0, 0.25)
    pad = grain(material("Sticky pad", srgb((232, 222, 200)), 0.0, 0.85, 0.0, 0.10), 80.0, 0.2)
    pad_lit = glow(material("Sticky pad, pulled", srgb((246, 226, 180)), 0.0, 0.85, 0.0, 0.10), (255, 200, 100), 0.35)
    pinsteel = glow(material("Tuning pins", (0.86, 0.87, 0.90), 1.0, 0.34), (220, 226, 236), .05)
    bridge = material("Bridge, black anodised", (0.035, 0.037, 0.042), 0.9, 0.34)
    core = material("Coil core", srgb((18, 18, 20)), 0.0, 0.4, 0.2)
    lifts = []

    plank("Floor", x0, y0, x1, y1, Z + .006, .02, dark)
    for a in ((x0 - 7, y0 - 7, x1 + 7, y0), (x0 - 7, y1, x1 + 7, y1 + 7), (x0 - 7, y0 - 7, x0, y1 + 7), (x1, y0 - 7, x1 + 7, y1 + 7)):
        slab("Case edge", *a, Z + .22, .25, alu, .03, 5)
    zs = Z + .34                                                    # the strings' height
    line = lambda dy: [(x0, G.bridge(0) + dy)] + [(G.key_mid(k), G.bridge(k) + dy) for k in range(n)] + [(x1, G.bridge(n - 1) + dy + 1)]
    # the harp: a graphite casting beyond the bridge, with ribs and holes; bars between the sections; the pin block in front
    zp = zs - .06
    ribbon("Harp", [(x0, y0), (x1, y0)], line(-21), zp, .16, iron, .02)
    ribbon("Harp lip", line(-27), line(-21), zp + .05, .10, iron, .018)
    slab("Harp rim", x0, y0, x1, y0 + 6, zp + .06, .12, iron, .03, 4)
    slab("Harp rim", x1 - 7, y0, x1, G.bridge(n - 1) - 20, zp + .06, .12, iron, .03, 4)
    for px, py, r in ((672, 133, 24), (668, 180, 13), (618, 114, 13), (562, 109, 8)):
        x, y, rr = wx(px), wy(py, zp), r / G.PPU
        lathe(scene, "Hole rim", x, y, zp - .01, [(0, rr * 1.22, 0), (.030, rr * 1.18, 0), (.042, rr * 1.10, 0), (.030, rr * 1.0, 0), (.012, rr * .98, 0)], iron)
        lathe(scene, "Hole", x, y, zp - .01, [(0, rr * .985, 0), (.0135, rr * .985, 0), (.0136, rr * .5, 0)], slot)
    nose = material("Nose bolt", (0.46, 0.47, 0.49), 1.0, 0.30)
    for px, py in ((262, 102), (306, 102), (350, 105), (398, 107), (536, 108), (536, 156), (641, 144), (590, 140)):     # the bolts that hold it down
        r = .052
        lathe(scene, "Nose bolt", wx(px), wy(py, zp), zp, [(0, r * 1.25, 0), (.012, r * 1.2, 0), (.016, r, 0), (.040, r * .92, 0), (.062, r * .62, 0), (.072, r * .05, 0)], nose, seg=32)
    for bx in G.bars():
        k = min(range(n), key=lambda q: abs(G.key_mid(q) - bx))
        slab("Harp bar", bx - 4.5, y0 + 3, bx + 4.5, G.PIN_BLOCK[1] - 1, zs + .15, .16, iron, .035, 5)
        for yy in (y0 + 12, G.PIN_BLOCK[1] - 15):
            screw(bx, yy, .032, zs + .15)
    slab("Pin block", x0, G.PIN_BLOCK[0], x1, G.PIN_BLOCK[1], zs - .10, .2, iron, .02)
    ribbon("Bridge", line(-9), line(9), zs - .10, .14, bridge, .012)
    plank("Felt", x0, G.SHANK + 1, x1, G.AGRAFFE - 4, zs - .05, .12, red, .01)
    slab("Agraffes", x0, G.AGRAFFE - 4, x1, G.AGRAFFE + 3, zs - .012, .16, alu, .02)

    for k in range(n):
        cx, b = G.key_mid(k), G.bridge(k)
        back = b - 17                                               # the hitch pin
        wires = ((0, .023, copper),) if k < 13 else ((-2.2, .0125, copper), (2.2, .0125, copper)) if k < 30 else ((-2.3, .0072, wire), (2.3, .0072, wire))
        for q, (dx, rad, m) in enumerate(wires):
            pin = G.PINS[(k + q) % 3]
            rod("String", (wx(cx + dx), wy(b + 11, zs), zs), (wx(cx + dx), wy(G.AGRAFFE, zs), zs), rad, m, 10)
            rod("String end", (wx(cx + dx), wy(back, zs), zs), (wx(cx + dx), wy(b + 11, zs), zs), min(rad, .008), wire, 8)
            rod("String end", (wx(cx + dx), wy(G.AGRAFFE, zs), zs), (wx(cx + dx * .8), wy(pin, zs), zs), min(rad, .008), wire, 8)
        rod("Hitch pin", (wx(cx), wy(back, zp), zp - .02), (wx(cx), wy(back, zp), zs + .02), .018, nose, 12)
        z0 = zs - .12
        for q in range(len(wires)):
            px, py = cx + wires[q][0] * .8, G.PINS[(k + q) % 3]
            rod("Tuning pin", (wx(px), wy(py, z0), z0), (wx(px), wy(py, z0), zs + .06), .021, pinsteel, 14)
        # the crystal under the strings: a small block in a steel seat
        brick("Crystal", (wx(cx), wy(b, zs - .02), zs - .045), (.074, G.CRYSTAL_H / G.PPU / CT, .075), crystal, .016, 3)
        # the hammer: a leather nose on a maple moulding, its shank running back under the plate
        ya, yb = G.HAMMER
        for s, group in ((0, rest), (1, struck)):
            hz = Z + (.27 if s else .15)
            group.append(brick("Hammer", (wx(cx), wy((ya + yb) / 2.0, hz), hz - .05), (.070, (yb - ya) / G.PPU / CT, .10), maple, .02, 2))
            group.append(brick("Hammer nose", (wx(cx), wy((ya + yb) / 2.0 - 1, hz), hz), (.078, (yb - ya - 9) / G.PPU / CT, .10), leather_lit if s else leather, .036, 4))
            group.append(plank("Shank", cx - 1.6, yb - 1, cx + 1.6, G.SHANK + 6, hz - .06, .03, maple))
        if k < G.DAMPERS:
            dz = zs + .03
            for o in (plank("Damper felt", cx - 3.9, G.DAMPER[0], cx + 3.9, G.DAMPER[1] + 4, dz + .03, .05, red, .006, 2),
                      plank("Damper", cx - 3.7, G.DAMPER[0] + 1, cx + 3.7, G.DAMPER[1] - 1, dz + .13, .10, head, .018, 3)):
                lifts.append((o, o.location.z))
    # the magnet pickups: one long coil a section, wound round a black core with a steel pole under every key, hung on the bars
    ya, yb = G.COIL
    zc = zs + .10
    for s, (a, b) in enumerate(G.sections()):
        xa, xb, half = G.KEYS[a][0] + 1.0, G.KEYS[b][1] - 1.0, (yb - ya) / 2.0
        cy = (ya + yb) / 2.0
        plank("Coil core", xa + 6, cy - 6.5, xb - 6, cy + 6.5, zc + .10, .12, core, .02)
        for t in range(6):
            r = half - 1.0 - 1.55 * t
            z = zc + .062 * math.sin(math.pi * (.12 + .76 * t / 5.0))
            ring = [(wx(xa + half + r * math.cos(u)), wy(cy, z) + r * math.sin(u) / G.PPU / CT, z) for u in [math.pi / 2 + math.pi * i / 16 for i in range(17)]]
            ring += [(wx(xb - half + r * math.cos(u)), wy(cy, z) + r * math.sin(u) / G.PPU / CT, z) for u in [-math.pi / 2 + math.pi * i / 16 for i in range(17)]]
            tube("Coil turn", ring, .0088, coilwire, True)
        for k in range(a, b + 1):
            cx = G.key_mid(k)
            if xa + 9 < cx < xb - 9:
                lathe(scene, "Pole", wx(cx), wy(cy, zc + .10), zc + .09, [(0, .030, 0), (.022, .030, 0), (.030, .022, 0), (.031, .003, 0)], chrome, seg=20)
    # the reed board: walnut, a gold rail that clamps the reeds, sticky pads on levers, a gold rail in front
    zb = Z + .12
    slab("Reed board", x0, G.PIN_BLOCK[1] + 1, x1, y1, zb, .12, board, .012, 2)
    a, b = G.CLAMP
    slab("Clamp", x0 + 1, a, x1 - 1, b, zb + .13, .13, gold, .03, 4)
    for s, (ka, kb) in enumerate(G.sections()):
        for k in range(ka + 1, kb + 1, 4):
            screw((G.KEYS[k][0] + G.KEYS[k][1]) / 2.0, (a + b) / 2.0, .040, zb + .13)
    slab("Front rail", x0 + 1, G.CUT_BOTTOM - 6, x1 - 1, y1 + 1, zb + .06, .08, gold, .02, 3)
    for k in range(n):
        cx, tip = G.key_mid(k), G.reed_tip(k)
        zr = zb + .10
        plank("Reed", cx - 2.7, b - 4, cx + 2.7, tip, zr, .016, reedsteel, .004, 2)
        plank("Reed root", cx - 3.7, b - 4, cx + 3.7, b + 5, zr + .012, .02, reedsteel, .004, 2)
        for s, group in ((0, rest), (1, struck)):
            dy, dz, m = (0, 0, pad) if not s else (3.0, -.05, pad_lit)
            group.append(plank("Pad lever", cx - 1.6, tip + 2 + dy, cx + 1.6, G.CUT_BOTTOM, zr - .05 + dz, .02, maple, .004, 2))
            group.append(plank("Pad", cx - 3.8, tip - 4 + dy, cx + 3.8, tip - 4 + G.PAD_LEN + dy, zr - .015 + dz, .06, m, .018, 3))
    return lifts, {"crystal": (crystal, (50, 150, 250), 1.5), "magnet": (coilwire, (255, 84, 16), .42)}


def render(page, only=()):
    print("Rendering 3D plate:", page, flush=True)
    PLATES.mkdir(parents=True, exist_ok=True)
    scene, put = build(page)
    for state in only or states(page):
        put(state)
        scene.render.filepath = str(PLATES / ("%s%s_%s.png" % ("draft_" if DRAFT else "", page.lower(), state)))
        bpy.ops.render.render(write_still=True)


def cut():
    """build/plates/ -> tools/chassis/: every page's plate, PLAY's film strips, the tablets and rockers.
    A key: at rest, its strings and reed swinging at four strengths, and the moment its hammer strikes. The pickups' glow: blue
    crystals fading into copper coils. The dampers: five heights."""
    import numpy as np
    from PIL import Image
    lin = lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4).astype(np.float32)
    enc = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 0) ** (1 / 2.4) - .055)
    out = lambda a: Image.fromarray((np.clip(enc(a), 0, 1) * 255 + .5).astype("u1"))

    def load(page, state):
        """a render at its final size, in linear light; every page is lit a touch crisper than the denoiser leaves it"""
        im = Image.open(PLATES / ("%s_%s.png" % (page.lower(), state))).convert("RGB")
        return lin(np.asarray(im.resize((G.W, G.H), Image.LANCZOS), np.float32) / 255)

    for page in G.PAGES:
        if not (PLATES / ("%s_rest.png" % page.lower())).exists():
            print("no render of", page)
            continue
        rest = load(page, "rest")
        plate = out(rest)
        n = G.note(page)
        if n:
            lay_picture(plate, n)
        if page == "PLAY":
            import gc_mark
            for dx, dy, ink in ((1, 1, (18, 19, 22)), (-.5, -.5, (214, 218, 226)), (0, 0, (150, 154, 162))):      # our mark, cast in the harp
                gc_mark.stamp(plate, 424 + dx, 98 + dy, 90, ink)
        plate.save(OUT / G.plate(page), optimize=True)
        lit = load(page, "lit") if "lit" in states(page) else None
        for pid, (a, b, c, d) in G.tablets(page) + [(panel.params[i][0], G.rocker(q)) for i, q, _, _ in G.cells(page) if panel.params[i][0] in G.ROCKERS]:
            m = 5 if page == "TABS" else 4 if page != "PLAY" else 3          # with the seat round it, where the red light falls
            out(lit[b - m:d + m, a - m:c + m]).save(OUT / ("tab_%s_%s_on.png" % (page.lower(), pid)), optimize=True)
        if page != "PLAY":
            continue
        tall = G.CUT_BOTTOM - G.key_top(0)
        wide = max(b - a for a, b in G.KEYS)
        sheet = Image.new("RGB", (wide * panel.NKEY, tall * panel.LEVELS))
        reed0 = G.CLAMP[1] + 2
        for k, (a, b) in enumerate(G.KEYS):
            y0, tip = G.key_top(k), int(G.reed_tip(k))
            ys = np.arange(y0, G.CUT_BOTTOM)
            stop = G.DAMPER[0] - 3 if k < G.DAMPERS else G.AGRAFFE - 6
            still = G.AGRAFFE - 6
            wave = np.where(ys < still, np.sin(np.pi * np.clip((ys - y0 + 8) / (still + 8.0 - y0), 0, 1)) ** .8, 0)          # still at the bridge and the agraffe
            reed = np.clip((ys - reed0) / float(tip - 4 - reed0), 0, 1) ** 1.5 * (ys < tip - 4)                             # a reed swings at its free end
            lens = np.sin(np.pi * (np.arange(b - a) + .5) / (b - a))[None, :, None]
            shape = np.maximum(wave, reed)[:, None, None]
            tint = np.where((ys < still)[:, None, None], np.array([1.0, .94, .82], np.float32), np.array([1.0, .84, .48], np.float32))
            for lv in range(panel.LEVELS):
                im = np.array(lit[y0:G.CUT_BOTTOM, a:b] if lv == 5 else rest[y0:G.CUT_BOTTOM, a:b])
                if lv:
                    move, acc = (0, .7, 1.2, 1.8, 2.5, 2.7)[lv], 0
                    src = lit if lv == 5 else rest
                    for q in range(16):
                        dx = move * math.sin(2 * math.pi * (q + .5) / 32 - math.pi / 2)
                        f = math.floor(dx)
                        acc = acc + ((1 - (dx - f)) * src[y0:G.CUT_BOTTOM, a - f:b - f] + (dx - f) * src[y0:G.CUT_BOTTOM, a - f - 1:b - f - 1]) / 16
                    gain = (0, .22, .42, .66, .95, 1.1)[lv] * shape * lens
                    im = (im * (1 - shape) + acc * shape) * (1 + gain * tint) + shape * lens * tint * .020 * lv / 2
                sheet.paste(out(im), (k * wide, lv * tall))
        sheet.save(OUT / "keys.png", optimize=True)
        a, b = G.KEYS[0][0], G.KEYS[G.DAMPERS - 1][1]
        t, u = G.DAMPER_CUT
        strip = Image.new("RGB", (b - a, LIFTS * (u - t)))
        for n in range(LIFTS):
            src = rest if not n else load(page, "lift%d" % n)
            im = np.array(rest[t:u, a:b])                            # the bars stay as they are: only the keys' own columns move,
            ease = np.clip((u - .5 - np.arange(t, u)) / 5, 0, 1)[:, None, None]      # and the lower edge melts into the page
            for xa, xb in G.KEYS[:G.DAMPERS]:
                im[:, xa - a:xb - a] = rest[t:u, xa:xb] * (1 - ease) + src[t:u, xa:xb] * ease
            strip.paste(out(im), (0, n * (u - t)))
        strip.save(OUT / "dampers.png", optimize=True)
        cut_piano(rest, [load(page, "keys%d" % k) for k in range(3)], out)
        blue, warm = load(page, "crystal"), load(page, "magnet")
        cuts = [("crystals_%d" % s, G.crystal_cut(s)) for s in range(len(panel.SECTIONS))]
        cuts.append(("coils", (G.KEYS[0][0] - 2, G.COIL_CUT[0], G.KEYS[-1][1] + 2, G.COIL_CUT[1])))
        for name, (a, t, b, u) in cuts:
            strip = Image.new("RGBA", (b - a, G.GLOWS * (u - t)))
            m = np.ones((u - t, b - a), np.float32)
            if name == "coils":                                       # its edges melt, so the strings under it may swing up to it
                m *= (np.clip(np.minimum(np.arange(u - t) + .5, u - t - np.arange(u - t) - .5) / 9.0, 0, 1) ** .8)[:, None]
            for n in range(G.GLOWS):
                p = n / (G.GLOWS - 1.0)
                f = lambda v: v ** 1.2
                im = rest[t:u, a:b] + f(1 - p) * (blue[t:u, a:b] - rest[t:u, a:b]) + f(p) * (warm[t:u, a:b] - rest[t:u, a:b])
                pic = out(im).convert("RGBA")
                pic.putalpha(Image.fromarray((m * 255).astype("u1")))
                strip.paste(pic, (0, n * (u - t)))
            (strip if name == "coils" else strip.convert("RGB")).save(OUT / (name + ".png"), optimize=True)
        print("case: %d keys, %d pictures each" % (panel.NKEY, panel.LEVELS))


def cut_piano(rest, down, out):
    """the case's own keys, pressed: one picture a key, clear where a neighbour covers it. chassis/piano.png is a row of them."""
    import numpy as np
    from PIL import Image
    keys = G.piano()
    y0, y1 = G.WHITE_Y[0], G.H - 4
    sharp_y = G.BLACK_Y[1] + 5 - y0                                      # a black key's front and its shadow
    row = Image.new("RGBA", (G.WHITE_W * len(keys), y1 - y0))
    for k, (note, sharp, a, b) in enumerate(keys):
        src = down[2] if sharp else down[k % 2]
        pic = out(src[y0:y1, a:b]).convert("RGBA")
        m = np.full((y1 - y0, b - a), 255, np.uint8)
        if sharp:
            m[sharp_y:] = 0
        else:
            for _, _, c, d in keys[52:]:
                if c < b and d > a:
                    m[:sharp_y, max(0, c - a):max(0, d - a)] = 0
        pic.putalpha(Image.fromarray(m))
        row.paste(pic, (k * G.WHITE_W, 0))
    row.save(OUT / "piano.png", optimize=True)


def lay_picture(plate, n):
    """a picture of tools/render_pictures.py into its bezel, with the bezel's shadow on it"""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    x0, y0, x1, y1 = n["picture"]
    w, h = x1 - x0, y1 - y0
    sh = Image.new("L", (w, h), 255)
    d = ImageDraw.Draw(sh)
    d.rectangle((0, 0, w, 5), fill=70)
    d.rectangle((0, 0, 4, h), fill=90)
    sh = np.asarray(sh.filter(ImageFilter.GaussianBlur(4)), np.float32)[..., None] / 255

    def load(name):
        return np.asarray(Image.open(PLATES / ("picture_%s.png" % name)).convert("RGB").resize((w, h), Image.LANCZOS), np.float32) * sh

    if not (PLATES / ("picture_%s.png" % n["art"])).exists():
        print("no picture", n["art"])
        return
    im = Image.fromarray(load(n["art"]).astype("u1"))
    if n["art"] == "pickup":                                    # and a strip of it: from the crystals lit to the coils lit
        dark, blue, warm = load("pickup"), load("pickup_crystal"), load("pickup_magnet")
        strip = Image.new("RGB", (w, h * G.FADES))
        for k in range(G.FADES):
            p = k / (G.FADES - 1.0)
            f = Image.fromarray(np.clip(dark + (1 - p) * (blue - dark) + p * (warm - dark), 0, 255).astype("u1"))
            label_pickups(f)
            strip.paste(f, (0, k * h))
        strip.save(OUT / "listen.png", optimize=True)
        im = strip.crop((0, 0, w, h))
    plate.paste(im, (x0, y0))


def label_pickups(im):
    from PIL import ImageDraw
    import panel_paint
    d, s = ImageDraw.Draw(im), panel_paint.S
    panel_paint.S = 1
    panel_paint.text(d, 12, 22, "CRYSTAL", 22, (168, 218, 250), "lm", 1.2)
    panel_paint.text(d, im.width - 12, im.height - 20, "MAGNET", 22, (255, 178, 124), "rm", 1.2)
    panel_paint.S = s


if __name__ == "__main__":
    if bpy is None:
        cut()
    else:
        only = [b for a, b in zip(ARGS, ARGS[1:]) if a == "--state"]
        for name in G.PAGES if "--all" in ARGS else [b for a, b in zip(ARGS, ARGS[1:]) if a == "--page"]:
            render(name, only)
