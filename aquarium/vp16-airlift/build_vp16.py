# VP16 チェコ式エアリフト 印刷パーツ（パラメトリック）
# Blender のテキストエディタに読み込んで Run Script すると全パーツを作り直す。単位 mm（1 BU = 1 mm）
# シーン設定: Unit System = Metric, Unit Scale = 0.001, Length = Millimeters
# 実測したら P の値を直して再実行する。STL 書き出しは export(フォルダ) を呼ぶ。
import bpy, bmesh, math
from mathutils import Vector, Matrix

P = dict(
    PIPE_OD   = 22.0,   # VP16 外径（JIS公称）
    PIPE_ID   = 16.6,   # VP16 内径（公称 22.0-2*2.7）
    FIT       = 0.3,    # ソケット穴の直径すきま（試験リングで決める）
    SOCK_WALL = 2.4,    # ソケット肉厚
    SOCK_DEPTH= 25.0,   # 差し込み深さ
    WALL      = 2.0,    # 一般肉厚
    HOLE_D    = 1.2,    # チェコ式エア穴径
    HOLE_N    = 12,     # 1段あたりの穴数（2段）
    BEND_R    = 24.0,   # エルボの曲げ半径（管中心）
    SLOT_W    = 40.0,   # ノズル吐出口 内幅
    SLOT_H    = 8.0,    # ノズル吐出口 内高さ
    NOZ_LEN   = 30.0,   # ノズルの広がり部の長さ
    SEG       = 128,
)

SOLVER = 'MANIFOLD'   # Blender 4.5+。古い版なら 'EXACT'


def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections): bpy.data.collections.remove(c)
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
    for c in list(bpy.data.curves): bpy.data.curves.remove(c)


def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    return c


def mk(name, verts, faces, c):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.validate(); me.update()
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return o


def revolve(name, prof, c, seg=None):
    """prof: closed polygon [(r,z),...] with r>0"""
    seg = seg or P['SEG']; n = len(prof); V = []; F = []
    for i in range(seg):
        a = 2*math.pi*i/seg
        for r, z in prof: V.append((r*math.cos(a), r*math.sin(a), z))
    for i in range(seg):
        j = (i+1) % seg
        for k in range(n):
            l = (k+1) % n
            F.append((i*n+k, j*n+k, j*n+l, i*n+l))
    return mk(name, V, F, c)


def rings_solid(name, outer, inner, c):
    """outer/inner: list of rings (each list of 3D points, same count). bottom/top capped as annulus."""
    m = len(outer[0]); V = []; F = []
    def add(rs):
        b = len(V)
        for r in rs: V.extend(r)
        return b
    bo = add(outer); bi = add(inner)
    for base, rs, flip in ((bo, outer, False), (bi, inner, True)):
        for k in range(len(rs)-1):
            for i in range(m):
                j = (i+1) % m; q = (base+k*m+i, base+k*m+j, base+(k+1)*m+j, base+(k+1)*m+i)
                F.append(q[::-1] if flip else q)
    lo = len(outer)-1; li = len(inner)-1
    for i in range(m):
        j = (i+1) % m
        F.append((bo+i, bi+i, bi+j, bo+j))
        F.append((bo+lo*m+j, bi+li*m+j, bi+li*m+i, bo+lo*m+i))
    return mk(name, V, F, c)


def cyl(name, r, h, c, seg=48, loc=(0, 0, 0), rot=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, h/2))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    o.matrix_world = Matrix.Translation(loc) @ (rot.to_4x4() if rot else Matrix())
    return o


def cone(name, r1, r2, h, c, seg=48, loc=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=h)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, h/2))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); c.objects.link(o); o.location = loc
    return o


def _box(name, c, scale, loc, rot=0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); c.objects.link(o); o.scale = scale; o.location = loc; o.rotation_euler = (0, 0, rot)
    bpy.context.view_layer.update(); return o


def boolean(target, cutters, op='DIFFERENCE'):
    for ct in cutters:
        md = target.modifiers.new('B', 'BOOLEAN'); md.operation = op; md.object = ct; md.solver = SOLVER
        bpy.context.view_layer.objects.active = target
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(target.evaluated_get(dg))
        old = target.data; target.modifiers.clear(); target.data = me; bpy.data.meshes.remove(old)
        bpy.data.objects.remove(ct, do_unlink=True)
    return target


def clean(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()


# ---------- 寸法注記 ----------
def dim_mat():
    m = bpy.data.materials.get('DIM') or bpy.data.materials.new('DIM')
    m.diffuse_color = (0.85, 0.1, 0.1, 1); return m


def dim_text(txt, loc, c, size=3.0, rot=(math.pi/2, 0, 0)):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = txt; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    o = bpy.data.objects.new('dim_'+txt, cu); c.objects.link(o); o.location = loc; o.rotation_euler = rot
    o.data.materials.append(dim_mat()); return o


def dim_line(a, b, c, name='dimline'):
    a = Vector(a); b = Vector(b); d = (b-a).normalized(); n = Vector((0, -1, 0))
    t = 0.6*d.cross(n).normalized() if d.cross(n).length > 0 else Vector((0, 0, 0.6))
    V = [a, b]; E = [(0, 1)]
    for p in (a, b):
        i = len(V); V += [p-t*1.5, p+t*1.5]; E.append((i, i+1))
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], E, [])
    o = bpy.data.objects.new(name, me); c.objects.link(o); o.show_in_front = True
    return o


def dim(a, b, txt, c, off=(0, 0, 0), size=2.6):
    a = Vector(a); b = Vector(b)
    dim_line(a, b, c)
    dim_text(txt, (a+b)/2+Vector(off)+Vector((0, -1, 0)), c, size)


# ---------- パーツ ----------
def build():
    clear()
    p = P; ro = p['PIPE_OD']/2; ri = p['PIPE_ID']/2; rs = (p['PIPE_OD']+p['FIT'])/2; rso = rs+p['SOCK_WALL']; W = p['WALL']
    D = p['SOCK_DEPTH']; rt = ri+W
    out = {}
    # ===== 1. チェコ式底部 =====
    c = coll('1_Base_チェコ式底部'); cd = coll('1_Base_寸法')
    R = rso+7.5          # 外筒外半径（バーブを載せる幅）
    rc = R-W             # 気室外半径
    zf = 12.0            # 吸水窓の上端
    zs = 50.0            # ソケット肩（管の突き当て）
    prof = [(ri, 0), (R, 0), (R, 2), (rt, 2), (rt, zf), (R, zf+(R-rt)), (R, zs), (rso, zs), (rso, zs+D), (rs, zs+D), (rs, zs), (ri, zs)]
    base = revolve('Base', prof, c)
    zc0 = zf+2.5; zcc = zs-2.3   # 気室 床（内側）/ 天井の最高点
    cut = [revolve('cut_chamber', [(rt, zc0), (rc, zc0+(rc-rt)), (rc, zcc-(rc-rt)), (rt, zcc)], c)]
    for k in range(4):   # 吸水窓 幅7 x 高さ10（貫通箱なので実質4窓）
        a = k*math.pi/2+math.pi/4
        cut.append(_box('cut_win', c, (R*2.2, 7, zf-2), (0, 0, 2+(zf-2)/2), rot=a))
    holes_z = [zc0+5.0, zc0+11.0]
    for zi, zh in enumerate(holes_z):
        for k in range(p['HOLE_N']):
            a = 2*math.pi*k/p['HOLE_N']+zi*math.pi/p['HOLE_N']
            rot = Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(math.pi/2, 3, 'Y')
            cut.append(cyl('cut_hole', p['HOLE_D']/2, W+3, c, 16, loc=(math.cos(a)*(ri-1), math.sin(a)*(ri-1), zh), rot=rot))
    bx = (rso+R)/2   # エアチューブ用バーブ（シリコン内径4mm）
    boolean(base, [cyl('barb1', 2.3, 6, c, 32, loc=(bx, 0, zs-0.5))], 'UNION')
    boolean(base, [cone('barb2', 2.8, 2.0, 5, c, 32, loc=(bx, 0, zs+5.5))], 'UNION')
    cut.append(cyl('cut_barb', 1.2, 30, c, 24, loc=(bx, 0, zcc-(rc-rt)-1.0+(rc-(bx+1.2)))))
    boolean(base, cut)
    clean(base); out['Base'] = base
    dim((-R, 0, -6), (R, 0, -6), f'Ø{2*R:.1f}', cd, (0, 0, -3))
    dim((-ri, 0, zs-8), (ri, 0, zs-8), f'内径Ø{2*ri:.1f}', cd, (0, 0, 3))
    dim((-rs, 0, zs+D+5), (rs, 0, zs+D+5), f'ソケットØ{2*rs:.1f} 深さ{D:.0f}', cd, (0, 0, 3))
    dim((-R-6, 0, 0), (-R-6, 0, zs+D), f'{zs+D:.0f}', cd, (-4, 0, 0))
    dim((-R-12, 0, 2), (-R-12, 0, zf), '吸水窓 7x10 x4', cd, (-10, 0, 0))
    dim((R+6, 0, holes_z[0]), (R+6, 0, holes_z[1]), f'エア穴Ø{p["HOLE_D"]} x{p["HOLE_N"]}x2段', cd, (13, 0, 0))
    dim((bx, 0, zs+11), (bx, 0, zs+11.01), 'バーブØ5（チューブ4/6）', cd, (14, 0, 4))
    # ===== 2. エルボ =====
    c = coll('2_Elbow_エルボ'); cd = coll('2_Elbow_寸法'); X = 80
    BR = p['BEND_R']; n = 96; m = 64
    def ring(center, tangent, r):
        t = tangent.normalized(); u = Vector((0, 1, 0)); v = t.cross(u).normalized()
        return [center+(u*math.cos(2*math.pi*i/m)+v*math.sin(2*math.pi*i/m))*r for i in range(m)]
    path = [(Vector((0, 0, 0)), Vector((0, 0, 1))), (Vector((0, 0, D)), Vector((0, 0, 1)))]
    for i in range(1, n):
        th = (math.pi/2)*i/n
        path.append((Vector((BR-BR*math.cos(th), 0, D+BR*math.sin(th))), Vector((math.sin(th), 0, math.cos(th)))))
    path.append((Vector((BR, 0, D+BR)), Vector((1, 0, 0))))
    path.append((Vector((BR+D, 0, D+BR)), Vector((1, 0, 0))))
    outer = [ring(cn, tg, rso) for cn, tg in path]
    inner = [ring(path[0][0], path[0][1], rs), ring(path[1][0], path[1][1], rs), ring(path[1][0], path[1][1], ri)]
    inner += [ring(cn, tg, ri) for cn, tg in path[2:-2]]
    inner += [ring(path[-2][0], path[-2][1], ri), ring(path[-2][0], path[-2][1], rs), ring(path[-1][0], path[-1][1], rs)]
    outer = [outer[0], outer[1], outer[1]]+outer[2:-2]+[outer[-2], outer[-2], outer[-1]]
    el = rings_solid('Elbow', outer, inner, c); clean(el); el.location.x = X; out['Elbow'] = el
    dim((X-rso, 0, -6), (X+rso, 0, -6), f'ソケットØ{2*rs:.1f} 深さ{D:.0f}', cd, (0, 0, -3))
    dim((X+BR+D+6, 0, D+BR-rso), (X+BR+D+6, 0, D+BR+rso), f'外径Ø{2*rso:.1f}', cd, (10, 0, 0))
    dim((X, 0, D+BR+rso+5), (X+BR+D, 0, D+BR+rso+5), f'{BR+D:.0f}', cd, (0, 0, 3))
    dim((X-rso-6, 0, 0), (X-rso-6, 0, D+BR+rso), f'{D+BR+rso:.1f}', cd, (-4, 0, 0))
    dim_text(f'曲げR{BR:.0f}（管中心）/ 内径Ø{2*ri:.1f}', (X+BR/2-2, -1, D+BR/2-6), cd, 2.4)
    # ===== 3. 吐き出しノズル =====
    c = coll('3_Nozzle_吐き出しノズル'); cd = coll('3_Nozzle_寸法'); X = 170
    sp = ro; L = D-3; Lx = p['NOZ_LEN']; m = 128
    def se(a, b, nn, z):
        pts = []
        for i in range(m):
            t = 2*math.pi*i/m; ct = math.cos(t); st = math.sin(t)
            pts.append(Vector((a*math.copysign(abs(ct)**(2/nn), ct), b*math.copysign(abs(st)**(2/nn), st), z)))
        return pts
    outer = [se(sp, sp, 2, 0), se(sp, sp, 2, L), se(rso, rso, 2, L), se(rso, rso, 2, L+3)]
    inner = [se(ri, ri, 2, 0), se(ri, ri, 2, L+3)]
    K = 24; aw = p['SLOT_W']/2; ah = p['SLOT_H']/2
    for k in range(1, K+1):
        f = k/K; s = f*f*(3-2*f); z = L+3+Lx*f
        outer.append(se(rso+(aw+W-rso)*s, rso+(ah+W-rso)*s, 2+4*s, z))
        inner.append(se(ri+(aw-ri)*s, ri+(ah-ri)*s, 2+4*s, z))
    inner = [inner[0], se(ri, ri, 2, L), se(ri, ri, 2, L), inner[1]]+inner[2:]
    nz = rings_solid('Nozzle', outer, inner, c); clean(nz); nz.location.x = X; out['Nozzle'] = nz
    dim((X-sp, 0, -6), (X+sp, 0, -6), f'差し込みØ{2*sp:.1f} 長さ{L:.0f}', cd, (0, 0, -3))
    dim((X-rso-6, 0, 0), (X-rso-6, 0, L+3+Lx), f'{L+3+Lx:.0f}', cd, (-4, 0, 0))
    zt = L+3+Lx
    dim((X-aw, 0, zt+5), (X+aw, 0, zt+5), f'吐出口 内{p["SLOT_W"]:.0f}x{p["SLOT_H"]:.0f}', cd, (0, 0, 3))
    # ===== 4. はめ合い試験リング =====
    c = coll('4_FitTest_はめ合い試験'); cd = coll('4_FitTest_寸法')
    for i, fit in enumerate([0.1, 0.2, 0.3, 0.4, 0.5]):
        r = (p['PIPE_OD']+fit)/2; x = i*32
        o = revolve(f'FitRing_{p["PIPE_OD"]+fit:.1f}', [(r, 0), (r+2.4, 0), (r+2.4, 8), (r, 8)], c)
        for k in range(i+1):   # 識別用の切り欠き数 = i+1
            a = 2*math.pi*k/12
            boolean(o, [_box('cut_n', c, (5, 1.2, 3), (math.cos(a)*(r+1.2), math.sin(a)*(r+1.2), 8), rot=a)])
        clean(o); o.location = (x, -90, 0)
        dim_text(f'穴Ø{p["PIPE_OD"]+fit:.1f}（切欠{i+1}）', (x, -90-r-6, 0.2), cd, 2.4, rot=(0, 0, 0))
    return out


def ballast(X=-80):
    """おもりトレイ: 底部ソケットの外側に被せ、肩に載せる。溝に SUS ナットや石を入れる"""
    p = P; rs = (p['PIPE_OD']+p['FIT'])/2; rso = rs+p['SOCK_WALL']
    c = coll('6_Ballast_おもりトレイ'); cd = coll('6_Ballast_寸法')
    ri = rso+0.35; ro = 28.0; H = 20.0; Wl = 1.6; Fl = 2.0
    t = revolve('Ballast', [(ri, 0), (ro, 0), (ro, H), (ro-Wl, H), (ro-Wl, Fl), (ri+Wl, Fl), (ri+Wl, H), (ri, H)], c)
    boolean(t, [_box('cut_slot', c, (ro+2, 8.0, H*3), ((ro+2)/2, 0, H/2))])
    for s in (-1, 1):
        boolean(t, [_box('wall', c, (ro-ri-1, Wl, H), ((ri+ro)/2, s*(4.0+Wl/2), H/2))], 'UNION')
    clean(t); t.location.x = X
    dim((X-ro, 0, -6), (X+ro, 0, -6), f'外径Ø{2*ro:.0f}', cd, (0, 0, -3))
    dim((X-ri, 0, H+5), (X+ri, 0, H+5), f'内径Ø{2*ri:.1f}', cd, (0, 0, 3))
    dim((X-ro-6, 0, 0), (X-ro-6, 0, H), f'{H:.0f}', cd, (-4, 0, 0))
    return t


def pothos(X=-170):
    """ポトスホルダー: VP16 パイプにC型クリップで挟む。筒にポトスの挿し穂を入れ、根を技術室の水へ"""
    p = P; ro = p['PIPE_OD']/2
    c = coll('7_Pothos_ポトスホルダー'); cd = coll('7_Pothos_寸法')
    cr = ro-0.1; cw = 2.0; ch = 12.0          # クリップ 内径21.8・肉厚2・高さ12
    TR = 13.0; TW = 1.5; TH = 85.0            # 筒 外径26・高さ85
    ty = -(cr+cw+1.5+TR)
    clip = revolve('Pothos', [(cr, 0), (cr+cw, 0), (cr+cw, ch), (cr, ch)], c)
    boolean(clip, [_box('cut_open', c, (18.0, 20, ch*3), (0, 10+cr*0.55, ch/2))])
    tube = revolve('tube', [(TR-TW, 1.6), (TR, 1.6), (TR, TH), (TR-TW, TH)], c); tube.location = (0, ty, 0)
    floor = revolve('floor', [(0.01, 0), (TR, 0), (TR, 1.6), (0.01, 1.6)], c); floor.location = (0, ty, 0)
    bpy.context.view_layer.update()
    boolean(clip, [tube], 'UNION'); boolean(clip, [floor], 'UNION')
    y0 = -(cr+cw-0.6); y1 = ty+TR-0.6
    boolean(clip, [_box('web', c, (7, y0-y1, ch+0.4), (0, (y0+y1)/2, (ch-1.6)/2))], 'UNION')
    cuts = []
    for k in range(3):   # 底の水抜き・根出しスリット
        cuts.append(_box('cut_floor', c, (3.0, 2*TR-6, 6), (0, ty, 0), rot=k*math.pi/3))
    for k in range(8):   # 側面スリット（水中部）
        a = 2*math.pi*k/8
        cuts.append(_box('cut_side', c, (6, 3.0, 47), ((TR-0.7)*math.cos(a), ty+(TR-0.7)*math.sin(a), 8+23.5), rot=a))
    cuts.append(_box('cut_below', c, (200, 200, 10), (0, 0, -5)))
    boolean(clip, cuts)
    clean(clip); clip.location.x = X
    dim((X-TR, ty, TH+5), (X+TR, ty, TH+5), f'筒 外径Ø{2*TR:.0f} 内径Ø{2*(TR-TW):.0f}', cd, (0, 0, 3))
    dim((X-TR-6, ty, 0), (X-TR-6, ty, TH), f'{TH:.0f}', cd, (-4, 0, 0))
    dim((X+cr+cw+6, 0, 0), (X+cr+cw+6, 0, ch), f'クリップ 内径Ø{2*cr:.1f}', cd, (14, 0, 0))
    return clip


def sections(out, dy=70):
    """確認用の半割り断面（印刷しない）"""
    c = coll('5_Section_断面（確認用・印刷しない）')
    for k, o in out.items():
        cp = o.copy(); cp.data = o.data.copy(); cp.name = k+'_断面'; c.objects.link(cp)
        cp.location = (o.location.x, dy, o.location.z)
        box = _box('cut_sec', c, (200, 100, 300), (o.location.x, dy-50, 100))
        boolean(cp, [box]); clean(cp)
    dim_text('断面（Y=0で半割り）', (85, dy, -10), c, 4)


def export(folder):
    import os
    os.makedirs(folder, exist_ok=True)
    names = ['Base', 'Elbow', 'Nozzle', 'Ballast', 'Pothos']+[o.name for o in bpy.data.objects if o.name.startswith('FitRing_')]
    for n in names:
        o = bpy.data.objects.get(n)
        if not o: continue
        for x in bpy.context.view_layer.objects: x.select_set(False)
        o.select_set(True); bpy.context.view_layer.objects.active = o
        loc = o.location.copy(); o.location = (0, 0, 0)
        bpy.ops.wm.stl_export(filepath=os.path.join(folder, f'vp16_{n}.stl'), export_selected_objects=True,
                              apply_modifiers=True, ascii_format=False, global_scale=1.0, use_scene_unit=False)
        o.location = loc


if __name__ == '__main__':
    s = bpy.context.scene
    s.unit_settings.system = 'METRIC'; s.unit_settings.scale_length = 0.001; s.unit_settings.length_unit = 'MILLIMETERS'
    out = build(); out['Ballast'] = ballast(); out['Pothos'] = pothos(); sections(out)
