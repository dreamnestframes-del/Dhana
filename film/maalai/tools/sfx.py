import sys,os
sys.path.insert(0,".")
src=open("sfx.py").read();src=src[:src.index("D=169/24")].replace('f"sfx{k}.wav"','f"m2/s{k}.wav"');exec(src)
def new(D):n,t=T(D);return n,t,[np.zeros(n),np.zeros(n)]
def cricket(o,D,g):
    for p,f,ph in((.2,4300,0.),(.8,4750,.37),(.5,3900,.7)):
        s=ph
        while s<D-.5:
            for i in range(4):
                n,u=T(.035);pan(o,s+i*.05,g*np.sin(2*np.pi*f*u)*np.sin(np.pi*u/.035)**2,p)
            s+=r.uniform(.55,.8)
def bell(o,s,g,f=620,p=.5):
    n,u=T(4)
    pan(o,s,g*sum(a*np.sin(2*np.pi*f*m*u)*np.exp(-u*d) for m,a,d in((.5,.4,.8),(1,1,1.1),(2.01,.6,1.8),(2.76,.45,2.6),(4.1,.3,4),(5.4,.2,6)))*np.minimum(u/.003,1),p)
def coin(o,s,g,p=.5):
    n,u=T(.5);f=r.uniform(3200,4300)
    pan(o,s,g*sum(a*np.sin(2*np.pi*f*m*u)*np.exp(-u*d) for m,a,d in((1,1,13),(1.47,.7,17),(2.09,.5,24)))*np.minimum(u/.001,1),p)
def go(k,D,fn,wet=.12,dec=3):
    n,t,o=new(D);fn(o,n,t,D);rev(o,wet,dec);save(k,o)
def thud(o,s,g):
    n,u=T(.35);pan(o,s,g*np.sin(2*np.pi*(48+30*np.exp(-u*25))*u)*np.exp(-u*14),.5)
W=lambda o,t,g:wind(o,t,g)
go("01",7,lambda o,n,t,D:(W(o,t,.008),cricket(o,D,.02)))
go("02",7,lambda o,n,t,D:(W(o,t,.012),cricket(o,D,.026)))
go("03",7,lambda o,n,t,D:(W(o,t,.01),bird(o,2.6,.8,2300)))
go("04",8,lambda o,n,t,D:(W(o,t,.006),bell(o,.15,.05),bell(o,4.6,.03,780,.7)),.25,2)
go("05",7,lambda o,n,t,D:(W(o,t,.006),[bell(o,s,.05,700,.6) for s in(.3,1.0,1.7,2.4)]),.3,2)
def d6(o,n,t,D):
    W(o,t,.022)
    for c in(0,1):
        e=np.minimum(t/.05,1)*np.exp(-t*1.9);o[c]+=.10*nz(n,500,6000)*e+.05*nz(n,150,700)*e
    [drop(o,s,.07) for s in np.sort(r.uniform(.6,D,34))];bird(o,1.8,.2,2700);bird(o,3.1,.85,3100)
go("06",7,d6)
go("07",9,lambda o,n,t,D:(W(o,t,.008),cricket(o,D,.014),[(thud(o,s,.13),thud(o,s+.24,.09)) for s in np.arange(1.8,5,.95)]))
go("09",7,lambda o,n,t,D:(W(o,t,.006),bird(o,.4,.2,2900),bird(o,3.3,.8,2500),coin(o,2.0,.07),coin(o,2.16,.04,.6)))
go("10",7,lambda o,n,t,D:(W(o,t,.02),[bird(o,s,p,f) for s,p,f in((.3,.2,2900),(1.5,.85,2300),(2.8,.35,3300))],bell(o,2.4,.012,560,.7)),.25,2)
go("11",7,lambda o,n,t,D:(W(o,t,.006),bell(o,1.3,.045,620)),.3,2)
go("12",9,lambda o,n,t,D:(W(o,t,.008),cricket(o,D,.016),[step(o,s,0) for s in np.arange(4.3,7,.62)]))
go("08",6,lambda o,n,t,D:(W(o,t,.004),[coin(o,s,r.uniform(.03,.07),r.uniform(.3,.7)) for s in np.sort(np.r_[.3,r.uniform(.35,1.7,14)])]))
go("13",7,lambda o,n,t,D:(W(o,t,.008),[bird(o,s,p,f) for s,p,f in((.2,.2,2800),(1.9,.8,2400))]))
go("14",9,lambda o,n,t,D:(W(o,t,.02),[step(o,s,0) for s in np.arange(.4,D-1,.6)],[step(o,s,0) for s in np.arange(.55,D-1,.45)],[bird(o,s,p,f) for s,p,f in((.5,.2,2900),(2.2,.85,2300),(4.2,.3,3300),(6,.7,2600))]))
