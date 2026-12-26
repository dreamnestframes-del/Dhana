"""stills for the thumbnails.   usage: thumb.py name[,name] scale samples   -> build/thumb/name.png (scale 150 = 1080x1920)"""
import sys,os
names,SC,SM=sys.argv[1].split(','),sys.argv[2],sys.argv[3]
sys.argv=['scene.py','--frames','0:0:1','--scale',SC,'--samples',SM]
exec(compile(open('scene.py').read(),'scene.py','exec'))
def stairs(wide=False):
    state(int((SH['climb']['end']-.9)*FPS)); pipe_hidden(False); set_fluid(s_at_z(10.2)); x=3.9 ; person(x/RUN)
    if wide: r.resolution_x,r.resolution_y=1280,720; look((-2.6,-3.6,2.0),(8.2,1.6,5.2),62)
    else: look((-2.6,-1.9,2.3),(8.2,.85,6.35),56)
def th_jet(): state(972); JET.data.bevel_depth*=2.1; rlook((-1.0,-5.2,.95),(-.1,0,2.0),54)
def th_pots(): state(3420); rlook((-.3,-4.7,2.7),(0,.1,.75),52)
def th_pump(wide=False):
    state(3740)
    if wide: r.resolution_x,r.resolution_y=1280,720; rlook((-1.5,-6.6,2.0),(-1.25,0,1.5),36)
    else: rlook((-.5,-6.9,2.2),(.1,0,2.05),46)
os.makedirs('build/thumb',exist_ok=True)
for n in names:
    r.resolution_x,r.resolution_y=720,1280
    {'stairs':stairs,'stairsw':lambda:stairs(True),'jet':th_jet,'pots':th_pots,'pump':th_pump,'pumpw':lambda:th_pump(True)}[n](); cd.dof.use_dof=False; r.use_motion_blur=False; bpy.context.view_layer.update(); render(f'build/thumb/{n}.png'); print('THUMB',n,cam.location[:],flush=True)
