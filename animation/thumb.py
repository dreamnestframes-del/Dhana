"""Clean plate for the thumbnail: hook about to catch the glowing wire. usage: thumb.py out.png view scale samples"""
import sys,os
out,v,scl,spp=os.path.abspath(sys.argv[1]),sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
sys.argv=['film.py','/tmp','--list','1720']; import film as F
F.pose_t(71.6); hx=-.35; F.set_jet(F.X_(hx),0,2.0,1,.55,9); F.machinery(0,0,0,False,True); F.set_spark((hx,0,.05),True,.4); F.jlight((-14,9,11),3600)
c={'a':((-13.5,5.6,4.6),(3.5,-.3,1.7),50),'b':((-8.6,3.2,1.3),(3,-.75,2.75),62),'c':((-15,2.2,6.2),(4,-.3,1.5),46)}[v]; F._look(*c)
sc=F.sc; sc.render.resolution_x=1080; sc.render.resolution_y=1920; sc.render.resolution_percentage=scl; F.cy.samples=spp; F.cy.max_bounces=4; F.cy.denoising_quality='HIGH'; F.cy.denoising_prefilter='ACCURATE'
sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGB'; sc.render.threads_mode='FIXED'; sc.render.threads=2; sc.view_settings.exposure=.75; sc.render.filepath=out; F.bpy.ops.render.render(write_still=True)
