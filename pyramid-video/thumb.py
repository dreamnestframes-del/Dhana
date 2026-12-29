"""thumb.py <out.png> [width samples]: thumbnail picture, the pyramid split in two with its chambers glowing"""
import sys, math
from scenes import *; from lib import *; import lib
out = sys.argv[1]; W = int(sys.argv[2]) if len(sys.argv) > 2 else 1920; spp = int(sys.argv[3]) if len(sys.argv) > 3 else 48
# chambers and passages drawn larger than scale so they read at thumbnail size
def grow(p, k): c = np.mean(p, 0); return [tuple(c+(np.array(q)-c)*k) for q in p]
def up(p, kz, ky=1.): y0 = np.mean(p, 0)[0]; z0 = min(q[1] for q in p); return [(y0+(q[0]-y0)*ky, z0+(q[1]-z0)*kz) for q in p]
X = dict(desc=band(ENT, DB, 2.2), asc=band(JN, GS, 2.2), qp=band((GS[0]+1, GS[1]), (0, GS[1]), 1.9), queen=up(SH['queen'], 1.5, 1.8), sub=grow(SH['sub'], 1.6), gal=up(SH['gal'], 1.35), king=up(SH['king'], 1., 1.5), void=grow(VOID, 1.15))
for i in range(5): X['r%d' % i] = up(SH['r%d' % i], 1., 1.5)
sc = reset(); fr, hot = cutaway(front=True, extra=tuple(X.items()), warm=7.)
fr[0].location = (60, -148, 0); fr[0].rotation_euler[2] = math.radians(-30); fr[1].location = (0, 0, -130)
sky(1.2, 150, .075, turb=2.4); sun(22, -12, 1.5, (1, .72, .46), .03); sun(5, 150, 1.6, (1, .42, .2), .03); light('SPOT', (260, -60, 60), 7e5, (1, .66, .36), 6, target=(100, -130, 40), spot=1.1); light('AREA', (230, 40, 120), 6e4, (.45, .6, 1), 110, target=(0, 0, 50))
vm = hot['void'].node_tree.nodes['Principled BSDF']; vm.inputs['Emission Color'].default_value = (.08, .5, 1, 1); vm.inputs['Emission Strength'].default_value = 1.6; c = np.mean(VOID, 0); light('POINT', (5, *c), 9000, (.15, .6, 1), 2.)
light('POINT', (7, -12, KZ+3), 26000, (1, .5, .18), 1.5); light('POINT', (7, 20, GS[1]+20), 16000, (1, .5, .18), 1.5); light('POINT', (6, 0, DB[1]+2), 16000, (1, .4, .15), 1.5)
cam = sc.camera; cam.location = (280, 24, 40); aim(cam, (0, -30, 44)); cam.data.lens = 32
d = Vector((-1, -.06, 0)).normalized(); side = Vector((-d.y, d.x, 0))   # an onlooker close to the camera, seen from behind
q = cam.location+d*5.2-side*float(sys.argv[4] if len(sys.argv) > 4 else 2.0); person('stand', (q.x, q.y, q.z-2.45), math.pi, scale=1.); light('AREA', (q.x-3, q.y+2.5, q.z+1.5), 160, (1, .55, .2), 1.5, target=tuple(q))
r = sc.render; r.engine = 'CYCLES'; k = sc.cycles; k.device = 'CPU'; k.samples = spp; k.use_denoising = True; k.denoiser = 'OPENIMAGEDENOISE'; k.max_bounces = 4; k.sample_clamp_indirect = 5; k.use_light_tree = True
r.resolution_x = W; r.resolution_y = W*9//16; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .1
r.image_settings.file_format = 'PNG'; r.filepath = out; bpy.ops.render.render(write_still=True)
