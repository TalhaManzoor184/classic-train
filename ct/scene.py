"""Build the Blender scene for one episode. Requires bpy."""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector

from . import config as C
from .track import GAUGE, RAIL_TOP, Track

# ---------------------------------------------------------------- materials

_mats = {}


def mat(name, color, rough=0.6, metal=0.0, emit=0.0, noise=0.0):
    key = (name, tuple(color), rough, metal, emit, noise)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    if noise:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 40.0
        tex.inputs["Detail"].default_value = 6.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        c0 = [max(0, c * (1 - noise)) for c in color]
        c1 = [min(1, c * (1 + noise)) for c in color]
        ramp.color_ramp.elements[0].color = (*c0, 1)
        ramp.color_ramp.elements[1].color = (*c1, 1)
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    _mats[key] = m
    return m


# ---------------------------------------------------------------- helpers

def new_obj(name, verts, faces, material, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


class Builder:
    """Accumulate boxes/cylinders per material into one mesh per material."""

    def __init__(self, name):
        self.name = name
        self.parts = {}  # material -> bmesh

    def _bm(self, m):
        if m not in self.parts:
            self.parts[m] = bmesh.new()
        return self.parts[m]

    def box(self, m, cx, cy, cz, sx, sy, sz):
        bm = self._bm(m)
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r["verts"]:
            v.co.x = v.co.x * sx + cx
            v.co.y = v.co.y * sy + cy
            v.co.z = v.co.z * sz + cz

    def cyl(self, m, cx, cy, cz, radius, depth, axis="X", segs=16):
        bm = self._bm(m)
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=radius,
                                  radius2=radius, depth=depth)
        rot = {"X": Euler((0, math.pi / 2, 0)), "Y": Euler((math.pi / 2, 0, 0)), "Z": Euler((0, 0, 0))}[axis]
        for v in r["verts"]:
            v.co.rotate(rot)
            v.co += Vector((cx, cy, cz))

    def roof(self, m, cy, length, width, z0, rise, segs=10):
        """Half-cylinder style curved roof along Y."""
        bm = self._bm(m)
        prof = []
        for i in range(segs + 1):
            a = math.pi * i / segs
            prof.append((-math.cos(a) * width / 2, z0 + math.sin(a) * rise))
        vs = []
        for yy in (cy - length / 2, cy + length / 2):
            vs.append([bm.verts.new((px, yy, pz)) for px, pz in prof])
        for i in range(segs):
            bm.faces.new((vs[0][i], vs[0][i + 1], vs[1][i + 1], vs[1][i]))
        bm.faces.new(vs[0][::-1])
        bm.faces.new(vs[1])

    def build(self, parent=None):
        root = bpy.data.objects.new(self.name, None)
        bpy.context.scene.collection.objects.link(root)
        for m, bm in self.parts.items():
            me = bpy.data.meshes.new(self.name + "_" + m.name)
            bm.to_mesh(me)
            bm.free()
            me.materials.append(m)
            ob = bpy.data.objects.new(me.name, me)
            bpy.context.scene.collection.objects.link(ob)
            ob.parent = root
        return root


# ---------------------------------------------------------------- vehicles

M_DARK = None


def bogies(b, length, wheel_m, frame_m):
    for by in (-length / 2 + 2.6, length / 2 - 2.6):
        b.box(frame_m, 0, by, 0.62, 2.0, 2.9, 0.35)
        for wy in (by - 1.1, by + 1.1):
            for wx in (-GAUGE, GAUGE):
                b.cyl(wheel_m, wx, wy, 0.46, 0.46, 0.14, "X", 18)


def build_coach(name, length, livery, idx):
    body_c, stripe_c, roof_c = C.LIVERIES[livery]
    body = mat("coach_" + livery, body_c, 0.45)
    stripe = mat("stripe_" + livery, stripe_c, 0.5)
    roof = mat("roof_" + livery, roof_c, 0.7, 0.3)
    glass = mat("glass", (0.02, 0.03, 0.04), 0.1, 0.0)
    dark = mat("under", (0.04, 0.04, 0.04), 0.8)
    wheel = mat("wheel", (0.25, 0.25, 0.25), 0.35, 0.9)
    b = Builder(name)
    w = 3.1
    b.box(body, 0, 0, 2.45, w, length, 2.5)          # body 1.2..3.7
    b.box(dark, 0, 0, 1.05, w - 0.3, length - 1.0, 0.4)
    b.roof(roof, 0, length, w, 3.7, 0.45)
    b.box(stripe, 0, 0, 3.15, w + 0.02, length + 0.01, 0.22)
    b.box(stripe, 0, 0, 1.55, w + 0.02, length + 0.01, 0.12)
    # windows
    n = int((length - 4) / 1.5)
    for i in range(n):
        wy = -length / 2 + 2.6 + i * 1.5
        b.box(glass, 0, wy, 2.55, w + 0.04, 0.95, 0.75)
    # doors at ends
    for dy in (-length / 2 + 1.0, length / 2 - 1.0):
        b.box(stripe, 0, dy, 2.2, w + 0.03, 0.9, 1.9)
        b.box(glass, 0, dy, 2.7, w + 0.05, 0.4, 0.5)
    # gangway
    for gy in (-length / 2 - 0.25, length / 2 + 0.25):
        b.box(dark, 0, gy, 2.4, 1.4, 0.5, 2.4)
    bogies(b, length, wheel, dark)
    return b.build()


def build_loco(name, length, loco):
    body_c, stripe_c, kind = C.LOCOS[loco]
    body = mat("loco_" + loco, body_c, 0.4)
    stripe = mat("lstripe_" + loco, stripe_c, 0.45)
    glass = mat("glass", (0.02, 0.03, 0.04), 0.1)
    dark = mat("under", (0.04, 0.04, 0.04), 0.8)
    wheel = mat("wheel", (0.25, 0.25, 0.25), 0.35, 0.9)
    lamp = mat("lamp", (1.0, 0.92, 0.7), 0.2, emit=25.0)
    b = Builder(name)
    front = length / 2
    if kind == "steam":
        red = mat("steam_red", (0.6, 0.05, 0.03), 0.5)
        brass = mat("brass", (0.8, 0.6, 0.2), 0.3, 1.0)
        b.box(dark, 0, 0, 1.15, 2.6, length, 0.5)
        b.cyl(body, 0, 1.8, 2.5, 1.05, length - 5.5, "Y", 24)      # boiler
        b.cyl(dark, 0, front - 1.0, 2.5, 1.08, 0.3, "Y", 24)
        b.cyl(body, 0, front - 2.5, 4.0, 0.35, 1.2, "Z", 16)        # chimney
        b.cyl(body, 0, front - 2.5, 4.65, 0.5, 0.25, "Z", 16)
        b.cyl(brass, 0, 1.5, 3.7, 0.4, 0.6, "Z", 16)                # dome
        b.box(body, 0, -length / 2 + 2.3, 2.8, 3.0, 3.8, 2.9)       # cab
        b.box(red, 0, -length / 2 + 2.3, 4.35, 3.2, 4.2, 0.2)
        b.box(glass, 0, -length / 2 + 2.3, 3.3, 3.04, 1.2, 0.9)
        b.box(red, 0, front - 0.3, 1.0, 2.9, 0.4, 0.6)              # buffer beam
        b.cyl(lamp, 0, front - 0.85, 3.25, 0.22, 0.2, "Y", 16)
        for i, wy in enumerate((-1.5, 0.6, 2.7)):
            for wx in (-GAUGE, GAUGE):
                b.cyl(red, wx, wy, 0.8, 0.8, 0.16, "X", 24)
        for wy in (front - 2.0, front - 3.2):
            for wx in (-GAUGE, GAUGE):
                b.cyl(wheel, wx, wy, 0.42, 0.42, 0.14, "X", 18)
        b.box(brass, 0, 0.6, 0.85, 3.3, 4.4, 0.08)                  # side rods
    else:
        w = 3.15
        b.box(body, 0, 0, 2.6, w, length - 1.2, 2.8)               # 1.2..4.0
        b.box(dark, 0, 0, 1.0, w - 0.2, length - 0.4, 0.4)
        b.box(stripe, 0, 0, 2.0, w + 0.02, length - 1.18, 0.35)
        b.box(stripe, 0, 0, 3.4, w + 0.02, length - 1.18, 0.12)
        for s in (1, -1):
            cy = s * (length / 2 - 1.6)
            b.box(body, 0, cy + s * 0.9, 2.6, w, 1.2, 2.8)          # cab nose
            b.box(glass, 0, cy + s * 1.52, 3.25, w - 0.5, 0.05, 0.9)
            b.box(glass, 0, cy, 3.2, w + 0.04, 1.0, 0.8)
            b.box(stripe, 0, cy + s * 1.52, 2.0, w - 0.1, 0.06, 0.6)
            b.cyl(lamp, 0, cy + s * 1.5, 4.0, 0.2, 0.15, "Y", 16)
            for lx in (-1.1, 1.1):
                b.cyl(lamp, lx, cy + s * 1.5, 1.6, 0.12, 0.12, "Y", 12)
        b.roof(body, 0, length - 1.2, w, 4.0, 0.25)
        if kind == "electric":
            metal = mat("panto", (0.3, 0.3, 0.3), 0.3, 1.0)
            for py in (-length / 2 + 4, length / 2 - 4):
                b.box(metal, 0, py, 4.55, 1.6, 0.08, 0.06)
                b.box(metal, 0, py, 5.2, 1.8, 0.15, 0.05)
                b.box(metal, 0, py - 0.5, 4.9, 0.06, 1.1, 0.06)
        else:
            for ry in (-2, 0, 2):
                b.box(dark, 0, ry, 4.3, 1.4, 1.2, 0.2)
        bogies(b, length, wheel, dark)
    return b.build()


# ---------------------------------------------------------------- world

def build_track(tr, env):
    ys, zs, xs = tr.y, tr.z, tr.x
    n = len(ys)
    ballast = mat("ballast", (0.20, 0.17, 0.14), 0.95, noise=0.45)
    # embankment strip
    verts, faces = [], []
    for i in range(n):
        y, z, x = ys[i], zs[i], xs[i]
        h = z - tr.ground
        verts += [(x - 2.0 - h * 1.0, y, tr.ground - 0.05), (x - 1.8, y, z - 0.05),
                  (x + 1.8, y, z - 0.05), (x + 2.0 + h * 1.0, y, tr.ground - 0.05)]
        if i:
            a, b = 4 * (i - 1), 4 * i
            for k in range(3):
                faces.append((a + k, a + k + 1, b + k + 1, b + k))
    new_obj("embankment", verts, faces, ballast)

    # sleepers (one mesh)
    wood = mat("sleeper", (0.42, 0.40, 0.38), 0.9, noise=0.3)
    verts, faces = [], []
    sx, sy, sz = 1.35, 0.13, 0.09
    for yy in np.arange(ys[0], ys[-1], 0.62):
        z, x = tr.zx(yy)
        z1, _ = tr.zx(yy + 0.5)
        pitch = math.atan2(z1 - z, 0.5)
        base = len(verts)
        for dx, dy, dz in [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
                           (-sx, -sy, 0), (sx, -sy, 0), (sx, sy, 0), (-sx, sy, 0)]:
            yr = dy * math.cos(pitch) - dz * math.sin(pitch)
            zr = dy * math.sin(pitch) + dz * math.cos(pitch)
            verts.append((x + dx, yy + yr, z + zr))
        for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
            faces.append(tuple(base + k for k in f))
    new_obj("sleepers", verts, faces, wood)

    # rails (box section swept along track)
    steel = mat("rail", (0.55, 0.52, 0.5), 0.25, 1.0)
    for side in (-1, 1):
        verts, faces = [], []
        for i in range(0, n):
            y, z, x = ys[i], zs[i], xs[i]
            cx = x + side * GAUGE
            for dx, dz in [(-0.04, 0.0), (0.04, 0.0), (0.04, RAIL_TOP), (-0.04, RAIL_TOP)]:
                verts.append((cx + dx, y, z + dz))
            if i:
                a, b = 4 * (i - 1), 4 * i
                for k in range(4):
                    k2 = (k + 1) % 4
                    faces.append((a + k, a + k2, b + k2, b + k))
        new_obj(f"rail{side}", verts, faces, steel)


def build_ground(tr, env_name):
    gc, density, sun_el, sky = C.ENVIRONMENTS[env_name]
    g = mat("ground", gc, 0.95, noise=0.6)
    s = 900
    new_obj("ground", [(-s, -s + 150, tr.ground - 0.06), (s, -s + 150, tr.ground - 0.06),
                       (s, s + 150, tr.ground - 0.06), (-s, s + 150, tr.ground - 0.06)],
            [(0, 1, 2, 3)], g)


def build_trees(tr, cfg):
    gc, density, _, _ = C.ENVIRONMENTS[cfg["env"]]
    r = random.Random(cfg["tree_seed"])
    leaf_c = (0.05, 0.22, 0.04) if cfg["env"] != "autumn" else (0.55, 0.25, 0.04)
    if cfg["env"] == "desert":
        leaf_c = (0.20, 0.28, 0.08)
    leaf = mat("leaf", leaf_c, 0.8, noise=0.3)
    bark = mat("bark", (0.18, 0.11, 0.06), 0.9)
    tb = Builder("tree")
    tb.cyl(bark, 0, 0, 1.2, 0.25, 2.4, "Z", 7)
    bm = tb._bm(leaf)
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=2.2)
    for v in bm.verts:
        v.co.z = v.co.z * 1.25 + 4.2
    proto = tb.build()
    protos = list(proto.children)
    for p in protos:
        p.hide_render = True
        p.hide_viewport = True
    count = int(260 * density)
    for i in range(count):
        side = r.choice((-1, 1))
        # keep the left side clear near the side-tracking camera
        x = r.uniform(22, 80) if side > 0 else -r.uniform(40, 120)
        y = r.uniform(-150, 560)
        sc = r.uniform(0.7, 1.4)
        for p in protos:
            ob = bpy.data.objects.new("t", p.data)
            ob.location = (x, y, tr.ground)
            ob.scale = (sc, sc, sc * r.uniform(0.85, 1.25))
            ob.rotation_euler.z = r.uniform(0, 6.28)
            bpy.context.scene.collection.objects.link(ob)
    # far tree line
    for i in range(int(120 * density) + 20):
        for p in protos:
            ob = bpy.data.objects.new("tf", p.data)
            ob.location = (r.uniform(-400, 400), r.uniform(600, 700), tr.ground)
            sc = r.uniform(1.5, 3.0)
            ob.scale = (sc, sc, sc)
            bpy.context.scene.collection.objects.link(ob)


def build_poles(tr):
    metal = mat("pole", (0.45, 0.45, 0.47), 0.4, 0.8)
    pb = Builder("pole")
    pb.box(metal, 0, 0, 3.5, 0.25, 0.25, 7.0)
    pb.box(metal, 1.6, 0, 6.6, 3.4, 0.12, 0.12)
    proto = pb.build()
    parts = list(proto.children)
    for p in parts:
        p.hide_render = True
        p.hide_viewport = True
    for yy in np.arange(-200, 560, 45.0):
        z, x = tr.zx(yy)
        for p in parts:
            ob = bpy.data.objects.new("p", p.data)
            ob.location = (x - 3.6, yy, tr.ground)
            ob.scale.z = (z - tr.ground + 7.0) / 7.0
            bpy.context.scene.collection.objects.link(ob)


def build_world(env_name):
    gc, density, sun_el, sky_strength = C.ENVIRONMENTS[env_name]
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    for t in ("NISHITA", "SINGLE_SCATTERING", "MULTIPLE_SCATTERING", "HOSEK_WILKIE"):
        try:
            sky.sky_type = t
            break
        except TypeError:
            continue
    for attr, val in (("sun_disc", False), ("sun_elevation", math.radians(sun_el)),
                      ("sun_rotation", math.radians(200)), ("altitude", 100.0)):
        if hasattr(sky, attr):
            try:
                setattr(sky, attr, val)
            except Exception:
                pass
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.22 * sky_strength
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 4.0 * sky_strength
    sun.angle = math.radians(1.5)
    if sun_el < 15:
        sun.color = (1.0, 0.62, 0.35)
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = Euler((math.radians(90 - sun_el), 0, math.radians(200 + 180)))
    sc.collection.objects.link(so)


# ---------------------------------------------------------------- animation

def place(ob, tr, yc, half):
    zf, xf = tr.zx(yc + half)
    zr, xr = tr.zx(yc - half)
    zc = (zf + zr) / 2 + RAIL_TOP
    xc = (xf + xr) / 2
    pitch = math.atan2(zf - zr, 2 * half)
    yaw = -math.atan2(xf - xr, 2 * half)
    # slight lean for drama on bumpy sections
    roll = 0.25 * math.atan2(xf - xr, 2 * half)
    ob.location = (xc, yc, zc)
    ob.rotation_euler = Euler((pitch, roll, yaw), "XYZ")


def front_pos(cfg, t):
    # gentle slow-down mid-way then speed up, keeps it interesting
    v = cfg["speed"]
    return v * t - 0.6 * math.sin(t * 0.5)


def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def animate(cfg, tr, vehicles, cam):
    sc = bpy.context.scene
    fps = C.FPS
    for f in range(1, C.FRAMES + 1):
        t = (f - 1) / fps
        s = front_pos(cfg, t)
        for ob, off, length in vehicles:
            place(ob, tr, s - off - length / 2, length / 2 - 2.6)
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("rotation_euler", frame=f)
        # camera: three shots
        if t < 6.0:
            zc, xc = tr.zx(s + 16)
            cy = s + 15 + 0.6 * t
            zc, xc = tr.zx(cy)
            cam.location = (xc + 2.7, cy, max(zc, 1.0) + 3.2)
            look_at(cam, (0, s - 8, tr.zx(s - 8)[0] + 1.6))
            cam.data.lens = 22
        elif t < 12.0:
            mid = s - 45
            cam.location = (-20, mid + 6, 4.5)
            look_at(cam, (0, mid, 3.4))
            cam.data.lens = 17
        else:
            s12 = front_pos(cfg, 12.0)
            py = s12 + 58
            pz, px = tr.zx(py)
            cam.location = (px + 3.0, py, pz + 2.4)
            look_at(cam, (px - 0.4, py - 40, pz + 1.6))
            cam.data.lens = 26
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cam.data.keyframe_insert("lens", frame=f)


def build(cfg, res=(720, 1280), samples=12):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    sc = bpy.context.scene
    tr = Track(cfg)
    build_world(cfg["env"])
    build_ground(tr, cfg["env"])
    build_track(tr, cfg["env"])
    build_trees(tr, cfg)
    if C.LOCOS[cfg["loco"]][2] == "electric":
        build_poles(tr)

    vehicles = []
    off = 0.0
    loco_len = 15.0 if C.LOCOS[cfg["loco"]][2] == "steam" else 18.0
    vehicles.append((build_loco("loco", loco_len, cfg["loco"]), off, loco_len))
    off += loco_len + 1.0
    for i in range(cfg["n_coaches"]):
        L = 16.0
        vehicles.append((build_coach(f"coach{i}", L, cfg["livery"], i), off, L))
        off += L + 1.0

    camd = bpy.data.cameras.new("cam")
    camd.clip_end = 2000
    cam = bpy.data.objects.new("cam", camd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    animate(cfg, tr, vehicles, cam)

    sc.frame_start, sc.frame_end = 1, C.FRAMES
    sc.render.fps = C.FPS
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 1
    sc.cycles.transmission_bounces = 0
    sc.cycles.use_adaptive_sampling = True
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    return tr
