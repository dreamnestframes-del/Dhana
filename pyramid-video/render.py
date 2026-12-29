"""render.py <shot 01..20> <duration s> <outdir> [--still u1,u2 --w 960]"""
import sys, os, json, time, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenes; from lib import *
from bpy_extras.object_utils import world_to_camera_view as w2c
a = sys.argv[1:]; sid, D, out = a[0], float(a[1]), a[2]; still = [float(x) for x in a[a.index('--still')+1].split(',')] if '--still' in a else None
W = int(a[a.index('--w')+1]) if '--w' in a else 1280
sc = reset(); s = getattr(scenes, 's'+sid)(D); DN = int(os.environ.get('DENSE', 0)); K = 24 if DN else s.get('K', 3); N = int(math.ceil(D*K))+1; cam = sc.camera; cam.rotation_mode = 'QUATERNION'; pq = None; lab = []
sc.frame_start = 0; sc.frame_end = N
for f in range(-1, N+2):
    t = f/K; l, tg, le = s['cam'](t/D); cam.location = l; aim(cam, tg)
    if pq and pq.dot(cam.rotation_quaternion) < 0: cam.rotation_quaternion.negate()
    pq = cam.rotation_quaternion.copy(); cam.data.lens = le; cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f); cam.data.keyframe_insert('lens', frame=f)
    if s.get('anim'): s['anim'](t, f)
r = sc.render; r.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = s.get('spp', 10)
c.use_adaptive_sampling = True; c.adaptive_threshold = .08; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_quality = 'BALANCED'; c.denoising_prefilter = 'FAST'
c.max_bounces = 3; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 1; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False; c.use_light_tree = True
r.use_persistent_data = True; r.resolution_x = W; r.resolution_y = W*9//16; r.film_transparent = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = s.get('exposure', 0)
vl = sc.view_layers[0]; vl.use_pass_z = True; vl.use_pass_vector = True
os.makedirs(out, exist_ok=True); meta = dict(K=K, N=N, D=D, haze=s.get('haze'), cuts=s.get('cuts', []), labels=[])
def setfmt(k):
    i = r.image_settings
    if hasattr(i, 'media_type'): i.media_type = 'MULTI_LAYER_IMAGE' if k == 'exr' else 'IMAGE'
    if k == 'exr': i.file_format = 'OPEN_EXR_MULTILAYER'; i.color_depth = '16'; i.exr_codec = 'DWAA'
    else: i.file_format = 'PNG'; i.color_mode = 'RGB'; i.color_depth = '8'; i.compression = 30
if still:
    setfmt('png')
    for u in still:
        sc.frame_set(round(u*(N-1))); r.filepath = f'{out}/s{sid}_{int(u*100):03d}.png'; t = time.time(); bpy.ops.render.render(write_still=True); print('STILL', sid, u, round(time.time()-t, 1), flush=True)
    sys.exit()
for f in range(N):
    sc.frame_set(f); pts = [[*w2c(sc, cam, Vector(q[1]))] for q in s.get('labels', [])]; meta['labels'].append(pts)
meta['text'] = [(q[0], q[2], q[3]) for q in s.get('labels', [])]; json.dump(meta, open(f'{out}/meta.json', 'w'))
t = time.time(); n = 0
for f in range(min(N, DN) if DN else N):   # DENSE=n: only the first n frames, at the full 24 fps
    p = f'{out}/{f:04d}'
    if os.path.exists(p+'.exr') and os.path.exists(p+'.png'): continue
    sc.frame_set(f); setfmt('exr'); r.filepath = p+'.exr'; bpy.ops.render.render(write_still=True)
    setfmt('png'); bpy.data.images['Render Result'].save_render(p+'.tmp.png', scene=sc); os.rename(p+'.tmp.png', p+'.png'); n += 1
    print('F', sid, f, N, round((time.time()-t)/n, 2), flush=True)
