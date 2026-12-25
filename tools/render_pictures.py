"""The pictures in Roadcasez's spare columns, rendered in Blender 5.x (Cycles): each shows what its page is about.

    blender -b -P tools/render_pictures.py -- [--only pickup ...] [--draft]

  pickup   one wound string over a crystal on the bridge and a magnet in its copper coil (three renders: dark, crystal lit,
           coil lit; the skin fades between them with the Pickup knob)
  reed     one steel reed in its clamp, the sticky pad that lifts it, the charged brass plate it swings through
  pedals   two chrome pedals of the case's foot unit
  amp      the corner of a combo amplifier
  lamp     a tremolo's bulb and the light cells round it
  stage    the whole instrument, closed, on its splayed chrome legs, on an empty stage

Writes 3 x pictures to build/plates/picture_<name>.png; plain "python tools/render_plates.py" lays them into the plates.
Everything is modelled here; no maker's shapes, names or logos.
"""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import panel_geom as G  # noqa: E402
import render_plates as R  # noqa: E402
from render_plates import area, brick, glow, grain, hammertone, material, pebbles, rod, spun, srgb, tube, walnut  # noqa: E402

n = G.note("PICKUP")["picture"]
WIDE, TALL = n[2] - n[0], n[3] - n[1]


def scene_of(exposure=1.0, world=(.10, .11, .13), strength=.4):
    s = R.setup_scene(WIDE, TALL, 1 if R.DRAFT else 3, 32 if R.DRAFT else 320)
    s.view_settings.exposure = exposure
    b = s.world.node_tree.nodes["Background"]
    b.inputs[0].default_value, b.inputs[1].default_value = (*world, 1), strength
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    return s


def camera(scene, loc, aim, lens=70, fstop=0, shift=(0, 0)):
    bpy.ops.object.camera_add(location=loc)
    c = bpy.context.object
    c.rotation_euler = (Vector(aim) - c.location).to_track_quat("-Z", "Y").to_euler()
    c.data.lens, c.data.sensor_fit, c.data.sensor_height = lens, "VERTICAL", 36
    c.data.shift_x, c.data.shift_y = shift
    if fstop:
        c.data.dof.use_dof = True
        c.data.dof.focus_distance = (Vector(aim) - c.location).length
        c.data.dof.aperture_fstop = fstop
    scene.camera = c


def turned(name, at, profile, mat, seg=96, flutes=0, depth=0.0):
    return R.lathe(bpy.context.scene, name, at[0], at[1], at[2], profile, mat, flutes, depth, seg)


def screw(at, r, mat, slot):
    turned("Screw", at, [(0, r, 0), (.35 * r, r, 0), (.6 * r, .82 * r, 0), (.70 * r, .4 * r, 0), (.70 * r, .01, 0)], mat, 48)
    brick("Screw slot", (at[0], at[1], at[2] + .62 * r), (1.75 * r, .24 * r, .25 * r), slot, turn=(0, 0, random.uniform(0, 3)))


def common():
    return dict(chrome=material("Chrome", (.72, .73, .75), 1.0, .12), alu=grain(material("Aluminium", (.52, .53, .55), 1.0, .34), 60, .02),
                black=material("Black plastic", srgb((22, 22, 24)), 0, .35, .2, .4), slot=material("Slot", (.002, .002, .003), 0, .8),
                gold=hammertone(scale=7.0, strength=.35), brass=material("Brass", (.80, .52, .20), 1.0, .24), steel=material("Steel", (.66, .67, .69), 1.0, .26),
                tolex=pebbles(material("Covering", srgb((26, 26, 28)), 0, .46, 0, .4), 22, .8, .02))


def backdrop(y=9.0, color=(30, 32, 38), light=(.75, .85, 1), power=260, at=(1.5, 3.2)):
    """a dark cloth behind the subject with one soft pool of light on it"""
    brick("Cloth", (0, y, 6), (60, .1, 30), material("Cloth", srgb(color), 0, .95, 0, .03))
    bpy.ops.object.light_add(type="SPOT", location=(at[0], y - 4, at[1] + 4.5))
    o = bpy.context.object
    o.rotation_euler = (Vector((at[0], y, at[1])) - o.location).to_track_quat("-Z", "Y").to_euler()
    o.data.energy, o.data.color, o.data.spot_size, o.data.spot_blend = power, light, math.radians(75), 1.0


def shoot(scene, name):
    scene.render.filepath = str(R.PLATES / ("%spicture_%s.png" % ("draft_" if R.DRAFT else "", name)))
    bpy.ops.render.render(write_still=True)


def pickup():
    s, m = scene_of(.6), common()
    floor = material("Floor", srgb((20, 21, 25)), 0, .55, 0, .3)
    brick("Floor", (0, 0, -.1), (60, 60, .2), floor)
    copper = grain(material("Wound", (.82, .36, .16), 1.0, .28), 40, .02)
    wirecoil = material("Coil wire", (.80, .30, .11), 1.0, .30)
    crystal = material("Crystal", srgb((120, 180, 220)), 0, .10, .8, .6)
    crystal.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = .45
    zs = 1.18
    # the string: a steel core with copper wire wound round it, really wound
    for x, near in ((-1.35, False), (0, True), (1.35, False)):
        r = .070
        rod("Core", (x, -6, zs), (x, 6, zs), r * .8, m["steel"], 24)
        pts, pitch = [], .040
        y0, y1 = (-3.6, 4.2)
        steps = 10
        turns = int((y1 - y0) / pitch)
        for k in range(turns * steps):
            a = k * math.tau / steps
            pts.append((x + r * math.cos(a), y0 + pitch * k / steps, zs + r * math.sin(a)))
        tube("Winding", pts, .021, copper, False, 2)
    # the bridge with a crystal in a steel seat under every string
    brick("Bridge", (0, 1.25, .26), (9, .95, .52), m["alu"], .05, 4)
    brick("Bridge groove", (0, .80, .30), (9, .06, .10), m["slot"])
    for x in (-1.35, 0, 1.35):
        brick("Seat", (x, 1.25, .56), (.86, .80, .12), m["black"], .03, 4)
        brick("Crystal", (x, 1.25, .84), (.62, .56, .46), crystal, .06, 5)
        brick("Saddle", (x, 1.25, 1.085), (.50, .14, .05), m["chrome"], .02, 4)
        for dx in (-.36, .36):
            screw((x + dx, 1.58, .62), .055, m["steel"], m["slot"])
    # the magnets, each in its coil
    for x in (-1.35, 0, 1.35):
        at = (x, -.95, 0)
        turned("Flange", at, [(.0, .62, 0), (.02, .64, 0), (.08, .64, 0), (.10, .62, 0)], m["black"])
        turned("Flange", at, [(.76, .62, 0), (.78, .64, 0), (.83, .64, 0), (.85, .62, 0), (.85, .2, 0)], m["black"])
        turned("Former", at, [(.08, .46, 0), (.78, .46, 0)], wirecoil)
        pts = []
        for k in range(17 * 40):
            a = k * math.tau / 40
            pts.append((at[0] + .535 * math.cos(a), at[1] + .535 * math.sin(a), .13 + .0385 * k / 40))
        tube("Turn", pts, .0205, wirecoil, False, 3)
        turned("Pole", at, [(.80, .20, 0), (.98, .20, 0), (1.01, .185, 0), (1.02, .15, 0), (1.02, .01, 0)], m["chrome"])
    area("Key", (-4, 3, 6), 330, (1, .97, .93), 3, 3, (0, 0, .6))
    area("Fill", (3, -6, 4), 90, (.85, .92, 1), 5, 3, (0, 0, .6))
    area("Rim", (5, 5, 3), 190, (.8, .9, 1), 2, 5, (0, 0, .6))
    camera(s, (2.9, -7.2, 7.6), (.08, .12, .62), 78, 0)
    for state in ("rest", "crystal", "magnet"):
        glow(crystal, (40, 150, 255), .5 if state == "crystal" else 0)
        glow(wirecoil, (255, 70, 6), .42 if state == "magnet" else 0)
        shoot(s, "pickup" if state == "rest" else "pickup_" + state)


def reed():
    s, m = scene_of(.55), common()
    board = walnut("Board", ((66, 38, 22), (94, 57, 33), (122, 78, 46)), .40, .3, .3, (.7, .13, 1), 1.3, 1.0, 8.0)
    brick("Board", (0, 0, -.1), (30, 30, .2), board)
    pad = grain(material("Pad", srgb((226, 214, 188)), 0, .85, 0, .1), 26, .3)
    leather = grain(material("Pad skin", srgb((120, 78, 48)), 0, .6, 0, .2), 30, .2)
    maple = walnut("Lever", ((150, 104, 62), (184, 136, 86), (206, 160, 108)), .5, .1, .3, (3, .3, 1), 0, 1.4, 2)
    spring = material("Reed steel", (.62, .63, .66), 1.0, .30)
    for x, tip in ((-1.75, -1.62), (0, -1.50), (1.75, -1.38)):
        z = 1.05
        # the reed, ground thinner in the middle, bent up a little at its tip, with a drop of solder
        bm = bmesh.new()
        rows = []
        for k in range(41):
            t = k / 40.0
            y = 1.9 + (tip - 1.9) * t
            w = .30 - .05 * t
            zz = z + .05 * t ** 2.2
            th = .028 - .012 * math.sin(math.pi * min(1, t * 1.2))
            rows.append([bm.verts.new((x + a * w, y, zz + b * th)) for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))])
        for p, q in zip(rows, rows[1:]):
            for i in range(4):
                bm.faces.new((p[i], p[(i + 1) % 4], q[(i + 1) % 4], q[i]))
        bm.faces.new(rows[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("Reed")
        bm.to_mesh(me)
        o = bpy.data.objects.new("Reed", me)
        s.collection.objects.link(o)
        R.finish(o, "Reed", spring, .008, 3)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(x, tip + .32, z + .075))
        o = bpy.context.object
        o.scale = (.17, .20, .055)
        for f in o.data.polygons:
            f.use_smooth = True
        o.data.materials.append(m["steel"])
        # the charged plate: brass, with a slot the reed swings through
        y0 = -.35
        for sx in (-1, 1):
            brick("Plate", (x + sx * .54, y0, z - .02), (.34, 1.05, .05), m["brass"], .015, 3)
            screw((x + sx * .56, y0 + .34, z), .075, m["steel"], m["slot"])
            rod("Post", (x + sx * .56, y0 + .34, 0), (x + sx * .56, y0 + .34, z - .04), .085, m["black"], 32)
        # the sticky pad on its lever
        brick("Lever", (x, tip - 1.45, .42), (.34, 3.4, .16), maple, .03, 4)
        turned("Pad", (x, tip + .22, .50), [(0, .26, 0), (.30, .26, 0), (.33, .24, 0), (.33, .01, 0)], pad)
        turned("Pad skin", (x, tip + .22, .83), [(0, .255, 0), (.07, .255, 0), (.09, .235, 0), (.09, .01, 0)], leather)
    # the clamp
    brick("Rail", (0, 2.5, .5), (9, 1.3, 1.0), m["black"], .04, 4)
    brick("Clamp", (0, 2.45, 1.20), (9, 1.05, .28), m["gold"], .08, 6)
    for x in (-1.75, 0, 1.75):
        for dx in (-.42, .42):
            screw((x + dx, 2.42, 1.34), .16, m["steel"], m["slot"])
    area("Key", (-4, 4, 6), 340, (1, .96, .90), 3, 3, (0, 0, .8))
    area("Fill", (2, -7, 4), 110, (.95, .97, 1), 6, 3, (0, 0, .6))
    area("Rim", (6, 3, 3), 180, (.85, .93, 1), 2, 5, (0, 0, .8))
    camera(s, (2.6, -7.0, 7.4), (.12, .22, .72), 73)
    shoot(s, "reed")


def pedals():
    s, m = scene_of(.7), common()
    wood = walnut("Stage", ((58, 38, 25), (76, 51, 34), (94, 66, 44)), .5, .1, .25, (.22, 1.3, 1), .4, .9, 9)
    wood.node_tree.nodes["Wave Texture"].bands_direction = "Y"
    for k in range(-6, 9):
        brick("Plank", (0, k * 1.0, -.1), (16, .985, .2), wood, .015, 2)
    # the foot unit: a covered box with aluminium edges, two slots, two chrome tongues
    brick("Box", (0, 1.9, .95), (4.3, 1.7, 1.9), m["tolex"], .06, 5)
    for x in (-2.13, 2.13):
        brick("Edge", (x, 1.06, .95), (.16, .16, 1.94), m["alu"], .05, 4)
    for z in (.06, 1.86):
        brick("Edge", (0, 1.06, z), (4.3, .16, .16), m["alu"], .05, 4)
    for x in (-2.12, 2.12):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=.21, location=(x, 1.06, 1.86))
        for f in bpy.context.object.data.polygons:
            f.use_smooth = True
        bpy.context.object.data.materials.append(m["chrome"])
    red = material("Red line", srgb((190, 30, 26)), 0, .4, .3)
    brick("Red line", (0, 1.04, 1.56), (3.7, .04, .05), red, .01, 2)
    rubber = material("Rubber", srgb((26, 26, 28)), 0, .7, 0, .25)
    for x, down in ((-.98, 0), (.98, 1)):
        brick("Slot", (x, 1.045, .74), (.74, .05, .66), m["slot"], .02, 2)
        brick("Slot rim", (x, 1.04, 1.09), (.86, .07, .06), m["alu"], .015, 2)
        ring = []                                         # the tongue seen from above: a neck that widens into a round paddle
        for t in range(13):
            u = t / 12.0
            ring.append((.24 + .22 * (3 * u * u - 2 * u ** 3), 1.2 - 1.75 * u))
        ring += [(.46 * math.cos(a), -.55 - .62 * math.sin(a)) for a in [math.pi / 2 * i / 12 for i in range(1, 13)]]
        out = ring + [(-a, b) for a, b in reversed(ring[:-1])]
        bm = bmesh.new()
        top = [bm.verts.new((a, b, .09)) for a, b in out]
        bot = [bm.verts.new((a, b, -.09)) for a, b in out]
        bm.faces.new(top)
        bm.faces.new(list(reversed(bot)))
        for i in range(len(out)):
            j = (i + 1) % len(out)
            bm.faces.new((top[i], bot[i], bot[j], top[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("Pedal")
        bm.to_mesh(me)
        o = bpy.data.objects.new("Pedal", me)
        s.collection.objects.link(o)
        R.finish(o, "Pedal", m["chrome"], .07, 6)
        for f in me.polygons:
            f.use_smooth = True
        o.location = (x, 0, .70 if not down else .56)
        o.rotation_euler = (math.radians(4 if not down else 15), 0, 0)
        for k in range(5):
            r = brick("Rib", (0, -.28 - .16 * k, .10), (.56 - .035 * k * k * .6, .075, .05), rubber, .02, 3)
            r.parent = o
    area("Key", (-4, -3, 7), 420, (1, .97, .92), 3, 3, (0, 0, .6))
    area("Sky", (0, 1, 7), 170, (.9, .95, 1), 7, 1.4, (0, -.4, .5))
    area("Rim", (6, 1, 3), 200, (.8, .9, 1), 1.5, 5, (0, 0, .6))
    backdrop(8)
    camera(s, (1.9, -8.4, 6.3), (0, .28, .70), 74)
    shoot(s, "pedals")


def amp():
    s, m = scene_of(.75), common()
    wood = walnut("Stage", ((58, 38, 25), (76, 51, 34), (94, 66, 44)), .5, .1, .25, (.22, 1.3, 1), .4, .9, 9)
    wood.node_tree.nodes["Wave Texture"].bands_direction = "Y"
    for k in range(-6, 12):
        brick("Plank", (0, k * 1.0, -.1), (22, .985, .2), wood, .015, 2)
    W2, D, H = 5.2, 2.2, 4.5
    cx = -.55
    brick("Cabinet", (cx, D / 2 + .16, H / 2), (W2, D, H), m["tolex"], .14, 8)
    cloth = material("Grille cloth", srgb((150, 152, 156)), .2, .6)              # silver threads, woven
    nt = cloth.node_tree
    geo, mp = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMapping")
    a, b, mul, ramp = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeValToRGB")
    a.bands_direction, b.bands_direction = "X", "Z"
    a.inputs["Scale"].default_value = b.inputs["Scale"].default_value = 4.6
    mul.operation = "MULTIPLY"
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*srgb((30, 31, 35)), 1), (*srgb((186, 188, 192)), 1)
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .05, .75
    nt.links.new(geo.outputs["Position"], a.inputs["Vector"])
    nt.links.new(geo.outputs["Position"], b.inputs["Vector"])
    nt.links.new(a.outputs["Fac"], mul.inputs[0])
    nt.links.new(b.outputs["Fac"], mul.inputs[1])
    nt.links.new(mul.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    gw, gh, gz = W2 - .5, 2.72, 1.64
    brick("Baffle", (cx, .15, gz), (gw, .06, gh), cloth, .01, 2)
    for x in (cx - gw / 2, cx + gw / 2):
        brick("Trim", (x, .12, gz), (.09, .12, gh + .09), m["alu"], .03, 4)
    for z in (gz - gh / 2, gz + gh / 2):
        brick("Trim", (cx, .12, z), (gw + .09, .12, .09), m["alu"], .03, 4)
    # the control panel: striped aluminium, black knobs, one red jewel that is on
    pz, tilt = 3.72, math.radians(-14)
    pan = brick("Control panel", (cx, .10, pz), (gw + .05, .08, .92), m["alu"], .02, 3, (tilt, 0, 0))
    face = lambda x, z, d=0: Vector((x, .10, pz)) + Matrix.Rotation(tilt, 3, "X") @ Vector((0, -.04 - d, z))
    for k in range(4):
        o = brick("Stripe", face(cx, -.33 + .22 * k), (gw - .02, .012, .10), m["chrome"], 0, 1, (tilt, 0, 0))
    turn = Matrix.Rotation(tilt, 3, "X") @ Matrix.Rotation(math.pi / 2, 3, "X")
    line = material("Pointer", srgb((240, 236, 226)), 0, .5)
    for k in range(5):
        x = cx - 1.72 + .74 * k
        o = turned("Knob", (0, 0, 0), [(0, .24, 0), (.03, .25, 0), (.07, .25, 0), (.09, .205, 0), (.26, .185, 1), (.28, .17, 0), (.285, .01, 0)], m["black"], 120, 24, .05)
        o.matrix_world = Matrix.Translation(face(x, -.02)) @ turn.to_4x4()
        c = turned("Cap", (0, 0, 0), [(.284, .13, 0), (.292, .125, 0), (.292, .01, 0)], m["chrome"], 64)
        c.matrix_world = o.matrix_world
        ang = (-.9, .2, .7, -.3, 1.3)[k]
        p = brick("Pointer", (0, 0, 0), (.035, .11, .02), line, .005, 2)
        p.matrix_world = o.matrix_world @ Matrix.Rotation(-ang, 4, "Z") @ Matrix.Translation((0, .15, .283))
    jewel = glow(material("Jewel", srgb((200, 24, 16)), 0, .1, 1.0), (255, 24, 8), .8)
    jr = turned("Jewel ring", (0, 0, 0), [(0, .14, 0), (.05, .14, 0), (.07, .12, 0), (.05, .10, 0)], m["chrome"], 48)
    jm = turned("Jewel", (0, 0, 0), [(0, .10, 0), (.06, .10, 0), (.12, .06, 0), (.13, .01, 0)], jewel, 10)
    for f in jm.data.polygons:
        f.use_smooth = False
    jr.matrix_world = jm.matrix_world = Matrix.Translation(face(cx + 1.98, -.02)) @ turn.to_4x4()
    # chrome corners and a handle
    for x in (cx - W2 / 2 + .10, cx + W2 / 2 - .10):
        for z in (.12, H - .12):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=.25, location=(x, .28, z))
            for f in bpy.context.object.data.polygons:
                f.use_smooth = True
            bpy.context.object.data.materials.append(m["chrome"])
    tube("Handle", [(cx - .85 + 1.7 * t, 1.2, H + .28 * math.sin(math.pi * t) ** .45) for t in [k / 30 for k in range(31)]], .075, m["black"], False, 6)
    area("Key", (-5, -6, 8), 760, (1, .97, .92), 3, 3, (0, 0, 2))
    area("Fill", (4, -7, 3), 160, (.9, .95, 1), 4, 4, (0, 0, 2))
    area("Rim", (7, 3, 5), 420, (.75, .88, 1), 2, 5, (0, 1, 2.4))
    backdrop(12, power=500, at=(3.5, 3))
    camera(s, (4.6, -12.5, 5.6), (.62, .5, 2.42), 81)
    shoot(s, "amp")


def lamp():
    s, m = scene_of(.6, (.05, .055, .07), .5), common()
    floor = material("Floor", srgb((30, 31, 35)), .3, .42, 0, .3)
    brick("Floor", (0, 0, -.1), (60, 60, .2), floor)
    turned("Can", (0, 0, 0), [(0, 1.62, 0), (.10, 1.62, 0), (.14, 1.58, 0), (.14, 1.40, 0), (.08, 1.36, 0), (.08, .01, 0)], m["alu"])
    turned("Socket", (0, 0, .08), [(0, .46, 0), (.08, .46, 0), (.10, .40, 0), (.16, .36, 0), (.52, .36, 0), (.56, .33, 0), (.56, .01, 0)], m["brass"], 120)
    glass = material("Bulb glass", (1, 1, 1), 0, .0)
    q = glass.node_tree.nodes["Principled BSDF"]
    q.inputs["Transmission Weight"].default_value, q.inputs["IOR"].default_value = 1, 1.12
    prof = [(0, .24), (.18, .25), (.36, .34), (.56, .49), (.80, .60), (1.02, .62), (1.24, .55), (1.42, .40), (1.53, .22), (1.57, .06), (1.575, .004)]
    fine = []
    for (z0, r0), (z1, r1) in zip(prof, prof[1:]):
        fine += [(z0 + (z1 - z0) * k / 4, r0 + (r1 - r0) * k / 4, 0) for k in range(4)]
    b = turned("Bulb", (0, 0, .60), fine + [(1.575, .004, 0)], glass, 96)
    mod = b.modifiers.new("Smooth", "SUBSURF")
    mod.levels = mod.render_levels = 2
    fil = glow(material("Filament", (1, .6, .2)), (255, 160, 66), 16)
    for x in (-.17, .17):
        rod("Lead", (x * .5, 0, .62), (x, 0, 1.52), .014, m["steel"], 12)
    pts = []
    for k in range(241):
        t = k / 240
        a = t * math.tau * 15
        pts.append((-.17 + .34 * t, .035 * math.cos(a), 1.52 + .10 * math.sin(math.pi * t) + .035 * math.sin(a)))
    tube("Filament", pts, .010, fil, False, 3)
    # four light cells on posts, looking at the bulb: a pale disc with a dark meander
    ceramic = material("Cell", srgb((224, 206, 168)), 0, .35, .4)
    track = material("Track", srgb((132, 40, 22)), 0, .5)
    for a in (-32, 78, 146, 212):
        r = math.radians(a)
        at = Vector((1.62 * math.cos(r), 1.62 * math.sin(r), 1.42))
        face = Matrix.Translation(at) @ (Vector((0, 0, 1.42)) - at).to_track_quat("Z", "Y").to_matrix().to_4x4()
        o = turned("Cell", (0, 0, 0), [(-.10, .40, 0), (-.08, .42, 0), (.04, .42, 0), (.06, .40, 0), (.06, .01, 0)], ceramic, 72)
        o.matrix_world = face
        pts = []
        for k in range(8):
            y = -.27 + .077 * k
            w = math.sqrt(max(.0, .33 ** 2 - y * y))
            pts += [(-w, y, .064), (w, y, .064)] if k % 2 == 0 else [(w, y, .064), (-w, y, .064)]
        t = tube("Track", pts, .017, track, False, 3)
        t.matrix_world = face
        for dx in (-.14, .14):
            f = face @ Vector((dx, 0, -.1))
            rod("Leg", (f.x, f.y, .1), (f.x, f.y, f.z), .022, m["steel"], 12)
    bpy.ops.object.light_add(type="POINT", location=(0, 0, 1.56))
    bpy.context.object.data.energy, bpy.context.object.data.color, bpy.context.object.data.shadow_soft_size = 70, (1, .70, .38), .12
    area("Key", (-4, -2, 7), 150, (.85, .92, 1), 3, 3, (0, 0, .8))
    area("Rim", (4, 5, 4), 190, (.7, .85, 1), 2, 4, (0, 0, 1))
    camera(s, (1.1, -8.2, 5.6), (0, .02, 1.12), 78)
    shoot(s, "lamp")


def stage():
    s, m = scene_of(1.1, (.03, .035, .05), .5), common()
    wood = walnut("Stage", ((52, 35, 23), (64, 43, 28), (76, 52, 35)), .55, .05, .3, (.25, 1.8, 1), .4, .9, 9)
    wood.node_tree.nodes["Wave Texture"].bands_direction = "Y"
    for k in range(-9, 12):
        brick("Plank", (0, k * .55, -.1), (24, .540, .2), wood, .01, 2)
    white, blackkey = material("White key", srgb((240, 236, 224)), 0, .25, .4), material("Black key", srgb((12, 12, 13)), 0, .25, .4)
    z0, wd = 1.42, 3.6                                              # the case's underside, its width
    front, keys_y = -.66, -1.16                                     # the harp box's front; the keybed's front edge
    wing = [(-wd / 2, front), (wd / 2, front), (wd / 2, .10)]       # the case from above: straight on the bass side
    wing += [(wd / 2 - 1.9 * (3 * t * t - 2 * t ** 3) - .15 * t, .10 + 1.55 * t) for t in [k / 14 for k in range(1, 15)]] + [(-wd / 2 + .15, 1.65), (-wd / 2, 1.50)]

    def plate(name, pts, z, h, mat, bevel):
        bm = bmesh.new()
        top = [bm.verts.new((x, y, z)) for x, y in pts]
        bot = [bm.verts.new((x, y, z - h)) for x, y in pts]
        bm.faces.new(top)
        bm.faces.new(list(reversed(bot)))
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((top[i], bot[i], bot[j], top[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        o = bpy.data.objects.new(name, me)
        s.collection.objects.link(o)
        return R.finish(o, name, mat, bevel, 3)

    grow = lambda q: [(x * (1 + q / (wd / 2)), y + (q if y > 1 else -q if y < 0 else q * .6)) for x, y in wing]
    band = glow(material("Band", (.90, .91, .92), 1.0, .34), (225, 230, 236), .16)
    m["tolex"] = pebbles(material("Fine covering", srgb((20, 20, 22)), 0, .50, 0, .35), 46, .5, .010)
    # the lower half with the keys, the band where the halves meet, the harp box, its lid
    plate("Lower case", wing, z0 + .34, .34, m["tolex"], .02)
    brick("Keybed", (0, (front + keys_y) / 2, z0 + .13), (wd, front - keys_y, .26), m["tolex"], .025, 4)
    plate("Band", grow(.022), z0 + .455, .10, band, .012)
    plate("Harp box", wing, z0 + 1.00, .56, m["tolex"], .025)
    plate("Lid", grow(.012), z0 + 1.07, .06, m["tolex"], .02)
    # 88 keys
    half = wd / 2 - .15
    kw = 2 * half / 52
    brick("Key bottom", (0, (front + keys_y) / 2, z0 + .27), (2 * half, front - keys_y - .04, .03), m["slot"])
    brick("Felt", (0, front - .02, z0 + .345), (2 * half, .04, .05), material("Felt", srgb((150, 20, 26)), 0, .95, 0, .05))
    for k in range(52):
        x = -half + kw * (k + .5)
        brick("Key", (x, (front + keys_y) / 2 - .01, z0 + .31), (kw * .93, front - keys_y - .06, .06), white, .006, 2)
        if k % 7 in (0, 2, 3, 5, 6) and k + 1 < 52:
            brick("Sharp", (x + kw / 2, front - .17, z0 + .36), (kw * .56, .28, .07), blackkey, .008, 2)
    for x in (-wd / 2 + .075, wd / 2 - .075):
        brick("Cheek", (x, (front + keys_y) / 2, z0 + .32), (.15, front - keys_y, .17), m["black"], .03, 4)
    # the front: a smooth panel let in at the left with its small knobs, the name in the middle
    fy = front - .004
    brick("Panel", (-1.12, fy, z0 + .76), (1.02, .02, .26), m["black"], .006, 2)
    brick("Panel face", (-1.12, fy - .011, z0 + .76), (.97, .004, .21), m["slot"])
    cap = material("Cap", srgb((206, 204, 196)), .3, .35)
    for k, x in enumerate((-1.52, -1.38, -1.27, -1.16, -1.05, -.90, -.79, -.70)):
        if k in (0, 5):
            brick("Switch", (x, fy - .03, z0 + .76), (.05, .03, .07), cap, .006, 2)
        else:
            rod("Knob", (x, fy - .01, z0 + .76), (x, fy - .07, z0 + .76), .036, m["black"], 24)
            rod("Knob cap", (x, fy - .07, z0 + .76), (x, fy - .078, z0 + .76), .024, cap, 24)
    cu = bpy.data.curves.new("Name", "FONT")
    cu.body, cu.size, cu.space_character, cu.align_x, cu.align_y, cu.extrude = "ROADCASEZ", .150, 1.55, "CENTER", "CENTER", .002
    cu.font = bpy.data.fonts.load(str(R.TOOLS / "fonts/BarlowSemiCondensed-SemiBold.ttf"))
    o = bpy.data.objects.new("Name", cu)
    o.location, o.rotation_euler = (.22, front - .010, z0 + .62), (math.pi / 2, 0, 0)
    s.collection.objects.link(o)
    cu.materials.append(glow(material("Name", srgb((240, 240, 236)), 0, .5), (255, 255, 250), .25))
    # the treble side: a handle in its dish, the mains plate, a draw latch over the band at both ends of the front
    sx = wd / 2
    brick("Handle dish", (sx, -.22, z0 + .74), (.02, .44, .22), m["black"], .008, 2)
    brick("Handle hole", (sx + .010, -.22, z0 + .74), (.004, .38, .16), m["slot"])
    brick("Handle", (sx + .025, -.22, z0 + .75), (.03, .30, .06), m["black"], .012, 3)
    brick("Mains plate", (sx, .06, z0 + .80), (.02, .11, .11), m["alu"], .004, 2)
    brick("Rating plate", (sx, .06, z0 + .64), (.02, .11, .08), m["alu"], .004, 2)
    for x in (-sx - .012, sx + .012):
        brick("Latch", (x, front + .10, z0 + .50), (.045, .075, .34), m["chrome"], .012, 3)
        brick("Latch lever", (x * 1.012, front + .10, z0 + .56), (.03, .05, .18), m["chrome"], .010, 3)
    # four splayed chrome legs, each pair braced to the middle, and the foot unit on its rod
    for sx in (-1, 1):
        for sy, y0 in ((-1, -.86), (1, 1.05)):
            x = sx * (1.38 if sy < 0 else (1.30 if sx < 0 else .55))
            foot = (x + sx * .30, y0 + sy * .16, 0)
            rod("Leg", (x, y0, z0), foot, .042, m["chrome"], 24)
            turned("Foot", foot, [(0, .070, 0), (.06, .070, 0), (.08, .05, 0), (.08, .01, 0)], m["black"], 32)
            mid = Vector((x, y0, z0)).lerp(Vector(foot), .62)
            rod("Brace", mid, (sx * .30, y0, z0), .016, m["chrome"], 12)
    brick("Foot unit", (.10, -.62, .10), (.42, .30, .20), m["tolex"], .03, 4)
    brick("Pedal", (.10, -.86, .10), (.15, .30, .04), m["chrome"], .018, 4, (math.radians(8), 0, 0))
    rod("Pedal rod", (.10, -.58, .2), (.10, -.58, z0), .014, m["chrome"], 12)
    # light: one warm spot from above, blue from the left, copper from the right
    bpy.ops.object.light_add(type="SPOT", location=(-1.2, -3.2, 8.6))
    o = bpy.context.object
    o.rotation_euler = (Vector((0, .1, .9)) - o.location).to_track_quat("-Z", "Y").to_euler()
    o.data.energy, o.data.color, o.data.spot_size, o.data.spot_blend, o.data.shadow_soft_size = 2300, (1, .93, .82), math.radians(36), .45, .25
    area("Blue", (-6, 3, 4.5), 330, (.25, .60, 1), 1.5, 4, (0, .3, 1.6))
    area("Copper", (6, 3.4, 4), 260, (1, .50, .22), 1.5, 4, (0, .3, 1.6))
    area("Front", (1.5, -8, 4.5), 210, (1, .97, .95), 5, 3, (0, 0, 1.7))
    area("Side", (7, -2.5, 3.6), 120, (1, .93, .86), 3, 3, (1.8, 0, 1.8))
    backdrop(5.6, (26, 28, 36), (.45, .62, 1), 420, (-.4, 3.4))
    camera(s, (6.0, -9.6, 4.5), (-.04, .02, 1.16), 88)
    shoot(s, "stage")


if __name__ == "__main__":
    R.PLATES.mkdir(parents=True, exist_ok=True)
    random.seed(4)
    names = [b for a, b in zip(R.ARGS, R.ARGS[1:]) if a == "--only"] or ["pickup", "reed", "pedals", "amp", "lamp", "stage"]
    for name in names:
        print("Rendering picture:", name, flush=True)
        globals()[name]()
