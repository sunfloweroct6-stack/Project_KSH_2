import os; os.makedirs('assets', exist_ok=True); os.makedirs('build', exist_ok=True)  # run from the repo root
import numpy as np, json, subprocess, wave, os
sr=44100;BPM=144;step=60/BPM/4;bar=step*16;BARS=90;DUR=BARS*bar;N=int((DUR+4)*sr)
rng=np.random.default_rng(11)
z=lambda:np.zeros(N,np.float32)
lL,lR,aL,aR,bs,dr,pL,pR,fL,fR=[z() for _ in range(10)]
def mix_in(b,t0,s,g=1.0):
    i=int(round(t0*sr))
    if i<0 or i>=len(b):return
    j=min(len(b),i+len(s));b[i:j]+=(s[:j-i]*g).astype(np.float32)
def mix_st(L,R,t0,s,g=1.0,pan=.5):
    mix_in(L,t0,s,g*np.cos(pan*np.pi/2)*1.414);mix_in(R,t0,s,g*np.sin(pan*np.pi/2)*1.414)
mtof=lambda m:440.0*2**((m-69)/12)
tt=lambda d:np.arange(int(d*sr))/sr
T=lambda g,s:(g*16+s)*step
def adsr(t,ln,a=.004,dec=.2,sus=.7,rel=.05):
    return np.minimum(1,t/a)*(sus+(1-sus)*np.exp(-t/dec))*np.where(t>ln,np.exp(-(t-ln)/rel),1.0)
def sawadd(f,t,maxf,pw=1.0):
    nh=int(max(1,min(40,maxf//f)));return sum(np.sin(2*np.pi*k*f*t)/k**pw for k in range(1,nh+1))
def organ(f,t,vib=.003):
    ph=2*np.pi*np.cumsum(f*(1+vib*np.sin(2*np.pi*5.2*t)*np.minimum(1,t/.3)))/sr
    return sum(a*np.sin(k*ph) for k,a in zip((1,2,3,4,6,8),(1,.6,.45,.3,.2,.12)))/2.2
def bell(f,t,sc=1.0):
    return sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t/(tau*sc)) for r,a,tau in((1,1,.9),(2.0,.5,.5),(2.76,.35,.35),(5.4,.15,.2)))/1.6
def church(f,t):
    return sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t/tau) for r,a,tau in((.5,.6,4),(1,1,3.5),(1.19,.7,2.5),(1.5,.5,2),(2,.5,1.5),(2.5,.3,1),(3,.25,.8),(4.1,.15,.5)))/2.5
def harp(f,t):
    nh=int(min(10,6000//f));return sum(np.sin(2*np.pi*k*f*t)/k for k in range(1,nh+1))*np.exp(-t/.13)*np.minimum(1,t/.002)*.6
def hpn(n,o=2):return np.diff(rng.standard_normal(n+o),n=o)/(1.4 if o==1 else 2.4)
def kick():
    t=tt(.3);f=48+130*np.exp(-t/.03);return np.tanh(1.6*(np.sin(2*np.pi*np.cumsum(f)/sr)*np.exp(-t/.14)+rng.standard_normal(len(t))*np.exp(-t/.003)*.3))
def snare():
    t=tt(.3);return np.tanh(1.3*(hpn(len(t),1)*np.exp(-t/.08)*.6+(np.sin(2*np.pi*190*t)+.5*np.sin(2*np.pi*330*t))*np.exp(-t/.045)*.6))
def hat(d,tau):t=tt(d);return hpn(len(t))*np.exp(-t/tau)
def tom(f0):
    t=tt(.35);f=f0*(1+.6*np.exp(-t/.04));return np.sin(2*np.pi*np.cumsum(f)/sr)*np.exp(-t/.13)
def crash():
    t=tt(2.6);return hpn(len(t))*np.exp(-t/.8)*.6
def thunder(d):
    n=rng.standard_normal(int(d*sr));k=np.ones(300)/300;r=np.convolve(np.convolve(n,k,'same'),k,'same');r/=abs(r).max()
    x=np.linspace(0,1,len(r));return r*(np.sin(np.pi*x)**2)*(.75+.25*np.sin(2*np.pi*x*5))
def riser(d):
    t=tt(d);x=t/d;f=250*(16**x);ph=2*np.pi*np.cumsum(f)/sr
    return (np.sin(ph)*.5+np.sin(2*ph)*.2+np.diff(rng.standard_normal(len(t)+1))*.35*x)*(x**2.2)*.6
K,S,H,OH,CR=kick(),snare(),hat(.08,.012),hat(.3,.09),crash()

# ---------- harmony ----------
CH={'Am':(45,[57,60,64,69],[57,60,64,69]),'E':(40,[56,59,64,68],[52,56,59,64]),'F':(41,[57,60,65,69],[53,57,60,65]),'Dm':(38,[57,62,65,69],[50,53,57,62])}
IN=['Am','Am','E','E','F','F','E','E'];VS=IN+['Am','Am','Dm','Dm','E','E','Am','Am'];PRE=['F','F','E','E']
HKC=['Am','Am','F','F','Dm','Dm','E','E'];BRK=['Dm','Dm','E','E','F','F','E','E'];BRG=['Am','Am','Dm','Dm','F','F','E','E']
prog=IN+VS+PRE+HKC*2+BRK+PRE+HKC*2+BRG+HKC+['Am','Am']
SECB=[('i',0,8),('A',8,16),('P',24,4),('C',28,16),('B',44,8),('P',52,4),('C',56,16),('G',72,8),('C',80,8),('o',88,2)]
info=[]
for ci,(n,a,l) in enumerate(SECB):
    for lb in range(l):info.append((n,lb,l,ci))
assert len(prog)==BARS==len(info)

# ---------- melody ----------
IN_T=[[(0,81,8),(8,76,8)],[(0,72,8),(8,76,8)],[(0,80,8),(8,76,8)],[(0,71,8),(8,76,8)],[(0,77,8),(8,72,8)],[(0,81,8),(8,77,8)],[(0,80,4),(4,76,4),(8,71,8)],[(0,80,8),(8,76,8)]]
VS1=[[(0,69,4),(4,72,4),(8,76,8)],[(0,74,4),(4,72,4),(8,69,8)],[(0,71,4),(4,76,4),(8,80,8)],[(0,79,4),(4,76,4),(8,71,8)],[(0,72,4),(4,77,4),(8,81,8)],[(0,79,4),(4,77,4),(8,72,8)],[(0,71,4),(4,80,4),(8,83,8)],[(0,80,4),(4,76,4),(8,71,8)]]
VS2=[[(0,69,4),(4,72,4),(8,76,8)],[(0,81,4),(4,79,4),(8,76,8)],[(0,74,4),(4,77,4),(8,81,8)],[(0,79,4),(4,77,4),(8,74,8)],[(0,76,4),(4,80,4),(8,83,8)],[(0,81,4),(4,80,4),(8,76,8)],[(0,72,4),(4,76,4),(8,81,8)],[(0,76,8),(8,69,8)]]
def HK(v):
    h=[[(0,76,2),(2,76,2),(4,79,2),(6,76,2),(8,74,2),(10,72,2),(12,74,4)],[(0,72,2),(2,74,2),(4,76,4),(8,69,4),(12,71,2),(14,72,2)],
       [(0,77,2),(2,77,2),(4,81,2),(6,77,2),(8,76,2),(10,74,2),(12,76,4)],[(0,72,2),(2,74,2),(4,77,4),(8,76,4),(12,74,2),(14,72,2)],
       [(0,74,2),(2,77,2),(4,81,2),(6,77,2),(8,74,2),(10,77,2),(12,74,4)],[(0,81,4),(4,79,2),(6,77,2),(8,74,4),(12,77,4)],
       [(0,76,2),(2,80,2),(4,83,4),(8,80,2),(10,76,2),(12,71,4)]]
    h.append([(0,76,4),(4,80,4),(8,83,4),(12,81,2),(14,80,2)] if v==0 else [(0,76,4),(4,80,4),(8,81,8)] if v==1 else [(0,83,4),(4,86,4),(8,88,8)])
    return h
BR=[[(0,74,8),(8,77,8)],[(0,81,8),(8,77,8)],[(0,76,8),(8,80,8)],[(0,83,8),(8,80,8)],[(0,77,8),(8,81,8)],[(0,84,8),(8,81,8)],[(0,80,4),(4,83,4),(8,76,8)],[(0,80,8),(8,76,8)]]
BG=[[(0,69,3),(4,72,3),(8,76,3),(12,72,3)],[(0,69,3),(4,72,3),(8,76,3),(12,79,3)],[(0,74,3),(4,77,3),(8,81,3),(12,77,3)],[(0,74,3),(4,77,3),(8,81,3),(12,84,3)],
    [(0,77,3),(4,81,3),(8,84,3),(12,81,3)],[(0,77,3),(4,81,3),(8,84,3),(12,86,3)],[(0,76,2),(2,80,2),(4,83,2),(6,86,2),(8,83,2),(10,80,2),(12,76,4)],[(0,83,8),(8,80,8)]]
OUT=[[(0,84,4),(4,81,4),(8,77,4),(12,76,4)],[]]
MEL=[]
for tm,b0 in[(IN_T,0),(VS1+VS2,8),(HK(0)+HK(1),28),(BR,44),(HK(0)+HK(1),56),(BG,72),(HK(2),80),(OUT,88)]:
    for i,bb in enumerate(tm):
        for s,m,l in bb:MEL.append((b0+i,s,m,l))
bymel={}
for g,s,m,l in MEL:bymel.setdefault(g,[]).append((s,m,l))

kicks=[]
def Kk(g,steps,v):
    for s in steps:mix_in(dr,T(g,s),K,v);kicks.append((T(g,s),v))
def Dd(g,steps,sig,v):
    for s in steps:mix_in(dr,T(g,s),sig,v)
def hats(g,mode,v,opn=()):
    for s in range(16):
        if mode=='8' and s%2:continue
        a=[.9,.35,.6,.35][s%4] if mode=='16' else (1 if s%4==2 else .5)
        mix_in(dr,T(g,s),OH if s in opn else H,.2*a*v)
BR_ROLL=[(0,0),(2,0),(4,12),(6,0),(8,0),(10,0),(12,12),(14,7)]
def bass(g,pat,root,v,gate=1.5):
    for item in pat:
        s,off=item[0],item[1];ln=item[2]*step*.95 if len(item)>2 else gate*step
        t=tt(ln+.12);f=mtof(root+off)
        sig=np.tanh(1.3*(.6*sawadd(f,t,800)*.64+.8*np.sin(2*np.pi*f*t)))*adsr(t,ln,a=.004,dec=.15,sus=.55,rel=.04)
        mix_in(bs,T(g,s),sig,v)
def padc(g,tones,ln,v):
    for m in tones:
        f=mtof(m);t=tt(ln+.8);e=adsr(t,ln,a=.5,dec=1.0,sus=.9,rel=.6)*(1+.12*np.sin(2*np.pi*4.5*t))
        s1=sawadd(f*.997,t,1800,1.3)*.3;s2=sawadd(f*1.003,t,1800,1.3)*.3
        mix_in(pL,T(g,0),(.7*s1+.3*s2)*e,v);mix_in(pR,T(g,0),(.3*s1+.7*s2)*e,v)
def arp(g,v,fast):
    tones=CH[prog[g]][1]
    pat=[0,1,2,3,2,1,0,1,2,3,2,1,2,3,2,1] if fast else [0,1,2,3,2,1,2,1]
    for k,i in enumerate(pat):
        s=k if fast else k*2;t=tt(.22)
        mix_st(aL,aR,T(g,s),harp(mtof(tones[i]+12),t),v*(1 if s%4==0 else .7),.3+.4*(k%2))
def lead(g,kind,v):
    for s,m,l in bymel.get(g,[]):
        ln=l*step*.95;f=mtof(m);t=tt(ln+.5)
        if kind=='box':
            mix_st(lL,lR,T(g,s),bell(f,tt(1.6),.8),v,.5)
        else:
            e=adsr(t,ln,a=.02,dec=.3,sus=.8,rel=.15)
            mix_st(lL,lR,T(g,s),organ(f,t)*e,v,.5)
            mix_st(lL,lR,T(g,s),bell(f*2,tt(1.0),.6)*.5,v*.45,.5)
            if kind=='orgx':mix_st(lL,lR,T(g,s),organ(f/2,t)*e,v*.5,.5)

for g in range(BARS):
    sc,lb,sl,ci=info[g];ch=prog[g];root,_,padt=CH[ch][0],0,CH[ch][2]
    if sc=='i':
        if g==0:
            tn=tt(13.5)
            for m in(45,52):mix_st(pL,pR,0,organ(mtof(m),tn)*adsr(tn,13,a=2,dec=3,sus=.8,rel=1.5),.22,.5)
        if g%2==0:mix_st(fL,fR,T(g,0),church(mtof(57),tt(4.5)),.55,.5)
        lead(g,'box',.5)
        if g>=4:arp(g,.22,False)
        if g>=6:Kk(g,[0,3],.35)
    elif sc=='A':
        lead(g,'box',.45);arp(g,.28,False)
        bass(g,[(0,0,6),(8,0,6)],root,.55)
        if g%2==0:padc(g,padt,2*bar,.14)
        Kk(g,[0] if lb<8 else [0,10],.55)
        if lb>=8:Dd(g,[4,12],S,.3)
        hats(g,'8',.5 if lb<8 else .8)
    elif sc=='P':
        arp(g,.3,False);bass(g,[(s,0) for s,_ in BR_ROLL],root,.55)
        if lb<2:padc(g,padt,2*bar,.18) if lb==0 else None
        if lb==0:mix_st(fL,fR,T(g,0),riser(4*bar),.7,.5)
        if lb<3:Kk(g,[0,4,8,12],.7)
        if lb<2:Dd(g,[4,12],S,.35)
        if lb==2:Dd(g,[0,2,4,6,8,10,12,14],S,.45);hats(g,'8',.7)
        if lb==3:
            for i in range(16):mix_in(dr,T(g,i),S,.4+.5*i/15)
            for i,fq in enumerate([220,190,165,140,120,100,85,70]):mix_in(dr,T(g,8+i),tom(fq),.8)
    elif sc=='C':
        final=(ci==9) or sl==8
        if lb==0:mix_st(fL,fR,T(g,0),CR,.5,.5)
        if lb%4==0 and lb>0:mix_st(fL,fR,T(g,0),CR,.3,.5)
        lead(g,'orgx' if (lb>=8 or final) else 'org',.42)
        arp(g,.22,True);bass(g,BR_ROLL,root,.6)
        if lb%2==0:padc(g,padt,2*bar,.13)
        Kk(g,[0,6,10]+([14] if final and lb%2 else []),.65);Dd(g,[4,12],S,.4);hats(g,'16',1.0,(6,14))
        if lb%4==3:
            for i,fq in enumerate([200,160,130,100]):mix_in(dr,T(g,12+i),tom(fq),.7)
    elif sc=='B':
        if lb==0:mix_st(fL,fR,0 if False else T(g,0),thunder(6.0),.6,.5)
        if lb==4:mix_st(fL,fR,T(g,0),thunder(5.0),.5,.5)
        lead(g,'box',.5)
        if lb%2==0:padc(g,padt,2*bar,.3)
        if lb>=4:Kk(g,[0,3],.35);arp(g,.14,False)
    elif sc=='G':
        if lb==0:mix_st(fL,fR,T(g,0),CR,.4,.5)
        lead(g,'org',.45)
        bass(g,[(0,0,4),(6,0,2),(8,0,4),(14,7,2)],root,.65)
        if lb%2==0:padc(g,padt,2*bar,.18)
        Kk(g,[0,6],.65);Dd(g,[8],S,.5);hats(g,'8',.8)
        if lb>=4:arp(g,.2,False)
        if lb==7:
            for i,fq in enumerate([200,170,140,110]):mix_in(dr,T(g,12+i),tom(fq),.7)
    elif sc=='o':
        if lb==0:
            lead(g,'box',.55);mix_st(fL,fR,T(g,0),church(mtof(57),tt(4.5)),.4,.5)
            Dd(g,[0,4,8,12],tom(120),.5)
        else:
            mix_st(fL,fR,T(g,0),church(mtof(45),tt(6.5)),.8,.5)
            tn=tt(5.5)
            for m in(45,52,57,64):mix_st(pL,pR,T(g,0),organ(mtof(m),tn)*adsr(tn,3.0,a=.05,dec=1.5,sus=.4,rel=2.0),.3,.5)

def duck(depth,tau):
    d=np.ones(N,np.float32);n=int(.35*sr);t=np.arange(n)/sr
    for tk,v in kicks:
        i=int(round(tk*sr));j=min(N,i+n);d[i:j]=np.minimum(d[i:j],(1-depth*v*np.exp(-t[:j-i]/tau)).astype(np.float32))
    return d
dP,dA=duck(.45,.1),duck(.25,.08);pL*=dP;pR*=dP;aL*=dA;aR*=dA
def rev(x,ds,gs):
    y=x.copy()
    for d,g in zip(ds,gs):y+=g*np.roll(x,int(d*sr))
    return y
lL=rev(lL,(.031,.047,.083),(.3,.22,.15));lR=rev(lR,(.037,.053,.089),(.3,.22,.15))
pL=rev(pL,(.043,.071),(.25,.18));pR=rev(pR,(.047,.077),(.25,.18))
fL=rev(fL,(.05,.09),(.25,.15));fR=rev(fR,(.055,.095),(.25,.15))
L=lL*.6+aL*.55+bs*.6+dr*.75+pL*.7+fL*.55;R=lR*.6+aR*.55+bs*.6+dr*.75+pR*.7+fR*.55
n=int(DUR*sr);L,R=L[:n].astype(np.float64),R[:n].astype(np.float64)
ref=np.percentile(np.abs(np.concatenate([L,R])),99.9);L,R=np.tanh(L/ref*.95),np.tanh(R/ref*.95)
pk=max(abs(L).max(),abs(R).max());L,R=L/pk*.92,R/pk*.92
f=int(1.2*sr);r=np.linspace(1,0,f);L[-f:]*=r;R[-f:]*=r
acc=0
for nm,a,l in SECB:
    i,j=int(a*bar*sr),int((a+l)*bar*sr);print(nm,a,'RMS %.3f'%np.sqrt(np.mean(L[i:j]**2)))
pcm=(np.stack([L,R],1)*32767).astype(np.int16)
with wave.open('build/pumpkin.wav','wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes(pcm.tobytes())
subprocess.run(['ffmpeg','-y','-loglevel','error','-i','build/pumpkin.wav','-b:a','128k','assets/rolling_pumpkin.mp3'],check=True)
json.dump(MEL,open('assets/pumpkin_mel.json','w'))
print('dur',len(pcm)/sr,'melnotes',len(MEL),os.path.getsize('assets/rolling_pumpkin.mp3')//1024,'KB')
