"""KALDI 135mm bag clip - original design.
Units: mm. Clip lies in XY (printed flat), hub axis = Z through origin.
Parts: jaw_a (pin + latch finger + ridge), jaw_b (knuckle + groove), hub, cap.
"""
import numpy as np, trimesh, sys, json
from manifold3d import Manifold, CrossSection, OpType, JoinType
JT = JoinType.Round

SEG = 128
P = dict(
    bag_w=135.0,
    Rh=16.0,          # hub outer radius (32mm OD)
    hub_wall=2.4,
    ring_clear=0.2,  # ring inner vs hub (bag single layer)
    ring_wall=3.6,
    W=9.0,            # jaw width per half (y)
    H=12.0,           # clip thickness (z)
    margin=12.0,      # extra jaw length beyond the bag edge
    Rk=6.5,           # knuckle radius
    Rp=3.0,           # pin radius
    hole_clear=0.25,
    gap=0.4,          # moving clearance
    zb=2.6,           # A base layer top
    ridge=1.2,        # ridge protrusion (A)
    groove=1.6,       # groove depth (B)
    bead=1.0,         # ring bead
    hub_groove=0.95,
    scoop_long=30.0,  # hub length below the clip on the long (seam) side
    scoop_short=6.0,  # ... and on the short side facing the bag centre
    pattern_depth=0.6,  # cap motif depth (3 layers @0.2)
    spout=20.0,       # hub length above the clip (pour side)
    fing_t=2.0, slot=0.6, barb=1.6,
)
for a in sys.argv[1:]:
    k, v = a.split('='); P[k] = float(v)
g = type('G', (), P)

Rri = g.Rh + g.ring_clear
Rro = Rri + g.ring_wall
xh = -(Rro + 7.5)            # hinge x
H, W = g.H, g.W
# each bag layer wraps half the hub; the rest lies flat between the jaws
xE = round(g.Rh + (g.bag_w - np.pi * g.Rh) + g.margin, 1)

def C(r, x=0, y=0): return CrossSection.circle(r, SEG).translate((x, y))
def R(x0, y0, x1, y1): return CrossSection.square((x1 - x0, y1 - y0)).translate((x0, y0))
def poly(pts): return CrossSection([pts])
def ext(cs, z0, z1): return cs.extrude(z1 - z0).translate((0, 0, z0))

# ---------- 2D outline (closed state) ----------
outline = (C(Rro) + R(0, -W, xE, W) + R(xh, -g.Rk, -Rri, g.Rk) + C(g.Rk, xh))
outline = outline.offset(-1.5, JT).offset(1.5, JT)  # round convex
outline = outline + R(xE - 4, -W, xE, W)   # keep tip corners square for latch engagement
outline = outline - C(Rri)
UP = R(-200, 0, 200, 200); DN = R(-200, -200, 200, 0)
hinge_clear = C(g.Rk + g.gap, xh)

# ---------- Jaw A (y>=0) ----------
a2d = (outline ^ UP)
a_body = a2d - hinge_clear
A = ext(a_body + (a2d ^ C(g.Rk + 2, xh)) + C(g.Rk - 0.05, xh), 0, g.zb) + ext(a_body, g.zb, H)   # base knuckle + body
# pin with snap lip + slit
pin = Manifold.cylinder(H + 0.2, g.Rp, g.Rp, SEG)
lip = (Manifold.cylinder(0.5, g.Rp, g.Rp + 0.5, SEG).translate((0, 0, H + 0.2))
       + Manifold.cylinder(0.5, g.Rp + 0.5, g.Rp + 0.5, SEG).translate((0, 0, H + 0.7))
       + Manifold.cylinder(0.5, g.Rp + 0.5, g.Rp - 0.4, SEG).translate((0, 0, H + 1.2)))
pin = (pin + lip) - Manifold.cube((1.2, 20, 7.5)).translate((-0.6, -10, H + 1.7 - 7.5))
A += pin.translate((xh, 0, 0))
# latch finger
xf0 = xE + g.slot; xf1 = xf0 + g.fing_t
finger = R(xE - 0.01, W - 2.4, xf1, W) + R(xf0, -W - 8, xf1, W)
finger = finger.offset(-0.6, JT).offset(0.6, JT)
barb_y = -W - 0.1
barb = poly([(xf0 + 0.01, barb_y), (xE - g.barb + g.slot, barb_y), (xf0 + 0.01, barb_y - 1.8)])
A += ext(finger + barb, 0, H)
# sealing ridge on A face (protrudes to -y), triangular 45deg profile
def prism_x(x0, x1, pts_yz):
    pts = [(x, y, z) for x in (x0, x1) for (y, z) in pts_yz]
    return Manifold.hull_points(pts)
zm = H / 2
xr0, xr1 = Rro + 1.0, xE - 3.0
A += prism_x(xr0, xr1, [(0.01, zm - g.ridge), (0.01, zm + g.ridge), (-g.ridge, zm)])

# ---------- Jaw B (y<=0) ----------
b2d = (outline ^ DN)
b_body = b2d - hinge_clear
knk = (C(g.Rk - 0.05, xh) + (b2d ^ C(g.Rk + 2, xh))) - C(g.Rp + g.hole_clear, xh)
B = ext(b_body, 0, g.zb + g.gap) + ext(b_body + knk, g.zb + g.gap, H)
B -= prism_x(xr0 - 1.0, xr1 + 1.0, [(0.01, zm - g.groove), (0.01, zm + g.groove), (-g.groove, zm)])

# ring bead (both halves): revolved triangle protruding inward at z mid
bead = CrossSection([[(Rri + 0.5, zm - g.bead - 0.5), (Rri + 0.5, zm + g.bead + 0.5), (Rri - g.bead, zm)]]).revolve(SEG).rotate((0, 0, 180.0 / SEG))
A += bead ^ ext(UP, 0, H)
B += bead ^ ext(DN, 0, H)

# ---------- Hub ----------
z_ring0 = g.scoop_long        # ring bottom on hub (hub tip at z=0)
hz_top = z_ring0 + H + g.spout
hz_g = z_ring0 + zm
Rb = g.Rh - g.hub_wall
prof = [(Rb, 0), (g.Rh, 0), (g.Rh, hz_g - g.hub_groove - 0.5), (g.Rh - g.hub_groove, hz_g - 0.5),
        (g.Rh - g.hub_groove, hz_g + 0.5), (g.Rh, hz_g + g.hub_groove + 0.5),
        (g.Rh, hz_top - 0.6), (g.Rh - 0.6, hz_top), (Rb + 1.0, hz_top), (Rb, hz_top - 1.0)]
HUB = CrossSection([prof]).revolve(SEG)
# scoop: slanted cut, long lip on -x (bag side seam), open face toward the beans (+x)
z_hi = z_ring0 - g.scoop_short
ang = np.degrees(np.arctan2(z_hi, 2 * g.Rh))
cutter = Manifold.cube((400, 400, 200)).translate((-200, -200, -200)).rotate((0, -ang, 0)).translate((-g.Rh, 0, 0))
HUB = HUB - cutter
# soften the lip tip
HUB = HUB - Manifold.cube((10, 400, 10)).translate((-5, -200, -5)).rotate((0, 45, 0)).translate((-g.Rh - 0.0, 0, 0.0))

# ---------- Cap (modelled in use position; printed upside-down) ----------
ct = 2.0; plug_h = 6.0
Rpo = Rb - 0.2; Rpi = Rpo - 1.6
cap_prof = [(0, hz_top), (g.Rh, hz_top), (g.Rh, hz_top + ct), (0, hz_top + ct)]
CAP = CrossSection([cap_prof]).revolve(SEG)
plug = [(Rpi, hz_top - plug_h), (Rpo - 0.3, hz_top - plug_h), (Rb + 0.35, hz_top - plug_h + 0.8),
        (Rb + 0.35, hz_top - plug_h + 1.2), (Rpo, hz_top - plug_h + 2.6), (Rpo, hz_top + 0.01), (Rpi, hz_top + 0.01)]
CAP += CrossSection([plug]).revolve(SEG)
tab = (R(g.Rh - 3, -6, g.Rh + 9, 6).offset(-2, JT).offset(2, JT)) - C(g.Rh - 3)
CAP += ext(tab, hz_top, hz_top + ct)

# ---------- Cap top pattern: original coffee-bean motif (debossed) ----------
def bean(a, b, ang, cx, cy, crease_w=0.0):
    e = CrossSection.circle(1.0, 64).scale((a, b))
    if crease_w > 0:   # S-shaped crease left standing inside the bean
        ys = np.linspace(-1.1 * b, 1.1 * b, 36)
        pts = [(0.22 * a * np.sin(np.pi * y / b), y) for y in ys]
        line = CrossSection()
        for p0, p1 in zip(pts[:-1], pts[1:]):
            line += CrossSection.hull(C(crease_w / 2, *p0) + C(crease_w / 2, *p1))
        e = e - line
    return e.rotate(ang).translate((cx, cy))

pat = bean(4.6, 6.8, 25, 0, 0, crease_w=1.3)
n_small = 8
for i in range(n_small):
    th = 360.0 / n_small * i + 22.5
    r = 11.2
    pat += bean(1.35, 2.2, th, r * np.cos(np.radians(th)), r * np.sin(np.radians(th)))
pat += C(15.0) - C(14.2)                                  # thin rim groove
g_depth = g.pattern_depth
CAP -= ext(pat, hz_top + ct - g_depth, hz_top + ct + 1)

def tm(m):
    mm = m.to_mesh()
    v = np.asarray(mm.vert_properties)[:, :3]; f = np.asarray(mm.tri_verts).copy()
    remap = np.arange(len(v))
    mf, mt = np.asarray(mm.merge_from_vert), np.asarray(mm.merge_to_vert)
    if len(mf): remap[mf] = mt
    f = remap[f]
    t = trimesh.Trimesh(v, f, process=False); t.remove_unreferenced_vertices()
    return t

parts = dict(jaw_a=A, jaw_b=B, hub=HUB.translate((0, 0, -z_ring0)), cap=CAP.translate((0, 0, -z_ring0)))
# in assembly coordinates: clip z 0..H ; hub bottom at -z_ring0
info = dict(xE=xE, scoop_angle=float(ang), Rri=Rri, Rro=Rro, xh=xh, clip_len=float(xf1 - (xh - g.Rk)), hub_top=hz_top - z_ring0)
if __name__ == '__main__':
    import os; os.makedirs('out', exist_ok=True)
    for k, m in parts.items():
        t = tm(m); t.export(f'out/{k}_assembly.stl')
        print(k, 'vol=%.1f' % m.volume(), 'genus', m.genus(), 'watertight', t.is_watertight, 'bbox', np.round(t.bounds, 2).tolist())
    # interference checks
    print('A^B closed', (A ^ B).volume())
    for ang in (5, 15, 30, 45, 60):
        Bo = B.translate((-xh, 0, 0)).rotate((0, 0, -ang)).translate((xh, 0, 0))
        print(f'A^B open{ang}', round((A ^ Bo).volume(), 3))
    hubA = parts['hub']
    print('A^hub', round((A ^ hubA).volume(), 3), 'B^hub', round((B ^ hubA).volume(), 3), 'cap^hub', round((parts['cap'] ^ hubA).volume(), 3))
    print(json.dumps(info))
    # print layout (A1 mini 180x180)
    def place(m, flip=False):
        if flip: m = m.rotate((180, 0, 0))   # rotate, never mirror (keeps handedness)
        b = m.bounding_box(); return m.translate((-b[0], -b[1], -b[2]))
    a = place(A); b = place(B, True); hub = place(parts['hub'], True); cap = place(parts['cap'], True)
    bb = lambda m: m.bounding_box()
    y = 0; lay = {}
    for k, m in (('jaw_a', a), ('jaw_b', b)):
        lay[k] = m.translate((0, y, 0)); y = bb(lay[k])[4] + 4
    lay['hub'] = hub.translate((0, y, 0)); lay['cap'] = cap.translate((bb(hub)[3] + 4, y, 0))
    allb = [bb(m) for m in lay.values()]
    W_ = max(x[3] for x in allb); H_ = max(x[4] for x in allb)
    off = ((180 - W_) / 2, (180 - H_) / 2)
    for k, m in lay.items():
        m = m.translate((off[0], off[1], 0)); tm(m).export(f'out/{k}_print.stl')
    print('plate usage', round(W_,1), round(H_,1))
