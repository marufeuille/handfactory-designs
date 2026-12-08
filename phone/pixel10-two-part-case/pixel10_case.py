"""
Pixel 10 two-part case with camera bump guard.
Coordinates: X = width, Y = length (0 = bottom/USB-C, +Y = top/camera),
Z = thickness (phone back at z=0, screen at z=PH_T).
All units mm. Edit the PARAMETERS block to tune fit.
"""
import numpy as np
import trimesh
from manifold3d import Manifold, CrossSection, JoinType

# ---------------- PARAMETERS ----------------
PH_W, PH_L, PH_T = 72.0, 152.8, 8.6   # Pixel 10 official body size
PH_R = 10.0          # plan-view corner radius (measure & adjust)
CLR = 0.20           # clearance phone<->case per side (PLA/PETG)
WALL = 2.0           # side wall thickness
BACK = 2.0           # back plate thickness
LIP_H = 1.0          # rim height above screen
LIP_IN = 1.2         # rim overhang over screen edge

# camera bar ("visor") - measure your phone and adjust
# measured from Pixel 10 Pro reference STL (body identical to Pixel 10)
CAM_W, CAM_H = 65.0, 22.9   # visor size (pill shape)
CAM_TOP = 13.9              # gap: phone top edge -> visor top edge
CAM_OFF_X = -0.25           # visor x offset seen from the screen side
CAM_BUMP = 3.4              # visor height above back
CAM_CLR = 1.0               # clearance around visor
GUARD_W = 1.8               # guard ring width
GUARD_OVER = 0.7            # guard sticks out beyond the visor

# side button slot (right side, seen from the screen), distances from top edge
# measured: power 42.7-54.7, volume 61.9-82.7 (from top), z 2.7-5.9
BTN_FROM, BTN_TO = 40.7, 84.7
BTN_Z0, BTN_Z1 = 1.9, 6.7
# bottom opening (USB-C, speaker, mic)
BOT_W = 48.0
# top mic holes (x seen from the screen side), measured
TOP_HOLES = [23.25, -9.1]
TOP_HOLE_D = 3.0
PORT_Z0, PORT_Z1 = 1.6, 7.2          # vertical extent of openings

# split joint
SPLIT_FROM_TOP = 95.0   # split position at the centre line, distance from top edge
SPLIT_ANGLE = 25.0      # diagonal split angle in degrees (0 = straight). Positive = lower on the button side
LAP = 10.0              # overlap length of the lap joint
GAP = 0.12              # clearance in the lap joint
DETENT_R, DETENT_P = 0.8, 0.35       # snap bump radius / protrusion
# ---------------------------------------------

def rrect(w, h, r, cx=0.0, cy=0.0):
    r = min(r, w / 2 - 1e-3, h / 2 - 1e-3)
    cs = CrossSection.square((w - 2 * r, h - 2 * r), center=True).offset(r, JoinType.Round, circular_segments=96)
    return cs.translate((cx, cy))

def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))

def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))

def rounded_slot_x(x, y0, y1, z0, z1, depth=10):
    """slot through a side wall (normal X), rounded ends, centered at x."""
    h = z1 - z0
    cs = rrect(y1 - y0, h, h / 2, (y0 + y1) / 2, (z0 + z1) / 2)   # in (Y,Z)
    m = cs.extrude(depth).translate((0, 0, -depth / 2))           # along local z
    # map local (u=Y, v=Z, w) -> world (X=w, Y=u, Z=v)
    m = m.transform(np.array([[0, 0, 1, x], [1, 0, 0, 0], [0, 1, 0, 0]], dtype=float))
    return m

def rounded_slot_y(y, x0, x1, z0, z1, depth=10):
    h = z1 - z0
    cs = rrect(x1 - x0, h, h / 2, (x0 + x1) / 2, (z0 + z1) / 2)   # in (X,Z)
    m = cs.extrude(depth).translate((0, 0, -depth / 2))
    m = m.transform(np.array([[1, 0, 0, 0], [0, 0, 1, y], [0, 1, 0, 0]], dtype=float))
    return m

cx, cy = 0.0, PH_L / 2
phone = rrect(PH_W, PH_L, PH_R, cx, cy)
cav = phone.offset(CLR, JoinType.Round, circular_segments=96)
outer = cav.offset(WALL, JoinType.Round, circular_segments=96)
lip_open = phone.offset(-LIP_IN, JoinType.Round, circular_segments=96)

Z_BOT, Z_TOP = -BACK, PH_T + LIP_H
body = slab(outer, Z_BOT, Z_TOP)
body -= slab(cav, 0, PH_T + 0.3)                 # phone pocket (+0.3 z play)
body -= slab(lip_open, 0, Z_TOP + 1)              # screen window

# camera
cam_cy = PH_L - CAM_TOP - CAM_H / 2
cam_hole = rrect(CAM_W + 2 * CAM_CLR, CAM_H + 2 * CAM_CLR, (CAM_H + 2 * CAM_CLR) / 2, CAM_OFF_X, cam_cy)
guard_out = cam_hole.offset(GUARD_W, JoinType.Round, circular_segments=96)
z_guard = -(CAM_BUMP + GUARD_OVER)
body += slab(guard_out, z_guard, Z_BOT + 0.01)
body -= slab(cam_hole, z_guard - 1, 1)
# chamfer-ish softening of the guard top edge: small inner bevel ring
body -= slab(cam_hole.offset(0.5, JoinType.Round), z_guard - 1, z_guard + 0.5)

# ports
xw = PH_W / 2 + CLR + WALL / 2
body -= rounded_slot_x(xw, PH_L - BTN_TO, PH_L - BTN_FROM, BTN_Z0, BTN_Z1)
body -= rounded_slot_y(0 - CLR - WALL / 2, -BOT_W / 2, BOT_W / 2, PORT_Z0, PORT_Z1)
for hx in TOP_HOLES:
    body -= rounded_slot_y(PH_L + CLR + WALL / 2, hx - TOP_HOLE_D / 2, hx + TOP_HOLE_D / 2,
                           PH_T / 2 - TOP_HOLE_D / 2, PH_T / 2 + TOP_HOLE_D / 2)

# ---------- split into two parts with a lap joint ----------
ys = PH_L - SPLIT_FROM_TOP
mid = CLR + WALL / 2                     # mid-plane of wall in XY
Z_MID = -BACK / 2                        # mid-plane of back plate
BIG = 500

def mid_region(extra):
    # inner region: within mid-surface (shrunk/grown by 'extra')
    return slab(phone.offset(mid + extra, JoinType.Round, circular_segments=96), Z_MID - extra, BIG)

inner_skin = body ^ mid_region(-GAP / 2)
outer_skin = body - mid_region(+GAP / 2)

z0, z1 = -50, 50
k = -np.tan(np.radians(SPLIT_ANGLE))     # split line: y = ys + k*x  (x seen from the screen side)
SHEAR = np.array([[1, 0, 0, 0], [k, 1, 0, 0], [0, 0, 1, 0]], dtype=float)
def band(a, b):  # region a <= y - k*x <= b
    return box(-BIG, BIG, a, b, z0, z1).transform(SHEAR)
y_lo, y_hi = ys - LAP / 2, ys + LAP / 2
bottom = (body ^ band(-BIG, y_lo)) + (inner_skin ^ band(y_lo - 0.01, y_hi - 0.2))
top = (body ^ band(y_hi, BIG)) + (outer_skin ^ band(y_lo + 0.2, y_hi + 0.01))

# detents: bumps on bottom's inner skin (side walls + back), dimples in top's outer skin
x_mid = PH_W / 2 + mid
pts = [(x, ys + k * x, z) for x, z in [(+x_mid, PH_T / 2), (-x_mid, PH_T / 2), (15, Z_MID), (-15, Z_MID)]]
for (x, y, z) in pts:
    if z == Z_MID:
        c_b = (x, y, Z_MID + GAP / 2 + (DETENT_R - DETENT_P))
    else:
        s = np.sign(x)
        c_b = (x - s * (GAP / 2 + (DETENT_R - DETENT_P)), y, z)
    sph = Manifold.sphere(DETENT_R, 48).translate(c_b)
    bottom += sph - slab(cav, 0, PH_T + 0.3)
    top -= Manifold.sphere(DETENT_R + 0.1, 48).translate(c_b)

def save(m, name, weld=False):
    mesh = m.simplify(0.001).to_mesh()
    tv = np.array(mesh.tri_verts, dtype=np.int64)
    remap = np.arange(len(mesh.vert_properties))
    if len(mesh.merge_from_vert):
        remap[np.array(mesh.merge_from_vert)] = np.array(mesh.merge_to_vert)
    tm = trimesh.Trimesh(vertices=np.array(mesh.vert_properties[:, :3], dtype=np.float64), faces=remap[tv], process=False)
    if weld:  # drop zero-area slivers left by a cut along an existing face, and weld by position as STL readers do
        tm.update_faces(tm.nondegenerate_faces(height=1e-6))
        tm.merge_vertices(digits_vertex=5)
        tm.remove_unreferenced_vertices()
    tm.export(name)
    print(name, "watertight:", tm.is_watertight, "vol:", round(tm.volume, 1), "bbox:", np.round(tm.bounds, 2).tolist())
    return tm

if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    t = save(top, f"{out}/Pixel10_case_top.stl")
    b = save(bottom, f"{out}/Pixel10_case_bottom.stl")
    # overlap check
    inter = (top ^ bottom).volume()
    print("interference volume:", round(inter, 4))
    # camera guard as separate body (for multi-color: assign another filament in the slicer)
    # build the guard directly (cutting it off the top part along the back plane leaves zero-area slivers)
    guard = slab(guard_out, z_guard, Z_BOT) - slab(cam_hole, z_guard - 1, 1) \
        - slab(cam_hole.offset(0.5, JoinType.Round), z_guard - 1, z_guard + 0.5)
    save(top - guard, f"{out}/Pixel10_case_top_body.stl", weld=True)
    save(guard, f"{out}/Pixel10_case_top_camguard.stl")
