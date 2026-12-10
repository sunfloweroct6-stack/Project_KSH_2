import os; os.makedirs('assets', exist_ok=True); os.makedirs('build', exist_ok=True)  # run from the repo root
import numpy as np, json, subprocess, wave, shutil
sr=44100; BPM=100; step=60/BPM/4; bar=step*16; BARS=50; DUR=BARS*bar; N=int((DUR+3)*sr)
rng=np.random.default_rng(3)
z=lambda:np.zeros(N,np.float32)
lL,lR,aL,aR,bs,dr=z(),z(),z(),z(),z(),z()
def mix_in(b,t0,s,g=1.0):
    i=int(round(t0*sr))
    if i<0 or i>=len(b):return
    j=min(len(b),i+len(s)); b[i:j]+=(s[:j-i]*g).astype(np.float32)
def mix_st(L,R,t0,s,g=1.0,pan=.5):
    mix_in(L,t0,s,g*np.cos(pan*np.pi/2)*1.414); mix_in(R,t0,s,g*np.sin(pan*np.pi/2)*1.414)
mtof=lambda m:440.0*2**((m-69)/12)
tt=lambda d:np.arange(int(d*sr))/sr
T=lambda g,s:(g*16+s)*step
def pulse(f,t,duty=.5,vib=0.0):
    fr=f*(1+vib*np.sin(2*np.pi*5.5*t)*np.minimum(1,t/.25)) if vib else f*np.ones_like(t)
    return np.where((np.cumsum(fr)/sr)%1<duty,1.0,-1.0)
def tri(f,t): w=4*np.abs((f*t)%1-.5)-1; return np.round(w*7.5)/7.5
def noise(n,k=3): return np.repeat(rng.choice([-1.0,1.0],n//k+2),k)[:n]
def adsr(t,ln,a=.004,dec=.2,sus=.7,rel=.05):
    return np.minimum(1,t/a)*(sus+(1-sus)*np.exp(-t/dec))*np.where(t>ln,np.exp(-(t-ln)/rel),1.0)

# ---- music data ----
CH={'C':(48,[60,64,67,72]),'Am':(45,[57,60,64,69]),'F':(41,[60,65,69,72]),'G':(43,[62,67,71,74])}
A_T=[[(0,76,4),(4,79,2),(6,76,2),(8,74,4),(12,72,4)],[(0,72,4),(4,76,2),(6,81,2),(8,79,4),(12,76,4)],[(0,81,4),(4,79,2),(6,77,2),(8,76,4),(12,77,4)],[(0,79,2),(2,77,2),(4,74,4),(8,71,4),(12,74,4)],
     [(0,76,4),(4,79,2),(6,76,2),(8,74,4),(12,72,4)],[(0,72,2),(2,74,2),(4,76,4),(8,81,4),(12,79,4)],[(0,77,4),(4,76,2),(6,74,2),(8,72,4),(12,69,4)],[(0,71,4),(4,74,4),(8,79,8)]]
B_T=[[(0,77,2),(2,81,2),(4,77,2),(6,81,2),(8,84,4),(12,81,4)],[(0,79,2),(2,83,2),(4,79,2),(6,74,2),(8,79,8)],[(0,76,2),(2,79,2),(4,84,4),(8,79,2),(10,76,2),(12,72,4)],[(0,76,2),(2,81,2),(4,76,2),(6,72,2),(8,69,4),(12,72,4)],
     [(0,77,2),(2,81,2),(4,77,2),(6,81,2),(8,84,4),(12,81,4)],[(0,79,2),(2,83,2),(4,86,4),(8,83,4),(12,79,4)],[(0,84,4),(4,79,4),(8,76,4),(12,72,4)],[(0,76,8),(8,72,8)]]
C_T=[[(0,76,8),(8,72,8)],[(0,77,8),(8,81,8)],[(0,79,8),(8,76,8)],[(0,74,8),(8,71,8)],[(0,81,4),(4,79,4),(8,76,8)],[(0,77,4),(4,76,4),(8,72,8)],[(0,79,4),(4,74,4),(8,71,8)],[(0,72,16)]]
I_T=[[(0,76,8),(8,79,8)],[(0,76,8),(8,72,8)],[(0,77,8),(8,72,8)],[(0,74,8),(8,71,8)]]
O_T=[[(0,76,8),(8,72,8)],[(0,72,8),(8,69,8)],[(0,77,8),(8,72,8)],[(0,74,8),(8,71,8)],[(0,84,4),(4,81,4),(8,77,4),(12,74,4)],[]]
MEL=[]
for tm,b0 in [(I_T,0),(A_T,4),(B_T,12),(C_T,20),(A_T,28),(B_T,36),(O_T,44)]:
    for i,bb in enumerate(tm):
        for s,m,l in bb: MEL.append((b0+i,s,m,l))
A=['C','Am','F','G']*2;B=['F','G','C','Am','F','G','C','C'];C=['Am','F','C','G','Am','F','G','C']
prog=['C','Am','F','G']+A+B+C+A+B+['C','Am','F','G','C','C']
sec=['i']*4+['A']*8+['B']*8+['C']*8+['a']*8+['b']*8+['o']*6   # a/b = second pass
bymel={}
for g,s,m,l in MEL: bymel.setdefault(g,[]).append((s,m,l))

# ---- drums ----
def kick():
    t=tt(.22);f=45+110*np.exp(-t/.03);w=4*np.abs((np.cumsum(f)/sr)%1-.5)-1
    return np.round(w*7.5)/7.5*np.exp(-t/.09)
def snare():
    t=tt(.18);return (noise(len(t),2)*.6+tri(180,t)*.4)*np.exp(-t/.06)
def hat():
    t=tt(.05);return noise(len(t),1)*np.exp(-t/.014)*.5
K,S,H=kick(),snare(),hat()
def blip():
    a=tt(.05);b=tt(.08)
    return np.concatenate([pulse(1318.5,a,.5)*adsr(a,.045,dec=.1),pulse(2093,b,.5)*adsr(b,.07,dec=.1)])

for g in range(BARS):
    sc,ch=sec[g],prog[g];root,arp=CH[ch];lb=g-{'i':0,'A':4,'B':12,'C':20,'a':28,'b':36,'o':44}[sc]
    # lead
    for s,m,l in bymel.get(g,[]):
        duty,vib,vol=.5,0,.5
        if sc in 'Aa':duty,vib,vol=.25,.004,.7
        elif sc in 'Bb':duty,vib,vol=.5,.003,.65
        elif sc=='C':duty,vib,vol=.25,.005,.55
        elif sc=='o':duty,vib,vol=.5,0,.55
        ln=l*step*.92
        if g==48:ln=.2;vol=.65
        t=tt(ln+.15);sig=pulse(mtof(m),t,duty,vib)*adsr(t,ln)
        mix_st(lL,lR,T(g,s),sig,vol,.5)
        if sc=='b':
            t2=tt(ln+.15);mix_st(lL,lR,T(g,s),pulse(mtof(m-12),t2,.5)*adsr(t2,ln),.28,.5)
    # arp
    if g<48:
        av={'i':.35+.15*g,'A':.5,'B':.55,'C':.4,'a':.5,'b':.55,'o':.45*(1-(g-44)/5)}[sc]
        for k in range(8):
            f=mtof(arp[[0,1,2,3,2,1,2,1][k]]);t=tt(.24)
            mix_st(aL,aR,T(g,k*2),pulse(f,t,.125)*adsr(t,step*1.7,dec=.12,sus=.1),av*.55,.35+.3*(k%2))
    # bass
    if g<48 and not(sc=='i' and g<2):
        pat=[(0,0,6),(8,0,6)]
        if sc in 'Bb':pat=[(0,0,4),(6,7,2),(8,0,4),(14,7,2)]
        if sc=='C' or sc=='o':pat=[(0,0,15)]
        for s,off,l in pat:
            t=tt(l*step+.08);mix_in(bs,T(g,s),tri(mtof(root+off),t)*adsr(t,l*step,a=.005,dec=.3,sus=.8,rel=.04),.55)
    # drums
    if sc in 'Aa':
        for s in(0,8):mix_in(dr,T(g,s),K,.5)
        if sc=='a':
            for s in range(0,16,2):mix_in(dr,T(g,s),H,.16)
    if sc in 'Bb':
        for s in(0,8):mix_in(dr,T(g,s),K,.55)
        for s in(4,12):mix_in(dr,T(g,s),S,.3)
        for s in range(0,16,2):mix_in(dr,T(g,s),H,.16)
        if sc=='b':mix_in(dr,T(g,10),K,.4)
    # snake "food" blips at phrase ends
    if sc in 'ABab' and lb in(3,7):mix_st(lL,lR,T(g,14),blip(),.28,.6)
# final chord
t=tt(3.0)
for m in(60,64,67,48):mix_in(bs,T(49,0),tri(mtof(m),t)*adsr(t,2.0,a=.01,dec=1.4,sus=.1,rel=.8),.4)

def pp(L,R,d,g,n):
    oL,oR=L.copy(),R.copy();cL,cR=L,R
    for _ in range(n):
        cL,cR=g*np.roll(cR,d),g*np.roll(cL,d);oL+=cL;oR+=cR
    return oL,oR
lL,lR=pp(lL,lR,int(3*step*sr),.28,2)
k=np.ones(3)/3
L=lL*.55+aL*.5+bs*.6+dr*.8;R=lR*.55+aR*.5+bs*.6+dr*.8
n=int(DUR*sr);L=np.convolve(L[:n],k,'same');R=np.convolve(R[:n],k,'same')
pk=max(abs(L).max(),abs(R).max());L,R=np.tanh(L/pk*1.1),np.tanh(R/pk*1.1);pk=max(abs(L).max(),abs(R).max());L,R=L/pk*.9,R/pk*.9
f=int(1.0*sr);r=np.linspace(1,0,f);L[-f:]*=r;R[-f:]*=r
pcm=(np.stack([L,R],1)*32767).astype(np.int16)
with wave.open('build/snake.wav','wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes(pcm.tobytes())
subprocess.run(['ffmpeg','-y','-loglevel','error','-i','build/snake.wav','-b:a','128k','assets/snake.mp3'],check=True)
json.dump(MEL,open('assets/snake_mel.json','w'))
print('dur',len(pcm)/sr,'notes',len(MEL),'rms',float(np.sqrt(np.mean(L**2))))
import os;print(os.path.getsize('assets/snake.mp3')//1024,'KB')
