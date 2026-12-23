"""Night / dawn look built on scene.py. usage: night.py shot out.png [scale] [samples]
shots: cockpit wide hook engine skijump"""
import sys,os
SHOT,OUT=sys.argv[1:3]; SCALE=int(sys.argv[3]) if len(sys.argv)>3 else 40; SPP=int(sys.argv[4]) if len(sys.argv)>4 else 16
HERE=os.path.dirname(os.path.abspath(__file__))
import json,tempfile
# fixed-length stand-in timing so scene.pose() can be sampled before the real voice exists
ids=['approach','hook','cutaway','piston','stop','bolter','outro']; tf=tempfile.mktemp('.json')
json.dump(dict(total=70,shots=[dict(id=i,start=k*10,end=k*10+10,caps=[]) for k,i in enumerate(ids)]),open(tf,'w'))
sys.argv=['scene.py',tf,tempfile.mkdtemp(),'--frames','0:0:1']
exec(compile(open(HERE+'/scene.py').read().split('import time\nfor f in fr')[0],'scene.py','exec'))
NIGHT=SHOT!='skijump'

# ---- put the island on the starboard side, as on real carriers: mirror the ship across Y
MIR=bpy.data.objects.new('MIR',None); col.objects.link(MIR); MIR.scale=(1,-1,1)
for o in list(col.objects):
    if o.parent or o in(MIR,jet,SEA,far,cam) or o.type=='LIGHT': continue
    if o.name.startswith('parked'): o.location.y*=-1; o.rotation_euler.z*=-1; continue
    if o.type=='FONT': bpy.context.view_layer.update(); o.matrix_local=o.matrix_local@Matrix.Diagonal((-1,1,1,1))
    o.parent=MIR
_look=look
def look(p,t,*a,**k): _look((p[0],-p[1],p[2]),(t[0],-t[1],t[2]),*a,**k)
key.location.y*=-1; key.rotation_quaternion=(key.location-Vector((9,-YM,-9))).to_track_quat('Z','Y')

# ---- richer materials
def nodes(m): nt=M[m].node_tree; return nt,nt.nodes['Principled BSDF'],nt.nodes.new,nt.links.new
nt,b,N,L=nodes('deck')      # wet deck: puddles + tyre-rubber streaks along the runway
tc=N('ShaderNodeTexCoord'); n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=.33; n.inputs['Detail'].default_value=6; L(tc.outputs['Object'],n.inputs['Vector'])
r=N('ShaderNodeMapRange'); r.inputs[1].default_value=.42; r.inputs[2].default_value=.6; r.inputs[3].default_value=.07 if NIGHT else .3; r.inputs[4].default_value=.42 if NIGHT else .7
L(n.outputs[0],r.inputs[0]); L(r.outputs[0],b.inputs['Roughness'])
for k in nt.nodes:
    if k.type=='BUMP': k.inputs['Strength'].default_value=.16 if NIGHT else .4
old=b.inputs['Base Color'].links[0].from_socket; mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.02,1.3,1); s2=N('ShaderNodeTexNoise'); s2.inputs['Scale'].default_value=1; s2.inputs['Detail'].default_value=4
L(tc.outputs['Object'],mp.inputs[0]); L(mp.outputs[0],s2.inputs['Vector']); q=N('ShaderNodeMapRange'); q.inputs[1].default_value=.4; q.inputs[2].default_value=.62; q.inputs[3].default_value=.45; q.inputs[4].default_value=1.25
L(s2.outputs[0],q.inputs[0]); ml=N('ShaderNodeVectorMath'); ml.operation='SCALE'; L(old,ml.inputs[0]); L(q.outputs[0],ml.inputs['Scale']); L(ml.outputs[0],b.inputs['Base Color'])
for nm in('body','trim'):   # aircraft panel lines and grime
    nt,b,N,L=nodes(nm); tc=N('ShaderNodeTexCoord'); sp=N('ShaderNodeSeparateXYZ'); ad=N('ShaderNodeMath'); cb=N('ShaderNodeCombineXYZ')
    L(tc.outputs['Object'],sp.inputs[0]); L(sp.outputs[1],ad.inputs[0]); L(sp.outputs[2],ad.inputs[1]); L(sp.outputs[0],cb.inputs[0]); L(ad.outputs[0],cb.inputs[1])
    bk=N('ShaderNodeTexBrick'); bk.inputs['Scale'].default_value=1; bk.inputs['Mortar Size'].default_value=.009; bk.inputs['Brick Width'].default_value=1.7; bk.inputs['Row Height'].default_value=.8
    bk.inputs['Color1'].default_value=(1,1,1,1); bk.inputs['Color2'].default_value=(.86,.88,.9,1); bk.inputs['Mortar'].default_value=(.3,.3,.32,1); L(cb.outputs[0],bk.inputs['Vector'])
    g=N('ShaderNodeTexNoise'); g.inputs['Scale'].default_value=1.4; g.inputs['Detail'].default_value=8; L(tc.outputs['Object'],g.inputs['Vector']); gr=N('ShaderNodeMapRange'); gr.inputs[1].default_value=.35; gr.inputs[2].default_value=.65; gr.inputs[3].default_value=.62; gr.inputs[4].default_value=1.1; L(g.outputs[0],gr.inputs[0])
    m1=N('ShaderNodeVectorMath'); m1.operation='SCALE'; L(bk.outputs[0],m1.inputs[0]); L(gr.outputs[0],m1.inputs['Scale'])
    m2=N('ShaderNodeVectorMath'); m2.operation='MULTIPLY'; m2.inputs[1].default_value=(.33,.37,.42) if nm=='body' else (.2,.23,.27); L(m1.outputs[0],m2.inputs[0]); L(m2.outputs[0],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.27 if NIGHT else .4
# rust and weathering on the hull
for nm in('hull','panel'):
    nt,b,N,L=nodes(nm); b.inputs['Roughness'].default_value=.38
    tc=N('ShaderNodeNewGeometry'); sp=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Position'],sp.inputs[0]); cb=N('ShaderNodeCombineXYZ'); L(sp.outputs[0],cb.inputs[0]); L(sp.outputs[2],cb.inputs[1])
    bk=N('ShaderNodeTexBrick'); bk.inputs['Scale'].default_value=1; bk.inputs['Mortar Size'].default_value=.025; bk.inputs['Brick Width'].default_value=5.2; bk.inputs['Row Height'].default_value=2.3
    bk.inputs['Color1'].default_value=(.15,.18,.22,1); bk.inputs['Color2'].default_value=(.18,.21,.25,1); bk.inputs['Mortar'].default_value=(.06,.07,.085,1); L(cb.outputs[0],bk.inputs['Vector'])
    mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.75,.75,.07); L(tc.outputs['Position'],mp.inputs[0]); rn=N('ShaderNodeTexNoise'); rn.inputs['Scale'].default_value=1.1; rn.inputs['Detail'].default_value=7; L(mp.outputs[0],rn.inputs['Vector'])
    rm=N('ShaderNodeMapRange'); rm.inputs[1].default_value=.57; rm.inputs[2].default_value=.78; rm.inputs[4].default_value=.5; L(rn.outputs[0],rm.inputs[0])
    mx=N('ShaderNodeMixRGB'); mx.inputs[2].default_value=(.13,.055,.025,1); L(rm.outputs[0],mx.inputs[0]); L(bk.outputs[0],mx.inputs[1]); L(mx.outputs[0],b.inputs['Base Color'])
b=M['sea'].node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=.07

# ---- extra emissive materials and lights
for k,c,e in(('Lw',(1,.86,.62),40),('Lg',(.05,1,.35),30),('La',(1,.45,.04),60),('Lb',(.1,.35,1),40),('Lr',(1,.05,.03),40),('hud',(.1,1,.35),3),('scr',(.1,.8,1),2.2),('scr2',(1,.6,.1),2)): M[k]=mat(k,c,.5,0,e)
M['pit']=mat('pit',(.018,.02,.023),.55,.1); M['btn']=mat('btn',(.09,.1,.11),.4,.2)
def bulb(p,m,r=.14): o=torus(p,r*.5,r*.5,m,(0,0,1),n=8,k=6); return o
def spot(p,t,e,ang,c=(1,.88,.7),size=.4):
    o=light('AREA',e,loc=p,c=c,size=size); o.data.spread=math.radians(ang); o.rotation_mode='QUATERNION'; o.rotation_quaternion=(Vector(p)-Vector(t)).to_track_quat('Z','Y'); return o
if NIGHT:
    for i in range(34):
        x=X0+3+i*6.8
        for y in(-12.9,12.9): bulb((x,y,.12),'Lw',.13)
        if i%2==0: bulb((x,0,.06),'Lg',.1)
    for i in range(17): bulb((X0+.0,-15+i*2,-.3),'Lr' if i%2 else 'Lw',.14)
    for i in range(22): bulb((X0+4+i*8.2,-YC-.2,-.5),'Lb',.12)
    for x,tx in((40,5),(48,48),(56,95)): spot((x,-24,17),(tx,4,0),5200,95)
    for x in(-60,-20): spot((x,-33,9),(x+6,0,0),2300,110,(.75,.86,1))
    bulb((49,-27,29.3),'Lr',.4); bulb((49,-27,22),'Lw',.25)
    M['win'].node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(1,.62,.25,1); M['win'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=1.6
# optical landing aid ("meatball") on the port deck edge
box((-28,16.3,1.3),(.5,5.6,1.2),'dark',bevel=.08); box((-28,16.3,2.2),(.6,1.0,4.2),'dark',bevel=.08)
for i in range(4):
    for s in(-1,1): bulb((-28.35,16.3+s*(1.0+i*.5),1.3),'Lg',.2)
BALL=bulb((-28.4,16.3,1.3),'La',.36)
# ski-jump bow: flared and rounded, replaces the straight prow
for o in MIR.children:
    if o.name.startswith('hull') and o.type=='MESH':
        for q in o.data.vertices:
            if q.co.x>112: q.co.x=112
ZR=lambda x:6.2*max(0,(x-112)/53)**2.0
YB,HB=-8.5,25.65
def bow(i,t):
    if i<=10: return 112+27*i/10,HB
    u=(i-10)/22; u=1-(1-u)**1.7; L_=lerp(31,21,t**.8); return 139+L_*u,HB*max(0,1-u**lerp(2.6,1.35,t))**lerp(.62,.95,t)
NT=10; v=[]; top=[]
for i in range(33):
    xt,ht=bow(i,0); top.append((xt,ht))
    for j in range(NT+1):
        t=j/NT; x,h=bow(i,t); z=lerp(ZR(xt),-21,t)
        v+=[(x,YB-h,z),(x,YB+h,z)]
W_=2*(NT+1); f=[(i*W_+2*j+k,i*W_+2*j+2+k,(i+1)*W_+2*j+2+k,(i+1)*W_+2*j+k) for i in range(32) for j in range(NT) for k in(0,1)]
mesh('bow',v,f,'hull',smooth=True)
v=[(x,YB+s_*h,ZR(x)+.03) for x,h in top for s_ in(-1,1)]; mesh('ramp',v,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(32)],'deck')
for s_ in(-1,1): path([(x,YB+s_*h,ZR(x)) for x,h in top],.22,'panel')
def wid(x):
    for (x0,h0),(x1,h1) in zip(top,top[1:]):
        if x0<=x<=x1: return lerp(h0,h1,(x-x0)/max(x1-x0,1e-6))
    return 0
for y,m,wd in((-12.5,'white',.28),(12.5,'white',.28),(0,'yellow',.4)):
    X_=[112+k for k in range(58) if abs(y-YB)<wid(112+k)-.5]
    vv=[(x,y+k*wd/2,ZR(x)+.06) for x in X_ for k in(-1,1)]; mesh('rl',vv,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(X_)-1)],m)
# wake: broken foam around and behind the hull
fm=bpy.data.materials.new('wake'); fm.use_nodes=True; nt=fm.node_tree; nt.nodes.clear(); N=nt.nodes.new; L=nt.links.new; M['wake']=fm
o_=N('ShaderNodeOutputMaterial'); mx_=N('ShaderNodeMixShader'); t_=N('ShaderNodeBsdfTransparent'); d_=N('ShaderNodeBsdfDiffuse'); d_.inputs[0].default_value=(.6,.7,.75,1)
at=N('ShaderNodeAttribute'); at.attribute_name='foam'; tc=N('ShaderNodeTexCoord'); n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=.35; n.inputs['Detail'].default_value=9; n.inputs['Roughness'].default_value=.68; L(tc.outputs['Object'],n.inputs['Vector'])
ad=N('ShaderNodeMath'); L(n.outputs[0],ad.inputs[0]); L(at.outputs['Fac'],ad.inputs[1]); mr=N('ShaderNodeMapRange'); mr.inputs[1].default_value=.98; mr.inputs[2].default_value=1.25; mr.inputs[4].default_value=.85; L(ad.outputs[0],mr.inputs[0])
L(mr.outputs[0],mx_.inputs[0]); L(t_.outputs[0],mx_.inputs[1]); L(d_.outputs[0],mx_.inputs[2]); L(mx_.outputs[0],o_.inputs[0])
import mathutils
nx,ny=170,70; vs=[];fo=[]
for i in range(nx+1):
    for j in range(ny+1):
        x=-420+i/nx*600; y=-70+j/ny*140; hw=26 if x<139 else lerp(26,8,(x-139)/26); dd=abs(y+8.5)-hw if x<165 else 9+(x-165)
        a=math.exp(-max(dd,0)/6)*.62 if x>X0 else .66*math.exp((x-X0)/170)*math.exp(-(max(0,abs(y+8)-20-(X0-x)*.07)/7)**2)
        vs.append((x,y,-18.0)); fo.append(a)
wk=mesh('wk',vs,[(i*(ny+1)+j,i*(ny+1)+j+1,(i+1)*(ny+1)+j+1,(i+1)*(ny+1)+j) for i in range(nx) for j in range(ny)],'wake',smooth=True)
at_=wk.data.attributes.new('foam','FLOAT','POINT'); at_.data.foreach_set('value',fo)
# wake follows the wave surface
sw=wk.modifiers.new('s','SHRINKWRAP') if False else None

# ---- sky
def sky(cols,cloud,cf,strength):
    nt=w.node_tree; rp=[k for k in nt.nodes if k.type=='VALTORGB'][0]
    for el,c in zip(rp.color_ramp.elements,cols): el.color=(*c,1)
    mix=[k for k in nt.nodes if k.type in('MIX_RGB','MIX')][0]; mix.inputs[2].default_value=(*cloud,1)
    [k for k in nt.nodes if k.type=='MATH'][0].inputs[1].default_value=cf; nt.nodes['Background'].inputs[1].default_value=strength
if NIGHT: sky([(.035,.06,.10),(.03,.05,.09),(.018,.032,.065),(.01,.018,.04),(.004,.008,.02)],(.09,.12,.18),.85,.8)
else: sky([(1,.55,.25),(.95,.5,.3),(.5,.42,.45),(.2,.3,.48),(.07,.15,.33)],(1,.66,.45),.75,.85)
if not NIGHT: M['farsea'].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.30,.22,.19,1)
def finish_pose():
    if NIGHT: sun.data.energy=.35; sun.data.color=(.55,.7,1); sun.rotation_quaternion=Vector((-.5,.45,.6)).to_track_quat('Z','Y'); sc.view_settings.exposure=max(.75,sc.view_settings.exposure)
    else: sun.data.energy=4.5; sun.data.color=(1,.72,.45); sun.rotation_quaternion=Vector((.55,.75,.28)).to_track_quat('Z','Y')
def dof(d,fs): cd.dof.use_dof=True; cd.dof.focus_distance=d; cd.dof.aperture_fstop=fs
F=lambda i,u:int((ids.index(i)*10+u*10)*24)

def cockpit(E):
    """interior in camera space: eye at origin, +X forward"""
    def P(o): o.parent=E; return o
    P(box((1.02,0,-.55),(.5,1.25,.36),'pit',bevel=.05)); P(box((.86,0,-.40),(.42,.95,.07),'pit',bevel=.03))
    for s in(-1,1):
        P(box((.45,s*.55,-.62),(1.3,.24,.4),'pit',bevel=.04))
        for i in range(12): P(box((.2+.07*(i%6),s*(.49+.09*(i//6)),-.41),(.035,.05,.02),'btn' if i%5 else ('Lg' if s>0 else 'scr2'),bevel=.006))
    # displays, tilted to the eye
    for y,mm in((-.27,'scr'),(0,'hud'),(.27,'scr')):
        g=bpy.data.objects.new('mfd',None); col.objects.link(g); g.parent=E; g.location=(.755,y,-.56); g.rotation_euler=(0,math.radians(18),0)
        box((.01,0,0),(.03,.235,.235),'btn',g,bevel=.012); box((-.008,0,0),(.004,.19,.19),'glass',g)
        def ln(pts,r=.0012,m=mm): o=path(pts,r,m,res=2); o.parent=g
        if y: 
            for R_ in(.03,.06,.085): ln([(-.012,R_*cos(a*pi/20),R_*sin(a*pi/20)) for a in range(41)],.0009)
            ln([(-.012,0,-.085),(-.012,0,.085)]); ln([(-.012,-.085,0),(-.012,.085,0)]); ln([(-.012,0,0),(-.012,.05*(1 if y>0 else -1),.065)],.002)
            for a,b_ in((.03,.04),(-.05,.02),(.02,-.05)): t_=box((-.012,a,b_),(.001,.008,.008),'scr2',g)
        else:
            ln([(-.012,-.08,.012),(-.012,.08,-.004)],.0018)
            for z in(-.06,-.035,.04,.065): ln([(-.012,-.03,z),(-.012,.03,z)])
            ln([(-.012,-.022,0),(-.012,-.006,0),(-.012,0,-.008),(-.012,.006,0),(-.012,.022,0)],.002,'scr2')
        for i in range(5):
            for z in(-.106,.106): box((-.008,-.08+i*.04,z),(.01,.02,.012),'pit',g,bevel=.002)
    # HUD combiner
    P(box((.8,0,-.32),(.2,.2,.1),'pit',bevel=.02)); 
    for s in(-1,1): P(cyl((.82,s*.125,-.33),(.86,s*.125,.03),.006,'btn'))
    gl=P(box((.84,0,-.14),(.004,.245,.34),'tube')); gl.rotation_euler=(0,math.radians(6),0)
    def hl(pts,r=.0011): P(path(pts,r,'hud',res=2))
    X=.835
    hl([(X,.018*cos(a*pi/12),-.105+.018*sin(a*pi/12)) for a in range(25)]); hl([(X,.018,-.105),(X,.045,-.105)]); hl([(X,-.018,-.105),(X,-.045,-.105)]); hl([(X,0,-.087),(X,0,-.07)])
    for z in(-.03,-.17,-.225):
        for s in(-1,1): hl([(X,s*.03,z),(X,s*.075,z),(X,s*.075,z-.008)])
    for s in(-1,1):
        for i in range(9): hl([(X,s*.112,-.2+i*.02),(X,s*(.100 if i%4==0 else .106),-.2+i*.02)],.0008)
    for tx,y in(('240',.088),('120',-.088)):
        o=text(tx,.026,'hud',E,Matrix.Translation((X,y,-.25))@Matrix(((0,0,-1),(-1,0,0),(0,1,0))).to_4x4())
        o.data.extrude=.0003
    # canopy bow and rails
    P(path([(1.0,.60*cos(a*pi/30),-.42+.98*sin(a*pi/30)) for a in range(31)],.028,'pit')); 
    for s in(-1,1): P(path([(1.0,s*.60,-.40),(-.2,s*.62,-.36)],.03,'pit'))
    for s in(-1,1): P(cyl((.97,s*.30,.42),(.97,s*.30,.47),.018,'btn'))
    g1=light('AREA',.5,loc=(0,0,0),c=(.35,1,.6),size=.3); g1.parent=E; g1.location=(.45,0,-.25); g1.rotation_euler=(0,math.radians(-60),0)

if SHOT=='cockpit':
    pose(F('approach',.1)); machinery(0,0,0,False,True)
    for o in[jet]+list(jet.children_recursive): o.hide_render=True
    E=bpy.data.objects.new('eye',None); col.objects.link(E); E.location=(-235,0,24); E.rotation_euler=(math.radians(5),math.radians(4),0); cockpit(E)
    bpy.context.view_layer.update(); mw=E.matrix_world; _look(mw@Vector((0,0,0)),mw@Vector((1,0,-.13)),64); cam.rotation_quaternion=mw.to_quaternion()@Vector((-1,0,.13)).to_track_quat('Z','Y')
elif SHOT=='wide':
    pose(F('outro',.5)); set_jet(-92,15,7,1,.35,3); _look((-190,52,25),(-42,-11,3),52); sc.view_settings.exposure=1.25
    spot((-128,10,2),(X0,-8,-9),1700,120,(1,.8,.55),3); spot((-120,30,24),(-90,0,15),3000,70,(.7,.85,1),3)
    for i in range(5): spot((X0+1+i*22,18.6,-.8),(X0+1+i*22,17.6,-19),260,140,(1,.72,.42),.5)
elif SHOT=='hook':
    pose(F('hook',.86)); dof(6.2,2.2)
elif SHOT=='engine':
    pose(F('cutaway',.92)); key.data.energy=5200; key.data.color=(.45,.75,1)
    b=M['fluid'].node_tree.nodes['Principled BSDF']; b.inputs['Emission Strength'].default_value=.45
    spot((-6,40,6),(6,-YM,-8),2600,120,(1,.6,.35),2)
elif SHOT=='skijump':
    pose(F('outro',.5)); xj=172; set_jet(xj,9.2,17,0,1,3); _look((226,54,17),(155,-5,3.5),44); sc.view_settings.exposure=.65
finish_pose(); sc.render.resolution_x=1080; sc.render.resolution_y=1920; sc.render.resolution_percentage=SCALE; cy.samples=SPP; cy.max_bounces=5; cy.glossy_bounces=3
cy.denoising_quality='HIGH'; cy.denoising_prefilter='ACCURATE'; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGB'
sc.render.filepath=os.path.abspath(OUT); bpy.ops.render.render(write_still=True); print('DONE',SHOT)
