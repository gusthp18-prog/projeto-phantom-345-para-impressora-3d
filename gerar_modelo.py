#!/usr/bin/env python3
"""
Maquete paramétrica de uma lancha Schaefer Phantom 345 (express cruiser, ~10,35 m x 3,40 m)
para impressão 3D, com 600 mm de comprimento total (casco + plataforma de popa).

Escala aproximada: 1:17,25 (barco real ~10,35 m de comprimento total, boca 3,40 m).
As formas são uma interpretação aproximada (não são as linhas oficiais do estaleiro).

Gera STLs em ./stl/ prontos para fatiar.
Requisitos: pip install manifold3d trimesh numpy matplotlib
"""
import os
import numpy as np
import manifold3d as mf
import trimesh

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stl")
os.makedirs(OUT, exist_ok=True)

# ----------------------------------------------------------------------------
# PARÂMETROS PRINCIPAIS (mm, escala da maquete)
# ----------------------------------------------------------------------------
COMPRIMENTO_TOTAL = 600.0
PLATAFORMA = 30.0                    # plataforma de popa (swim platform)
PULPITO = 12.0                       # suporte de âncora além da roda de proa
L = COMPRIMENTO_TOTAL - PLATAFORMA - PULPITO   # casco: x=0 (espelho) .. x=L (proa)
BOCA = 197.0                         # boca máxima (3,40 m reais)
B2 = BOCA / 2
CORTES = [190.0, 380.0]              # divisões do casco p/ caber na mesa
PINO_D = 3.3                         # furo p/ pino de alinhamento (filamento 3 mm / pino impresso)
PINO_PROF = 10.0
Z_PISO_COCKPIT = 50.0
X_COCKPIT_FIM = 300.0                # fim do cockpit / base do para-brisa
BORDA_LARG = 9.0                     # largura da borda (gunwale)
X_ARCO = 205.0                       # posição do arco radar (base)
ALT_ARCO = 58.0                      # altura do arco acima da borda
RAKE_ARCO = 14.0                     # inclinação do arco para a popa (graus)
RAKE_ARCO_SINAL = RAKE_ARCO          # positivo = topo do arco inclinado para a popa


# ----------------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------------
def manifold_from_tris(verts, tris):
    verts = np.asarray(verts, dtype=np.float64)
    tris = np.asarray(tris, dtype=np.int64)
    a, b, c = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    vol = np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0
    if vol < 0:
        tris = tris[:, ::-1]
    m = mf.Manifold(mf.Mesh(vert_properties=verts.astype(np.float32),
                            tri_verts=tris.astype(np.uint32)))
    if m.status() != mf.Error.NoError:
        raise RuntimeError(f"malha inválida: {m.status()}")
    return m


def loft(sections):
    """Une seções fechadas (mesmo nº de pontos) em um sólido estanque, com tampas."""
    S = [np.asarray(s, float) for s in sections]
    n = len(S[0])
    verts = np.vstack(S)
    tris = []
    for i in range(len(S) - 1):
        o0, o1 = i * n, (i + 1) * n
        for j in range(n):
            k = (j + 1) % n
            tris.append([o0 + j, o0 + k, o1 + k])
            tris.append([o0 + j, o1 + k, o1 + j])
    # tampas em leque a partir do centroide
    extra = []
    for idx, s in ((0, S[0]), (len(S) - 1, S[-1])):
        c = s.mean(axis=0)
        ci = len(verts) + len(extra)
        extra.append(c)
        off = idx * n
        for j in range(n):
            k = (j + 1) % n
            if idx == 0:
                tris.append([ci, off + k, off + j])
            else:
                tris.append([ci, off + j, off + k])
    verts = np.vstack([verts, np.array(extra)])
    return manifold_from_tris(verts, tris)


def box(x0, x1, y0, y1, z0, z1):
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def prism_xz(poly_xz, y0, y1):
    """Extruda um polígono no plano XZ entre y0 e y1."""
    pts = [(float(p[0]), float(p[1])) for p in poly_xz]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    if area < 0:
        pts = pts[::-1]
    cs = mf.CrossSection([pts])
    m = mf.Manifold.extrude(cs, y1 - y0)          # extrudado em +Z
    # (x, y, z) -> (x, z, y): rotaciona para que a extrusão fique em Y
    m = m.rotate([90, 0, 0])                       # z -> -y
    return m.translate([0, y1, 0])


def cyl(r, h, x, y, z, axis="z", segs=32):
    c = mf.Manifold.cylinder(h, r, r, segs)
    if axis == "x":
        c = c.rotate([0, 90, 0])
    elif axis == "y":
        c = c.rotate([-90, 0, 0])
    return c.translate([x, y, z])


def union(*ms):
    return mf.Manifold.batch_boolean(list(ms), mf.OpType.Add)


def save(m, name):
    mesh = m.to_mesh()
    tm = trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3],
                         np.asarray(mesh.tri_verts), process=True)
    path = os.path.join(OUT, name)
    tm.export(path)
    ext = tm.bounds[1] - tm.bounds[0]
    print(f"  {name:32s} {ext[0]:6.1f} x {ext[1]:6.1f} x {ext[2]:6.1f} mm   "
          f"vol {tm.volume/1000:7.1f} cm3   estanque={tm.is_watertight}")
    return tm


# ----------------------------------------------------------------------------
# LINHAS DO CASCO
# ----------------------------------------------------------------------------
def linhas(x):
    t = np.clip(x / L, 0, 1)
    # meia-boca no costado (sheer)
    if t < 0.45:
        g = 0.93 + 0.07 * np.sin(np.pi / 2 * t / 0.45)
    else:
        u = (t - 0.45) / 0.55
        g = max(1 - u ** 2.1, 0) ** 0.55
    bs = max(B2 * g, 0.5)
    # meia-boca no chine
    if t < 0.40:
        bc = 0.84 * B2
    else:
        u = min((t - 0.40) / 0.54, 1)
        bc = 0.84 * B2 * max(1 - u ** 1.6, 0) ** 0.75
    bc = max(min(bc, bs - 3.0), 0.3)
    # quilha (forefoot sobe na proa)
    zk = 0.0 if t < 0.6 else 80.0 * ((t - 0.6) / 0.4) ** 2.3
    # altura do costado (tosado sobe para a proa)
    zs = 84.0 + 20.0 * t ** 1.8
    # deadrise (V profundo ~19° na popa)
    dr = 19.0 + 31.0 * max(0.0, (t - 0.45) / 0.55) ** 1.5
    zc = zk + bc * np.tan(np.radians(dr))
    zc = min(zc, zs - 12.0)
    return bs, bc, zk, zs, zc


def meia_secao(x):
    bs, bc, zk, zs, zc = linhas(x)
    pts = []
    # fundo: quilha -> chine (levemente convexo)
    for i in range(8):
        s = i / 8
        y = bc * s
        z = zk + (zc - zk) * s - 1.2 * np.sin(np.pi * s) * (bc / B2)
        pts.append((y, z))
    # spray rail no chine
    rail = min(2.5, max(bs - bc - 0.5, 0.05))
    pts.append((bc, zc))
    pts.append((bc + rail, zc))
    # costado: chine -> sheer
    y0, z0 = bc + rail, zc + 0.8
    for i in range(10):
        s = i / 9
        y = y0 + (bs - y0) * (1 - (1 - s) ** 2)
        z = z0 + (zs - z0) * s
        pts.append((y, z))
    # convés (com abaulamento)
    for i in range(1, 8):
        s = i / 8
        y = bs * (1 - s)
        z = zs + 3.0 * (1 - (y / bs) ** 2)
        pts.append((y, z))
    pts.append((0.0, zs + 3.0))
    return pts


def secao_completa(x):
    half = meia_secao(x)
    full = [(y, z) for y, z in half]
    full += [(-y, z) for y, z in half[-2:0:-1]]
    return np.array([[x, y, z] for y, z in full])


def estacoes(n=170):
    s = np.linspace(0, 1, n)
    xs = L * (1 - (1 - s) ** 1.0)
    xs = np.unique(np.concatenate([xs, L - L * 0.12 * np.linspace(0, 1, 30) ** 2]))
    return np.sort(xs)


def y_costado(x, z):
    """meia-boca do costado na altura z (para posicionar janelas/frisos)."""
    half = meia_secao(x)
    side = [p for p in half if p[0] > 0]
    side = sorted(side[:19], key=lambda p: p[1])
    zz = np.array([p[1] for p in side])
    yy = np.array([p[0] for p in side])
    return float(np.interp(z, zz, yy))


# ----------------------------------------------------------------------------
# CONSTRUÇÃO
# ----------------------------------------------------------------------------
print("Gerando casco...")
casco = loft([secao_completa(x) for x in estacoes()])

# --- frisos (strakes) no fundo, 2 por bordo ---------------------------------
def friso(frac, x0, x1):
    secs = []
    xs = np.linspace(x0, x1, 40)
    for i, x in enumerate(xs):
        bs, bc, zk, zs, zc = linhas(x)
        y = bc * frac
        z = zk + (zc - zk) * frac - 0.4
        taper = min(1.0, i / 4, (len(xs) - 1 - i) / 6) if 0 < i < len(xs) - 1 else 0.05
        h = 1.8 * max(taper, 0.05)
        secs.append([[x, y - 0.3, z + 0.8], [x, y + h, z + 0.8],
                     [x, y + h, z + 0.8 - h * 0.9], [x, y - 0.3, z - 0.2]])
    return loft(secs)

frisos = []
for frac, x1 in ((0.38, 0.86 * L), (0.70, 0.78 * L)):
    f = friso(frac, 4.0, x1)
    frisos += [f, f.mirror([0, 1, 0])]

# --- verdugo (rub rail) ao longo do costado ----------------------------------
def verdugo():
    secs = []
    xs = np.linspace(0.5, L - 6, 120)
    for x in xs:
        bs, bc, zk, zs, zc = linhas(x)
        z = zs - 2.2
        y = y_costado(x, z)
        secs.append([[x, y - 1.0, z - 1.6], [x, y + 1.4, z - 1.1],
                     [x, y + 1.4, z + 1.1], [x, y - 1.0, z + 1.6]])
    return loft(secs)

vr = verdugo()
casco = union(casco, vr, vr.mirror([0, 1, 0]), *frisos)

# --- convés de proa: coroa baixa e lisa + solário (sunpad) ------------------
print("Gerando convés, solário e cockpit...")
X_COROA0, X_COROA1 = X_COCKPIT_FIM - 4, 525.0

def coroa_h(x):
    u = np.clip((x - X_COROA0) / (X_COROA1 - X_COROA0), 0, 1)
    return 7.0 * (1 - u ** 1.8) + 0.3

def coroa(extra=0.0, x0=X_COROA0, x1=X_COROA1, margem=10.0, n=60):
    secs = []
    for x in np.linspace(x0, x1, n):
        bs, bc, zk, zs, zc = linhas(x)
        h = coroa_h(x) + extra
        wb = max(bs - margem, 1.5)
        wt = max(wb * 0.55, 0.8)
        zb = zs - 2.0
        secs.append([[x, -wb, zb], [x, wb, zb], [x, wt, zb + 2 + h],
                     [x, 0, zb + 2 + h + 1.5], [x, -wt, zb + 2 + h]])
    return loft(secs)

casco = union(casco, coroa())
# solário de proa (duas almofadas)
sol = coroa(extra=2.2, x0=325.0, x1=405.0, margem=26.0, n=20)
sol = sol - box(320, 410, -0.8, 0.8, 0, 200)          # vinco entre as almofadas
casco = union(casco, sol)

# guarda-mancebo/suporte de âncora na proa (bow pulpit)
bsP, bcP, zkP, zsP, zcP = linhas(L - 2)
pulpito = prism_xz([(L - 30, zsP - 1), (L - 30, zsP + 2.5), (L + PULPITO, zsP + 2.5), (L + PULPITO, zsP + 0.5)], -4, 4)
pulpito = pulpito - cyl(2.2, 10, L + 7, 0, zsP - 3)
casco = union(casco, pulpito)

# vigias (portlights) da cabine e janelas no casco
recortes = []
def janela_casco(x0, x1, zc0, alt):
    secs = []
    for x in np.linspace(x0, x1, 30):
        u = (x - x0) / (x1 - x0)
        zc = zc0 + 4.0 * u                 # janela acompanha o tosado
        a = alt * (1 - 0.35 * u)
        y = y_costado(x, zc)
        secs.append([[x, y - 0.8, zc - a / 2], [x, y + 6, zc - a / 2],
                     [x, y + 6, zc + a / 2], [x, y - 0.8, zc + a / 2]])
    return loft(secs)

jc = janela_casco(318.0, 450.0, linhas(318.0)[3] - 9.0, 5.5)
recortes += [jc, jc.mirror([0, 1, 0])]

# escotilha no convés de proa (rebaixo)
zh = linhas(465.0)[3] + coroa_h(465.0) + 3.5 - 0.8
recortes.append(box(452, 478, -10, 10, zh, zh + 20))

# cockpit: cavidade com encosto de popa a 45° (imprimível sem suporte)
def cavidade_cockpit():
    secs = []
    x_ini = 8.0
    xs = list(np.linspace(x_ini, x_ini + 40, 8)) + list(np.linspace(x_ini + 44, X_COCKPIT_FIM, 40))
    for x in xs:
        bs, bc, zk, zs, zc = linhas(x)
        w = bs - BORDA_LARG
        zb = max(Z_PISO_COCKPIT, zs - 2 - (x - x_ini))   # rampa 45° na popa
        secs.append([[x, -w, zb], [x, w, zb], [x, w, 220], [x, -w, 220]])
    return loft(secs)

recortes.append(cavidade_cockpit())
casco = casco - union(*recortes)

# --- móveis do cockpit (todas as faces voltadas para proa inclinadas 45°) -----
moveis = []
# sofá de popa (assento em cunha)
moveis.append(prism_xz([(40, Z_PISO_COCKPIT), (40, 63), (52, 63), (65, Z_PISO_COCKPIT)],
                       -(B2 * 0.93 - BORDA_LARG), (B2 * 0.93 - BORDA_LARG)))
# sofá lateral de bombordo (lado y+)
ysof = B2 - BORDA_LARG
moveis.append(prism_xz([(40, Z_PISO_COCKPIT), (40, 63), (140, 63), (153, Z_PISO_COCKPIT)],
                       ysof - 16, ysof + 0.5))
# mesa do cockpit (pé + tampo), tampo chanfrado para imprimir
moveis.append(cyl(3, 12, 110, ysof - 40, Z_PISO_COCKPIT))
moveis.append(prism_xz([(92, 61), (92, 65), (130, 65), (126, 61)], ysof - 52, ysof - 26))
# posto de comando (console + banco do piloto) a boreste (y-)
yc0, yc1 = -(B2 - BORDA_LARG), -(B2 - BORDA_LARG) + 60
moveis.append(prism_xz([(255, Z_PISO_COCKPIT), (255, 77), (272, 88), (X_COCKPIT_FIM + 2, 88),
                        (X_COCKPIT_FIM + 2, Z_PISO_COCKPIT)], yc0 - 1, yc1))
# volante
moveis.append(cyl(7, 1.6, 0, 0, 0).rotate([0, -55, 0]).translate([262, yc0 + 30, 79]))
moveis.append(cyl(1.2, 9, 0, 0, 0).rotate([0, -55, 0]).translate([262, yc0 + 30, 79]))
# console do copiloto a bombordo
moveis.append(prism_xz([(270, Z_PISO_COCKPIT), (270, 73), (282, 83), (X_COCKPIT_FIM + 2, 83),
                        (X_COCKPIT_FIM + 2, Z_PISO_COCKPIT)], (B2 - BORDA_LARG) - 55, (B2 - BORDA_LARG) + 1))
# banco do piloto (cunha) e do copiloto
for yy in ((yc0 + 8, yc0 + 52), ((B2 - BORDA_LARG) - 50, (B2 - BORDA_LARG) - 8)):
    moveis.append(prism_xz([(205, Z_PISO_COCKPIT), (205, 86), (212, 86), (215, 68), (232, 68),
                            (232, 66), (215, Z_PISO_COCKPIT)], *yy))
# passagem/escada para a cabine (porta rebaixada no centro)
porta = box(X_COCKPIT_FIM - 1, X_COCKPIT_FIM + 3, -11, 11, Z_PISO_COCKPIT + 2, 120)
casco = union(casco, *moveis) - porta

# --- plataforma de popa ------------------------------------------------------
plat = box(-PLATAFORMA, 1.0, -(B2 * 0.90), B2 * 0.90, 22.0, 27.0)
plat = plat - cyl(1.2, 10, -PLATAFORMA + 6, 0, 18)             # detalhe: escada (furo)
for yy in (-50, 0, 50):                                         # mãos-francesas
    plat = union(plat, prism_xz([(-14, 22), (1, 22), (1, 8)], yy - 2, yy + 2))
casco = union(casco, plat)

# passagem no espelho de popa (boreste) com degraus da plataforma ao cockpit
YP0, YP1 = -(B2 * 0.93 - BORDA_LARG) + 2, -(B2 * 0.93 - BORDA_LARG) + 30
casco = casco - box(-0.5, 66, YP0, YP1, 27.0, 200)
degraus = union(box(-0.6, 14, YP0 - 0.5, YP1 + 0.5, 20, 34.5),
                box(13, 28, YP0 - 0.5, YP1 + 0.5, 20, 42.0),
                box(27, 67, YP0 - 0.5, YP1 + 0.5, 20, Z_PISO_COCKPIT))
casco = union(casco, degraus)

# --- arco radar (radar arch) -----------------------------------------------
bsA = linhas(X_ARCO)[0]
zsA = linhas(X_ARCO)[3]
WB = bsA - BORDA_LARG / 2          # centro das pernas na borda
ESP_ARCO = 6.0

def arco_local():
    """Arco no plano (y, v) extrudado em w (espessura). Base em v=0."""
    r = 4.5
    def disco(y, v, rr=r):
        return mf.CrossSection.circle(rr, 32).translate([y, v])
    pts_top = [(-WB * 0.80, ALT_ARCO), (WB * 0.80, ALT_ARCO)]
    pernas = []
    for sgn in (1, -1):
        pernas.append(mf.CrossSection.batch_hull([
            mf.CrossSection.square([10, 1]).translate([sgn * WB - 5, -4]),
            disco(sgn * WB * 0.86, ALT_ARCO * 0.70, 4.0),
            disco(sgn * WB * 0.80, ALT_ARCO, 4.5)]))
    viga = mf.CrossSection.batch_hull([disco(*pts_top[0]), disco(*pts_top[1]),
                                       disco(0, ALT_ARCO + 2.0)])
    cs = mf.CrossSection.batch_boolean(pernas + [viga], mf.OpType.Add)
    m = mf.Manifold.extrude(cs, ESP_ARCO)
    # luz de topo / radar
    m = union(m, mf.Manifold.extrude(mf.CrossSection.square([18, 5]).translate([-9, ALT_ARCO + 4]), ESP_ARCO))
    return m

def arco_para_mundo(m):
    # (u, v, w) -> (x=w, y=u, z=v), depois inclina para a popa e posiciona
    m = m.transform([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]])
    m = m.translate([-ESP_ARCO / 2, 0, 0]).rotate([0, RAKE_ARCO_SINAL, 0])
    return m.translate([X_ARCO, 0, zsA + 0.4])

def mundo_para_arco(m):
    m = m.translate([-X_ARCO, 0, -(zsA + 0.4)]).rotate([0, -RAKE_ARCO_SINAL, 0]).translate([ESP_ARCO / 2, 0, 0])
    return m.transform([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]])

furos_arco_local = union(*[mf.Manifold.cylinder(14, PINO_D / 2, PINO_D / 2, 24)
                           .rotate([-90, 0, 0]).translate([s_ * WB, -7, ESP_ARCO / 2])
                           for s_ in (1, -1)])
furos_arco = arco_para_mundo(furos_arco_local)
casco = casco - furos_arco

# ----------------------------------------------------------------------------
# DIVISÃO EM 3 SEÇÕES + PINOS DE ALINHAMENTO
# ----------------------------------------------------------------------------
print("Dividindo casco...")

def furos_pino(xcut, pontos):
    return union(*[cyl(PINO_D / 2, 2 * PINO_PROF, xcut - PINO_PROF, y, z, axis="x", segs=24)
                   for y, z in pontos])

pinos = {
    CORTES[0]: [(0, 22), (-45, 30), (45, 30),
                (-(linhas(CORTES[0])[0] - BORDA_LARG / 2), Z_PISO_COCKPIT + 18),
                (linhas(CORTES[0])[0] - BORDA_LARG / 2, Z_PISO_COCKPIT + 18)],
    CORTES[1]: [(0, 22), (-35, 50), (35, 50), (0, 80), (-55, 76), (55, 76)],
}
casco_furado = casco - union(furos_pino(CORTES[0], pinos[CORTES[0]]),
                             furos_pino(CORTES[1], pinos[CORTES[1]]))

grande = 2000
popa = casco_furado ^ box(-PLATAFORMA - 5, CORTES[0], -grande, grande, -grande, grande)
meio = casco_furado ^ box(CORTES[0], CORTES[1], -grande, grande, -grande, grande)
proa = casco_furado ^ box(CORTES[1], L + 5, -grande, grande, -grande, grande)

# ----------------------------------------------------------------------------
# PARA-BRISA
# ----------------------------------------------------------------------------
print("Gerando para-brisa e arco radar...")
def para_brisa():
    secs = []
    bs0 = linhas(X_COCKPIT_FIM)[0]
    W = bs0 - 3.0
    ys = np.linspace(-W, W, 61)
    for y in ys:
        u = abs(y) / W
        xb = X_COCKPIT_FIM + 6 - 32 * u ** 2.2          # curva em planta (envolve nas laterais)
        bs = linhas(xb)[0]
        zb = linhas(xb)[3] + 3.0 * (1 - min((y / bs) ** 2, 1)) - 1.0
        h = 25.0 - 6.0 * u ** 2
        rake = np.tan(np.radians(38))
        th = 1.8
        secs.append([[xb, y, zb], [xb - h * rake, y, zb + h],
                     [xb - h * rake - th, y, zb + h], [xb - th * 1.3, y, zb]])
    return loft(secs)

pb = para_brisa()
# aproveita a forma do casco para assentar a base do para-brisa sem frestas
pb = pb - casco

# ----------------------------------------------------------------------------
# ARCO RADAR (peça impressa deitada, sem suporte)
# ----------------------------------------------------------------------------
arco_m = arco_para_mundo(arco_local()) - casco - furos_arco
arco_print = mundo_para_arco(arco_m)

# ----------------------------------------------------------------------------
# BERÇO / SUPORTE DE EXPOSIÇÃO (2 peças)
# ----------------------------------------------------------------------------
def berco(xc):
    b = box(xc - 6, xc + 6, -80, 80, -30, 40)
    b = b - casco.translate([0, 0, 0.3])          # folga 0,3 mm
    b = b ^ box(xc - 6, xc + 6, -80, 80, -30, 40)
    return b

berco_popa = berco(110.0)
berco_proa = berco(400.0)

# ----------------------------------------------------------------------------
# EXPORTAÇÃO (cada peça já orientada para a mesa da impressora)
# ----------------------------------------------------------------------------
print("\nExportando STLs (orientação de impressão):")

def to_bed(m, rot):
    m = m.rotate(rot)
    (x0, y0, z0, x1, y1, z1) = m.bounding_box()
    return m.translate([-(x0 + x1) / 2, -(y0 + y1) / 2, -z0])

# casco: cada seção em pé sobre a face de corte (linhas do casco ficam verticais)
save(to_bed(popa, [0, 90, 0]), "01_casco_popa.stl")        # face x=190 na mesa
save(to_bed(meio, [0, 90, 0]), "02_casco_meio.stl")        # face x=380 na mesa
save(to_bed(proa, [0, -90, 0]), "03_casco_proa.stl")       # face x=380 na mesa
save(to_bed(pb, [0, 0, 0]), "04_para_brisa.stl")
save(to_bed(arco_print, [0, 0, 0]), "05_arco_radar.stl")
pino = mf.Manifold.cylinder(2 * PINO_PROF - 1.0, 1.45, 1.45, 24)
save(pino, "06_pino_alinhamento_x13.stl")
save(to_bed(berco_popa, [0, 90, 0]), "07_berco_popa.stl")
save(to_bed(berco_proa, [0, 90, 0]), "08_berco_proa.stl")

# montagem completa (somente para visualização)
montagem = union(casco, pb, arco_m)
tm = save(montagem, "00_montagem_completa_VISUALIZACAO.stl")
save(union(berco_popa, berco_proa), "00_bercos_VISUALIZACAO.stl")
print(f"\nComprimento total da montagem: {tm.bounds[1][0]-tm.bounds[0][0]:.1f} mm")
