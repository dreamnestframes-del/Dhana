"""Thumbnail plates from one camera: closed drum and cut-open drum.  thumb.py <work> <out dir> <res%> <spp> <shut|open>"""
import sys; W_,OUT,RES,SPP,KIND=sys.argv[1:6]; sys.argv=['x','thumb',W_]
from scenes import *
import scenes as sc_
CAM=((-4.4,-8.2,1.9),(-1.0,0,2.95),51)
@scene('thumb','site',[(0,1,[(0,)+CAM,(1,)+CAM])])
class _:
    def init():
        if KIND=='open': cutaway_init()
        else: present(8); m.set_wipe(-100)
    def upd(t,D):
        spin(.9)
        if KIND=='open':
            for o,u,f,r,p,q in S.st: x,g=loop_pos(p+.45,q); stone(o,x,g,r*1.15,p+1.8)
load('thumb'); S.id='thumb'; setup(int(RES),int(SPP)); S.sc.view_settings.exposure=.25
S.sc.cycles.adaptive_threshold=.02; S.sc.render.image_settings.quality=98
if KIND=='open':
    m.light('AREA',(-1.2,-2.6,4.2),(-1.0,0,2.0),120,1.6,(1,.62,.28)); m.light('AREA',(-3.2,-2.4,2.4),(-.6,.3,2.2),60,1,(1,.75,.45))
camera(SC['thumb'],0); SC['thumb']['upd'](0,1); S.sc.render.filepath=f'{OUT}/plate_{KIND}.jpg'; bpy.ops.render.render(write_still=True)
