import sys, numpy as np, trimesh, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

def draw(ax, tm, color, elev, azim):
    tris = tm.vertices[tm.faces]
    n = tm.face_normals
    az, el = np.radians(azim), np.radians(elev)
    light = np.array([np.cos(el)*np.cos(az)+0.3, np.cos(el)*np.sin(az)-0.4, np.sin(el)+0.6]); light/=np.linalg.norm(light)
    sh = np.clip(n @ light, 0, 1)*0.7 + 0.3
    cols = np.array(matplotlib.colors.to_rgb(color))[None,:]*sh[:,None]
    pc = Poly3DCollection(tris, facecolors=np.clip(cols,0,1), linewidths=0)
    ax.add_collection3d(pc)

def view(meshes, fname, elev, azim, title):
    fig = plt.figure(figsize=(12, 6), dpi=110)
    ax = fig.add_subplot(111, projection="3d")
    allv = np.vstack([m.vertices for m,_ in meshes])
    for m,c in meshes: draw(ax, m, c, elev, azim)
    mn, mx = allv.min(0), allv.max(0); ctr=(mn+mx)/2; r=(mx-mn).max()/2
    ax.set_xlim(ctr[0]-r,ctr[0]+r); ax.set_ylim(ctr[1]-r,ctr[1]+r); ax.set_zlim(ctr[2]-r*0.6,ctr[2]+r*0.6)
    ax.set_box_aspect((1,1,0.6)); ax.view_init(elev, azim); ax.set_axis_off()
    ax.set_title(title)
    plt.tight_layout(); plt.savefig(fname, bbox_inches="tight"); plt.close()

L=lambda f: trimesh.load("stl/"+f)
mont = L("00_montagem_completa_VISUALIZACAO.stl")
ber = L("00_bercos_VISUALIZACAO.stl")
sc=[(mont,"#e8e8ea"),(ber,"#5a4632")]
view(sc,"previas/previa_3-4_frente.png",18,-35,"Schaefer Phantom 345 — maquete 600 mm")
view(sc,"previas/previa_3-4_popa.png",22,-140,"Schaefer Phantom 345 — 3/4 popa")
view([(mont,"#e8e8ea")],"previas/previa_lateral.png",0,-90,"Vista lateral")
view([(mont,"#e8e8ea")],"previas/previa_topo.png",89,-90,"Vista superior")
view([(mont,"#e8e8ea")],"previas/previa_fundo.png",-30,-60,"Fundo (casco V / frisos)")
